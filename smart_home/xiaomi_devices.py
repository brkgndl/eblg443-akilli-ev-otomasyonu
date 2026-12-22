"""Xiaomi MiHome (Wi-Fi / MiHome Hub) somut cihaz ailesi."""

from __future__ import annotations

from smart_home.base_devices import SmartLamp, SmartSensor, SmartThermostat
from smart_home.observer import EventType


class XiaomiLamp(SmartLamp):
    """ConcreteProduct: Xiaomi eco-mod destekli lamba."""

    def __init__(self, name: str, room_name: str, hub_id: str = "MIHOME-HUB-01") -> None:
        super().__init__(name, room_name, brand="Xiaomi", protocol=f"Wi-Fi ({hub_id})")
        self.eco_mode: bool = False

    def set_eco_mode(self, enabled: bool) -> None:
        self.eco_mode = enabled

    def get_power_consumption(self) -> float:
        if not self._is_on:
            return 0.8
        active = 10.2 * (self._brightness / 100.0)
        if self.eco_mode:
            active *= 0.75
        return round(0.8 + active, 2)

    def get_status(self, indent: int = 0) -> str:
        prefix = " " * indent
        durum = "AÇIK" if self._is_on else "KAPALI"
        eco_text = "Açık" if self.eco_mode else "Kapalı"
        return (
            f"{prefix}- [Lamba | {self.brand} | {self.protocol}] {self.name}: "
            f"{durum} | Parlaklık: %{self._brightness} | Eco Mod: {eco_text} | "
            f"Güç: {self.get_power_consumption():.2f} W"
        )


class XiaomiThermostat(SmartThermostat):
    """ConcreteProduct: Xiaomi akıllı termostat."""

    def __init__(self, name: str, room_name: str, hub_id: str = "MIHOME-HUB-01") -> None:
        super().__init__(
            name,
            room_name,
            brand="Xiaomi",
            protocol=f"Wi-Fi ({hub_id})",
            min_temp=12.0,
            max_temp=30.0,
        )

    def get_power_consumption(self) -> float:
        if not self._is_on:
            return 1.5
        heating_load = max(0.0, self._temperature - 18.0) * 10.5
        return round(1.5 + heating_load, 2)

    def get_status(self, indent: int = 0) -> str:
        prefix = " " * indent
        durum = "AÇIK" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [Termostat | {self.brand} | {self.protocol}] {self.name}: "
            f"{durum} | Hedef: {self._temperature:.1f} °C | Güç: {self.get_power_consumption():.2f} W"
        )


class XiaomiMotionSensor(SmartSensor):
    """ConcreteProduct: Xiaomi hareket sensörü."""

    def __init__(self, name: str, room_name: str, hub_id: str = "MIHOME-HUB-01") -> None:
        super().__init__(name, room_name, brand="Xiaomi", protocol=f"Wi-Fi ({hub_id})")

    def get_event_type(self) -> EventType:
        return EventType.MOTION_DETECTED

    def get_sensor_kind(self) -> str:
        return "Hareket Sensörü"

    def get_power_consumption(self) -> float:
        return 0.6 if self._is_on else 0.0

    def get_status(self, indent: int = 0) -> str:
        prefix = " " * indent
        durum = "AKTİF" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [{self.get_sensor_kind()} | {self.brand} | {self.protocol}] "
            f"{self.name}: {durum} | Güç: {self.get_power_consumption():.2f} W"
        )


class XiaomiDoorSensor(SmartSensor):
    """ConcreteProduct: Xiaomi kapı sensörü."""

    def __init__(self, name: str, room_name: str, hub_id: str = "MIHOME-HUB-01") -> None:
        super().__init__(name, room_name, brand="Xiaomi", protocol=f"Wi-Fi ({hub_id})")

    def get_event_type(self) -> EventType:
        return EventType.DOOR_OPENED

    def get_sensor_kind(self) -> str:
        return "Kapı Sensörü"

    def get_power_consumption(self) -> float:
        return 0.5 if self._is_on else 0.0

    def get_status(self, indent: int = 0) -> str:
        prefix = " " * indent
        durum = "AKTİF" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [{self.get_sensor_kind()} | {self.brand} | {self.protocol}] "
            f"{self.name}: {durum} | Güç: {self.get_power_consumption():.2f} W"
        )
