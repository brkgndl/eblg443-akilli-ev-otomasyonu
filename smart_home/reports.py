"""Template Method tasarım kalıbı ile standart ev raporlama iskeleti."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import final

from smart_home.components import SmartComponent
from smart_home.context import SmartHomeContext
from smart_home.security import SecurityMode


class HomeReportGenerator(ABC):
    """AbstractClass: Tüm sistem raporları için ortak üretim sırasını sabitler."""

    def __init__(self, context: SmartHomeContext) -> None:
        self._context: SmartHomeContext = context

    @final
    def generate_report(self) -> str:
        """TemplateMethod: Rapor üretim adımlarını sabit sırayla çalıştırır."""
        sections: list[str] = [self._build_header()]

        metrics = self._collect_metrics()
        if metrics:
            metric_lines = ["Özet Metrikler:"]
            for label, value in metrics:
                metric_lines.append(f"  - {label}: {value}")
            sections.append("\n".join(metric_lines))

        body_lines = self._format_body()
        if body_lines:
            sections.append("\n".join(body_lines))

        recommendations = self._build_recommendations()
        if recommendations:
            rec_lines = ["Öneriler / Uyarılar:"]
            for item in recommendations:
                rec_lines.append(f"  * {item}")
            sections.append("\n".join(rec_lines))

        sections.append(self._build_footer())
        return "\n".join(sections)

    def _build_header(self) -> str:
        """Ortak başlık adımı."""
        title = self._get_report_title()
        line = "=" * len(title)
        return f"{line}\n{title}\n{line}"

    def _build_footer(self) -> str:
        """Ortak alt bilgi adımı."""
        house_name = self._context.house.name
        sim_time = self._context.scheduler.get_current_time()
        return f"--- Rapor Sonu ({house_name} | Simülasyon Saati: {sim_time}) ---"

    def _build_recommendations(self) -> list[str]:
        """Hook metodu: Alt sınıflar gerektiğinde uyarı/öneri listesi döndürebilir."""
        return []

    @abstractmethod
    def _get_report_title(self) -> str:
        """PrimitiveOperation: Rapor başlığını döndürür."""

    @abstractmethod
    def _collect_metrics(self) -> list[tuple[str, str]]:
        """PrimitiveOperation: Raporun üst özet metriklerini toplar."""

    @abstractmethod
    def _format_body(self) -> list[str]:
        """PrimitiveOperation: Raporun ana ayrıntı satırlarını oluşturur."""


class EnergyReportGenerator(HomeReportGenerator):
    """ConcreteClass: Evin anlık enerji tüketimi, oda dağılımı ve maliyet raporu."""

    def _get_report_title(self) -> str:
        return "AKILLI EV ENERJİ TÜKETİM RAPORU"

    def _all_devices(self) -> list[SmartComponent]:
        items: list[SmartComponent] = []
        for room in self._context.rooms.values():
            items.extend(room.get_children())
        return items

    def _collect_metrics(self) -> list[tuple[str, str]]:
        config = self._context.config
        total_watt = self._context.house.get_power_consumption()
        hourly_cost = config.estimate_hourly_cost(total_watt)
        over_threshold = config.is_power_over_threshold(total_watt)
        threshold_state = "EŞİK AŞILDI" if over_threshold else "Normal"

        all_devices = self._all_devices()
        active_count = sum(1 for dev in all_devices if dev.is_on())

        return [
            ("Toplam Anlık Güç", f"{total_watt:.2f} W"),
            ("Tahmini Saatlik Maliyet", f"{hourly_cost:.2f} TL ({config.kwh_unit_price:.2f} TL/kWh)"),
            ("Güç Uyarı Eşiği", f"{config.max_power_warning_watt:.2f} W ({threshold_state})"),
            ("Açık Cihaz Sayısı", f"{active_count} / {len(all_devices)}"),
        ]

    def _format_body(self) -> list[str]:
        lines = ["Oda Bazlı Güç Dağılımı:"]
        for room_name, room in self._context.rooms.items():
            children = room.get_children()
            on_count = sum(1 for child in children if child.is_on())
            lines.append(
                f"  - {room_name}: {room.get_power_consumption():.2f} W "
                f"({on_count}/{len(children)} cihaz aktif)"
            )

        all_devices = self._all_devices()
        if all_devices:
            top_device = max(all_devices, key=lambda dev: dev.get_power_consumption())
            lines.append(
                f"En Yüksek Tüketimli Cihaz: {top_device.name} "
                f"({top_device.get_power_consumption():.2f} W)"
            )
        return lines

    def _build_recommendations(self) -> list[str]:
        recommendations: list[str] = []
        config = self._context.config
        total_watt = self._context.house.get_power_consumption()

        if config.is_power_over_threshold(total_watt):
            recommendations.append(
                f"Anlık tüketim ({total_watt:.2f} W) tanımlı eşiği "
                f"({config.max_power_warning_watt:.2f} W) aştı; yüksek tüketimli cihazları kontrol edin."
            )

        for device in self._all_devices():
            watts = device.get_power_consumption()
            if device.is_on() and watts >= 100.0:
                recommendations.append(
                    f"'{device.name}' yüksek güç çekiyor ({watts:.2f} W); gerekmiyorsa kapatın veya sıcaklığı dengeleyin."
                )

        return recommendations


class SecurityReportGenerator(HomeReportGenerator):
    """ConcreteClass: Güvenlik modu, sensör durumu ve merkezi denetim özeti raporu."""

    def _get_report_title(self) -> str:
        return "AKILLI EV GÜVENLİK VE DENETİM RAPORU"

    def _collect_metrics(self) -> list[tuple[str, str]]:
        sensors = self._context.sensors
        active_sensors = sum(1 for sensor in sensors.values() if sensor.is_on())
        audit_log = self._context.config.get_audit_log()

        return [
            ("Aktif Güvenlik Modu", self._context.security.get_mode().value),
            ("Aktif Sensör Sayısı", f"{active_sensors} / {len(sensors)}"),
            ("Güvenlik Olay Sayısı", str(len(self._context.security.event_log))),
            ("Otomasyon Tetikleme Sayısı", str(len(self._context.automation.execution_log))),
            ("Toplam Denetim Kaydı", str(len(audit_log))),
        ]

    def _format_body(self) -> list[str]:
        lines = ["Sensör Durumları:"]
        for sensor_name, sensor in self._context.sensors.items():
            state_text = "AKTİF" if sensor.is_on() else "KAPALI"
            lines.append(f"  - {sensor_name} ({sensor.room_name}): {state_text}")

        audit_log = self._context.config.get_audit_log()
        lines.append("Son Denetim Kayıtları:")
        if not audit_log:
            lines.append("  - Henüz denetim kaydı bulunmuyor.")
        else:
            for entry in audit_log[-5:]:
                lines.append(f"  - {entry}")

        return lines

    def _build_recommendations(self) -> list[str]:
        recommendations: list[str] = []
        mode = self._context.security.get_mode()

        if mode == SecurityMode.ALARM:
            recommendations.append(
                "ACİL: Alarm aktif durumda; ihlal kaydını inceleyip geçerli PIN ile sistemi devre dışı bırakın."
            )
        elif mode == SecurityMode.DISARMED:
            recommendations.append(
                "Güvenlik sistemi Devre Dışı durumda; evden çıkarken veya gece modunda koruma etkinleştirilmelidir."
            )

        for sensor_name, sensor in self._context.sensors.items():
            if not sensor.is_on():
                recommendations.append(
                    f"Pasif sensör tespit edildi ({sensor_name}); tam güvenlik kapsamı için yeniden etkinleştirin."
                )

        return recommendations
