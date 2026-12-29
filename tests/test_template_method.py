"""Template Method tasarım kalıbı (HomeReportGenerator ve somut raporlar) birim testleri."""

from __future__ import annotations

import unittest

from smart_home.config import HomeSystemConfig
from smart_home.context import SmartHomeContext
from smart_home.facade import SecurityMode, SmartHomeFacade
from smart_home.reports import (
    EnergyReportGenerator,
    HomeReportGenerator,
    SecurityReportGenerator,
)


class _StepOrderReport(HomeReportGenerator):
    """Şablon metodunun adımları hangi sırada çağırdığını doğrulayan yardımcı alt sınıf."""

    def __init__(self, context: SmartHomeContext, include_recommendation: bool = True) -> None:
        super().__init__(context)
        self.call_order: list[str] = []
        self._include_recommendation: bool = include_recommendation

    def _build_header(self) -> str:
        self.call_order.append("header")
        return super()._build_header()

    def _get_report_title(self) -> str:
        self.call_order.append("title")
        return "TEST RAPORU"

    def _collect_metrics(self) -> list[tuple[str, str]]:
        self.call_order.append("metrics")
        return [("Durum", "Hazır")]

    def _format_body(self) -> list[str]:
        self.call_order.append("body")
        return ["Gövde satırı"]

    def _build_recommendations(self) -> list[str]:
        self.call_order.append("recommendations")
        if not self._include_recommendation:
            return super()._build_recommendations()
        return ["Örnek öneri"]

    def _build_footer(self) -> str:
        self.call_order.append("footer")
        return super()._build_footer()


class TestTemplateMethod(unittest.TestCase):
    """HomeReportGenerator iskeleti, hook davranışı ve enerji/güvenlik rapor testleri."""

    def setUp(self) -> None:
        HomeSystemConfig.reset_instance()
        self.facade = SmartHomeFacade(verbose_notifications=False)
        self.ctx = self.facade.get_context()

    def tearDown(self) -> None:
        HomeSystemConfig.reset_instance()

    def test_abstract_report_generator_cannot_be_instantiated(self) -> None:
        with self.assertRaises(TypeError):
            HomeReportGenerator(self.ctx)  # type: ignore[abstract]

    def test_template_method_enforces_exact_step_execution_order(self) -> None:
        report = _StepOrderReport(self.ctx, include_recommendation=True)
        output = report.generate_report()

        self.assertEqual(
            report.call_order,
            ["header", "title", "metrics", "body", "recommendations", "footer"],
        )
        self.assertIn("TEST RAPORU", output)
        self.assertIn("Öneriler / Uyarılar:", output)
        self.assertIn("Örnek öneri", output)
        self.assertIn("Rapor Sonu", output)

    def test_default_hook_omits_recommendations_section_when_empty(self) -> None:
        report = _StepOrderReport(self.ctx, include_recommendation=False)
        output = report.generate_report()

        self.assertNotIn("Öneriler / Uyarılar:", output)
        self.assertIn("Gövde satırı", output)

    def test_energy_report_at_idle_state_has_no_warnings(self) -> None:
        output = EnergyReportGenerator(self.ctx).generate_report()

        self.assertIn("AKILLI EV ENERJİ TÜKETİM RAPORU", output)
        self.assertIn("9.15 W", output)
        self.assertIn("Normal", output)
        self.assertIn("Salon:", output)
        self.assertIn("Giriş:", output)
        self.assertIn("Yatak Odası:", output)
        self.assertNotIn("Öneriler / Uyarılar:", output)

    def test_energy_report_adds_recommendations_when_over_threshold(self) -> None:
        self.facade.run_scenario("Eve Geliş")
        output = EnergyReportGenerator(self.ctx).generate_report()

        self.assertIn("266.35 W", output)
        self.assertIn("EŞİK AŞILDI", output)
        self.assertIn("Öneriler / Uyarılar:", output)
        self.assertIn("Salon Eski Tip Klima", output)
        self.assertIn("187.50 W", output)

    def test_energy_report_uses_updated_singleton_tariff_and_threshold(self) -> None:
        self.facade.config.set_kwh_unit_price(4.00)
        self.facade.config.set_max_power_warning_watt(300.0)
        self.facade.run_scenario("Eve Geliş")

        output = EnergyReportGenerator(self.ctx).generate_report()
        self.assertIn("4.00 TL/kWh", output)
        self.assertIn("300.00 W (Normal)", output)
        self.assertIn("1.07 TL", output)

    def test_security_report_disarmed_includes_arming_recommendation(self) -> None:
        output = SecurityReportGenerator(self.ctx).generate_report()

        self.assertIn("AKILLI EV GÜVENLİK VE DENETİM RAPORU", output)
        self.assertIn("Devre Dışı", output)
        self.assertIn("4 / 4", output)
        self.assertIn("Öneriler / Uyarılar:", output)
        self.assertIn("Devre Dışı durumda", output)

    def test_security_report_alarm_and_disabled_sensor_recommendations(self) -> None:
        self.facade.set_security_mode(SecurityMode.ARMED_HOME)
        self.ctx.sensors["Yatak Odası Hareket Sensörü"].turn_off()
        self.facade.trigger_sensor("Giriş Kapı Sensörü", "Ön kapı zorlandı")

        output = SecurityReportGenerator(self.ctx).generate_report()
        self.assertIn("Aktif Güvenlik Modu: Alarm", output)
        self.assertIn("3 / 4", output)
        self.assertIn("Yatak Odası Hareket Sensörü (Yatak Odası): KAPALI", output)
        self.assertIn("ACİL: Alarm aktif durumda", output)
        self.assertIn("Pasif sensör tespit edildi (Yatak Odası Hareket Sensörü)", output)
        self.assertIn("[Güvenlik]", output)

    def test_security_report_has_no_warnings_when_armed_and_all_sensors_active(self) -> None:
        self.facade.set_security_mode(SecurityMode.ARMED_HOME)
        output = SecurityReportGenerator(self.ctx).generate_report()

        self.assertIn("Aktif Güvenlik Modu: Evde", output)
        self.assertIn("4 / 4", output)
        self.assertNotIn("Öneriler / Uyarılar:", output)

    def test_facade_generates_energy_and_security_reports(self) -> None:
        self.facade.run_scenario("Eve Geliş")
        energy_text = self.facade.generate_energy_report()
        security_text = self.facade.generate_security_report()

        self.assertIn("AKILLI EV ENERJİ TÜKETİM RAPORU", energy_text)
        self.assertIn("266.35 W", energy_text)
        self.assertIn("AKILLI EV GÜVENLİK VE DENETİM RAPORU", security_text)
        self.assertIn("[Kontrol Paneli]", security_text)


if __name__ == "__main__":
    unittest.main()
