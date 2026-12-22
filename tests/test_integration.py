"""Yedi tasarım kalıbının birlikte çalışmasını doğrulayan uçtan uca entegrasyon testi."""

from __future__ import annotations

import unittest

from main import create_demo_home
from smart_home.commands import CategoryPowerCommand, SetSecurityModeCommand, TurnOffCommand
from smart_home.components import DeviceCategory
from smart_home.config import HomeSystemConfig
from smart_home.security import SecurityMode


class TestSmartHomeIntegration(unittest.TestCase):
    """Sistem genelinde uçtan uca senaryo testleri."""

    def setUp(self) -> None:
        HomeSystemConfig.reset_instance()

    def tearDown(self) -> None:
        HomeSystemConfig.reset_instance()

    def test_end_to_end_demo_flow_with_all_seven_patterns(self) -> None:
        ctx = create_demo_home(verbose_notifications=False)

        # 1. Abstract Factory, Composite ve Adapter başlangıç yapısı doğrulanır.
        self.assertEqual(ctx.devices["Salon"]["lamp"].brand, "Philips Hue")
        self.assertEqual(ctx.devices["Yatak Odası"]["lamp"].brand, "Xiaomi")
        self.assertFalse(ctx.devices["Salon"]["legacy_ac"].is_on())
        self.assertGreater(ctx.house.get_power_consumption(), 0.0)

        # 2. Eve Geliş makro komutu (Adapter dahil), Singleton güç eşiği ve kategori komutu + Undo.
        ctx.control_panel.run_scenario("Eve Geliş")
        self.assertTrue(ctx.devices["Salon"]["lamp"].is_on())
        self.assertTrue(ctx.devices["Giriş"]["lamp"].is_on())
        self.assertEqual(ctx.devices["Salon"]["thermostat"].get_temperature(), 22.5)
        self.assertTrue(ctx.devices["Salon"]["legacy_ac"].is_on())
        self.assertEqual(ctx.devices["Salon"]["legacy_ac"].get_temperature(), 23.0)

        active_watt = ctx.house.get_power_consumption()
        self.assertTrue(ctx.config.is_power_over_threshold(active_watt))
        self.assertGreater(ctx.config.estimate_hourly_cost(active_watt), 0.0)

        ctx.control_panel.run_command(
            CategoryPowerCommand(ctx.salon, DeviceCategory.LAMP, turn_on=False)
        )
        self.assertFalse(ctx.devices["Salon"]["lamp"].is_on())
        self.assertTrue(ctx.devices["Salon"]["thermostat"].is_on())
        self.assertTrue(ctx.devices["Salon"]["legacy_ac"].is_on())

        ctx.control_panel.undo_last()
        self.assertTrue(ctx.devices["Salon"]["lamp"].is_on())

        # 3. Observer + AutomationEngine: Giriş hareketi giriş lambasını açar.
        ctx.control_panel.run_command(TurnOffCommand(ctx.devices["Giriş"]["lamp"]))
        self.assertFalse(ctx.devices["Giriş"]["lamp"].is_on())
        ctx.sensors["Giriş Hareket Sensörü"].trigger("Koridorda hareket")
        self.assertTrue(ctx.devices["Giriş"]["lamp"].is_on())

        # 4. State + Singleton PIN: Evde modunda hareket güvenli, kapı açılması alarm verir.
        ctx.control_panel.run_command(
            SetSecurityModeCommand(ctx.security, SecurityMode.ARMED_HOME)
        )
        ctx.sensors["Salon Hareket Sensörü"].trigger()
        self.assertEqual(ctx.security.get_mode(), SecurityMode.ARMED_HOME)

        ctx.sensors["Giriş Kapı Sensörü"].trigger()
        self.assertEqual(ctx.security.get_mode(), SecurityMode.ALARM)

        ctx.security.disarm("0000")
        self.assertEqual(ctx.security.get_mode(), SecurityMode.ALARM)
        ctx.security.disarm(ctx.config.default_pin)
        self.assertEqual(ctx.security.get_mode(), SecurityMode.DISARMED)

        # 5. Zamanlayıcı: 23:00'da Gece Modu devreye girer (lambalar ve adaptörlü klima kapanır).
        outputs = ctx.scheduler.advance_to("23:00")
        self.assertEqual(len(outputs), 1)
        self.assertFalse(ctx.devices["Salon"]["lamp"].is_on())
        self.assertFalse(ctx.devices["Giriş"]["lamp"].is_on())
        self.assertFalse(ctx.devices["Yatak Odası"]["lamp"].is_on())
        self.assertFalse(ctx.devices["Salon"]["legacy_ac"].is_on())
        self.assertEqual(ctx.devices["Yatak Odası"]["thermostat"].get_temperature(), 19.0)
        self.assertEqual(ctx.security.get_mode(), SecurityMode.ARMED_HOME)

        # 6. Singleton merkezi denetim günlüğü tüm alt sistemlerin kayıtlarını içerir.
        audit_log = ctx.config.get_audit_log()
        self.assertTrue(any("[Kontrol Paneli]" in entry for entry in audit_log))
        self.assertTrue(any("[Otomasyon]" in entry for entry in audit_log))
        self.assertTrue(any("[Güvenlik]" in entry for entry in audit_log))


if __name__ == "__main__":
    unittest.main()
