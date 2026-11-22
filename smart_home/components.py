"""Composite tasarim kalibi ile ev, kat, oda ve cihaz hiyerarsisi."""

from abc import ABC, abstractmethod
from enum import Enum


class DeviceCategory(Enum):
    """Bilesen kategorileri."""

    LAMP = "lamba"
    THERMOSTAT = "termostat"
    SENSOR = "sensor"
    GROUP = "grup"


class SmartComponent(ABC):
    """Composite kalibindaki ortak bilesen (Component) arayuzu."""

    def __init__(self, name):
        self.name = name

    @abstractmethod
    def turn_on(self):
        pass

    @abstractmethod
    def turn_off(self):
        pass

    @abstractmethod
    def turn_on_by_category(self, category):
        pass

    @abstractmethod
    def turn_off_by_category(self, category):
        pass

    @abstractmethod
    def get_power_consumption(self):
        pass

    @abstractmethod
    def is_on(self):
        pass

    @abstractmethod
    def get_category(self):
        pass

    @abstractmethod
    def get_status(self, indent=0):
        pass

    @abstractmethod
    def snapshot_states(self):
        pass

    @abstractmethod
    def restore_states(self, states):
        pass


class DeviceGroup(SmartComponent):
    """Composite: Ev, kat ve oda gibi alt bilesenleri iceren grup sinifi."""

    group_type = "Grup"

    def __init__(self, name):
        super().__init__(name)
        self._children = []

    def add(self, component):
        if component not in self._children:
            self._children.append(component)

    def remove(self, component):
        if component in self._children:
            self._children.remove(component)

    def get_children(self):
        return list(self._children)

    def turn_on(self):
        for child in self._children:
            child.turn_on()

    def turn_off(self):
        for child in self._children:
            child.turn_off()

    def turn_on_by_category(self, category):
        for child in self._children:
            child.turn_on_by_category(category)

    def turn_off_by_category(self, category):
        for child in self._children:
            child.turn_off_by_category(category)

    def get_power_consumption(self):
        total = sum(child.get_power_consumption() for child in self._children)
        return round(total, 2)

    def is_on(self):
        return any(child.is_on() for child in self._children)

    def get_category(self):
        return DeviceCategory.GROUP

    def get_status(self, indent=0):
        prefix = " " * indent
        state_text = "ACIK" if self.is_on() else "KAPALI"
        total_watt = self.get_power_consumption()
        lines = [
            f"{prefix}[{self.group_type}] {self.name} ({state_text}) - Toplam Guc: {total_watt:.2f} W"
        ]
        for child in self._children:
            lines.append(child.get_status(indent + 2))
        return "\n".join(lines)

    def snapshot_states(self):
        states = {}
        for child in self._children:
            states.update(child.snapshot_states())
        return states

    def restore_states(self, states):
        for child in self._children:
            child.restore_states(states)


class Room(DeviceGroup):
    """Composite: Cihazlari iceren oda grubu."""

    group_type = "Oda"


class Floor(DeviceGroup):
    """Composite: Odalari iceren kat grubu."""

    group_type = "Kat"


class House(DeviceGroup):
    """Composite: Katlari iceren ev grubu."""

    group_type = "Ev"
