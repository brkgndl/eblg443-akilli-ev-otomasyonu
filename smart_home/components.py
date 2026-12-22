"""Composite tasarım kalıbı ile ev, kat, oda ve cihaz hiyerarşisi."""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum


class DeviceCategory(Enum):
    """Bileşen kategorileri."""

    LAMP = "lamba"
    THERMOSTAT = "termostat"
    SENSOR = "sensör"
    GROUP = "grup"


class SmartComponent(ABC):
    """Composite kalıbındaki ortak bileşen (Component) arayüzü."""

    def __init__(self, name: str) -> None:
        self.name: str = name

    @abstractmethod
    def turn_on(self) -> None:
        pass

    @abstractmethod
    def turn_off(self) -> None:
        pass

    @abstractmethod
    def turn_on_by_category(self, category: DeviceCategory) -> None:
        pass

    @abstractmethod
    def turn_off_by_category(self, category: DeviceCategory) -> None:
        pass

    @abstractmethod
    def get_power_consumption(self) -> float:
        pass

    @abstractmethod
    def is_on(self) -> bool:
        pass

    @abstractmethod
    def get_category(self) -> DeviceCategory:
        pass

    @abstractmethod
    def get_status(self, indent: int = 0) -> str:
        pass

    @abstractmethod
    def snapshot_states(self) -> dict[SmartComponent, bool]:
        pass

    @abstractmethod
    def restore_states(self, states: dict[SmartComponent, bool]) -> None:
        pass


class DeviceGroup(SmartComponent):
    """Composite: Ev, kat ve oda gibi alt bileşenleri içeren grup sınıfı."""

    group_type: str = "Grup"

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._children: list[SmartComponent] = []

    def add(self, component: SmartComponent) -> None:
        if component not in self._children:
            self._children.append(component)

    def remove(self, component: SmartComponent) -> None:
        if component in self._children:
            self._children.remove(component)

    def get_children(self) -> list[SmartComponent]:
        return list(self._children)

    def turn_on(self) -> None:
        for child in self._children:
            child.turn_on()

    def turn_off(self) -> None:
        for child in self._children:
            child.turn_off()

    def turn_on_by_category(self, category: DeviceCategory) -> None:
        for child in self._children:
            child.turn_on_by_category(category)

    def turn_off_by_category(self, category: DeviceCategory) -> None:
        for child in self._children:
            child.turn_off_by_category(category)

    def get_power_consumption(self) -> float:
        total = sum(child.get_power_consumption() for child in self._children)
        return round(total, 2)

    def is_on(self) -> bool:
        return any(child.is_on() for child in self._children)

    def get_category(self) -> DeviceCategory:
        return DeviceCategory.GROUP

    def get_status(self, indent: int = 0) -> str:
        prefix = " " * indent
        state_text = "AÇIK" if self.is_on() else "KAPALI"
        total_watt = self.get_power_consumption()
        lines = [
            f"{prefix}[{self.group_type}] {self.name} ({state_text}) - Toplam Güç: {total_watt:.2f} W"
        ]
        for child in self._children:
            lines.append(child.get_status(indent + 2))
        return "\n".join(lines)

    def snapshot_states(self) -> dict[SmartComponent, bool]:
        states: dict[SmartComponent, bool] = {}
        for child in self._children:
            states.update(child.snapshot_states())
        return states

    def restore_states(self, states: dict[SmartComponent, bool]) -> None:
        for child in self._children:
            child.restore_states(states)


class Room(DeviceGroup):
    """Composite: Cihazları içeren oda grubu."""

    group_type: str = "Oda"


class Floor(DeviceGroup):
    """Composite: Odaları içeren kat grubu."""

    group_type: str = "Kat"


class House(DeviceGroup):
    """Composite: Katları içeren ev grubu."""

    group_type: str = "Ev"
