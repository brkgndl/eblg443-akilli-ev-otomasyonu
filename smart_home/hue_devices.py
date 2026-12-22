"""Philips Hue (Zigbee / Hue Bridge) somut cihaz ailesi."""

from __future__ import annotations

from smart_home.base_devices import SmartLamp, SmartSensor, SmartThermostat
from smart_home.observer import EventType


class HueLamp(SmartLamp):
    """ConcreteProduct: Philips Hue renk sıcaklığı destekli lamba."""

    def __init__(self, name: str, room_name: str, bridge_id: str = "HUE-BRIDGE-01") -> None:
        super().__init__(name, room_name, brand="Philips Hue", protocol=f"Zigbee ({bridge_id})")
        self.color_temp: int = 3000

    def set_color_temp(self, kelvin: int) -> None:
        if not 2000 <= kelvin <= 6500:
            raise ValueError("Renk sıcaklığı 2000K ile 6500K arasında olmalıdır.")
        self.color_temp = kelvin

    def get_power_consumption(self) -> float:
        if not self._is_on:
            return 0.4
        return round(0.4 + 9.1 * (self._brightness / 100.0), 2)

    def get_status(self, indent: int = 0) -> str:
        prefix = " " * indent
        durum = "AÇIK" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [Lamba | {self.brand} | {self.protocol}] {self.name}: "
            f"{durum} | Parlaklık: %{self._brightness} | Renk: {self.color_temp}K | "
            f"Güç: {self.get_power_consumption():.2f} W"
        )


class HueThermostat(SmartThermostat):
    """ConcreteProduct: Philips Hue akıllı termostat."""

    def __init__(self, name: str, room_name: str, bridge_id: str = "HUE-BRIDGE-01") -> None:
        super().__init__(
            name,
            room_name,
            brand="Philips Hue",
            protocol=f"Zigbee ({bridge_id})",
            min_temp=10.0,
            max_temp=32.0,
        )

    def get_power_consumption(self) -> float:
        if not self._is_on:
            return 1.2
        heating_load = max(0.0, self._temperature - 18.0) * 12.0
        return round(1.2 + heating_load, 2)

    def get_status(self, indent: int = 0) -> str:
        prefix = " " * indent
        durum = "AÇIK" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [Termostat | {self.brand} | {self.protocol}] {self.name}: "
            f"{durum} | Hedef: {self._temperature:.1f} °C | Güç: {self.get_power_consumption():.2f} W"
        )


class HueMotionSensor(SmartSensor):
    """ConcreteProduct: Philips Hue hareket sensörü."""

    def __init__(self, name: str, room_name: str, bridge_id: str = "HUE-BRIDGE-01") -> None:
        super().__init__(name, room_name, brand="Philips Hue", protocol=f"Zigbee ({bridge_id})")

    def get_event_type(self) -> EventType:
        return EventType.MOTION_DETECTED

    def get_sensor_kind(self) -> str:
        return "Hareket Sensörü"

    def get_power_consumption(self) -> float:
        return 0.2 if self._is_on else 0.0

    def get_status(self, indent: int = 0) -> str:
        prefix = " " * indent
        durum = "AKTİF" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [{self.get_sensor_kind()} | {self.brand} | {self.protocol}] "
            f"{self.name}: {durum} | Güç: {self.get_power_consumption():.2f} W"
        )


class HueDoorSensor(SmartSensor):
    """ConcreteProduct: Philips Hue kapı sensörü."""

    def __init__(self, name: str, room_name: str, bridge_id: str = "HUE-BRIDGE-01") -> None:
        super().__init__(name, room_name, brand="Philips Hue", protocol=f"Zigbee ({bridge_id})")

    def get_event_type(self) -> EventType:
        return EventType.DOOR_OPENED

    def get_sensor_kind(self) -> str:
        return "Kapı Sensörü"

    def get_power_consumption(self) -> float:
        return 0.15 if self._is_on else 0.0

    def get_status(self, indent: int = 0) -> str:
        prefix = " " * indent
        durum = "AKTİF" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [{self.get_sensor_kind()} | {self.brand} | {self.protocol}] "
            f"{self.name}: {durum} | Güç: {self.get_power_consumption():.2f} W"
        )
