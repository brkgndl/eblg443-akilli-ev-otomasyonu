"""Soyut akıllı ev cihaz taban sınıfları (AbstractProduct ve Composite Leaf)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from smart_home.components import DeviceCategory, SmartComponent
from smart_home.observer import EventType, SensorEvent, SensorObserver, SensorSubject


class SmartDevice(SmartComponent, ABC):
    """Composite Leaf: Tekil cihazlar için ortak taban sınıf."""

    def __init__(self, name: str, room_name: str, brand: str, protocol: str) -> None:
        super().__init__(name)
        self.room_name: str = room_name
        self.brand: str = brand
        self.protocol: str = protocol
        self._is_on: bool = False

    def turn_on(self) -> None:
        self._is_on = True

    def turn_off(self) -> None:
        self._is_on = False

    def turn_on_by_category(self, category: DeviceCategory) -> None:
        if self.get_category() == category:
            self.turn_on()

    def turn_off_by_category(self, category: DeviceCategory) -> None:
        if self.get_category() == category:
            self.turn_off()

    def is_on(self) -> bool:
        return self._is_on

    def snapshot_states(self) -> dict[SmartComponent, bool]:
        return {self: self._is_on}

    def restore_states(self, states: dict[SmartComponent, bool]) -> None:
        if self in states:
            if states[self]:
                self.turn_on()
            else:
                self.turn_off()


class SmartLamp(SmartDevice, ABC):
    """AbstractProduct: Soyut akıllı lamba sınıfı."""

    def __init__(self, name: str, room_name: str, brand: str, protocol: str) -> None:
        super().__init__(name, room_name, brand, protocol)
        self._brightness: int = 100

    def get_category(self) -> DeviceCategory:
        return DeviceCategory.LAMP

    def turn_on(self) -> None:
        if self._brightness == 0:
            self._brightness = 100
        self._is_on = True

    def set_brightness(self, level: int) -> None:
        if not 0 <= level <= 100:
            raise ValueError("Parlaklık seviyesi 0 ile 100 arasında olmalıdır.")
        self._brightness = level
        self._is_on = level > 0

    def get_brightness(self) -> int:
        return self._brightness


class SmartThermostat(SmartDevice, ABC):
    """AbstractProduct: Soyut akıllı termostat sınıfı."""

    def __init__(
        self,
        name: str,
        room_name: str,
        brand: str,
        protocol: str,
        min_temp: float,
        max_temp: float,
        default_temp: float = 21.0,
    ) -> None:
        super().__init__(name, room_name, brand, protocol)
        self.min_temp: float = min_temp
        self.max_temp: float = max_temp
        self._temperature: float = default_temp

    def get_category(self) -> DeviceCategory:
        return DeviceCategory.THERMOSTAT

    def set_temperature(self, temp: float) -> None:
        if not self.min_temp <= temp <= self.max_temp:
            raise ValueError(
                f"Sıcaklık {self.min_temp} ile {self.max_temp} °C arasında olmalıdır."
            )
        self._temperature = round(float(temp), 1)
        self._is_on = True

    def get_temperature(self) -> float:
        return self._temperature


class SmartSensor(SmartDevice, SensorSubject, ABC):
    """AbstractProduct ve Observer Subject: Soyut sensör sınıfı."""

    def __init__(self, name: str, room_name: str, brand: str, protocol: str) -> None:
        super().__init__(name, room_name, brand, protocol)
        # Sensörler başlangıçta aktif olur.
        self._is_on = True
        self._observers: list[SensorObserver] = []

    def get_category(self) -> DeviceCategory:
        return DeviceCategory.SENSOR

    def attach(self, observer: SensorObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: SensorObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: SensorEvent) -> None:
        for observer in list(self._observers):
            observer.update(event)

    @abstractmethod
    def get_event_type(self) -> EventType:
        pass

    @abstractmethod
    def get_sensor_kind(self) -> str:
        pass

    def trigger(self, details: str = "") -> SensorEvent | None:
        if not self._is_on:
            return None
        timestamp = datetime.now().strftime("%H:%M:%S")
        event = SensorEvent(
            sensor_name=self.name,
            room_name=self.room_name,
            event_type=self.get_event_type(),
            brand=self.brand,
            timestamp=timestamp,
            details=details,
        )
        self.notify(event)
        return event
