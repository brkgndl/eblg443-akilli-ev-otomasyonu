"""Abstract Factory kalıbı ile marka bazlı uyumlu cihaz aileleri üretimi."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from smart_home.base_devices import SmartLamp, SmartSensor, SmartThermostat
from smart_home.components import Room
from smart_home.hue_devices import HueDoorSensor, HueLamp, HueMotionSensor, HueThermostat
from smart_home.xiaomi_devices import (
    XiaomiDoorSensor,
    XiaomiLamp,
    XiaomiMotionSensor,
    XiaomiThermostat,
)


class SmartDeviceFactory(ABC):
    """AbstractFactory: Marka ailelerinden cihaz üreten soyut fabrika."""

    @abstractmethod
    def get_ecosystem_name(self) -> str:
        pass

    @abstractmethod
    def create_lamp(self, name: str, room_name: str) -> SmartLamp:
        pass

    @abstractmethod
    def create_thermostat(self, name: str, room_name: str) -> SmartThermostat:
        pass

    @abstractmethod
    def create_motion_sensor(self, name: str, room_name: str) -> SmartSensor:
        pass

    @abstractmethod
    def create_door_sensor(self, name: str, room_name: str) -> SmartSensor:
        pass


class PhilipsHueFactory(SmartDeviceFactory):
    """ConcreteFactory: Philips Hue (Zigbee) ürün ailesi fabrikası."""

    def __init__(self, bridge_id: str = "HUE-BRIDGE-01") -> None:
        self.bridge_id: str = bridge_id

    def get_ecosystem_name(self) -> str:
        return f"Philips Hue ({self.bridge_id})"

    def create_lamp(self, name: str, room_name: str) -> HueLamp:
        return HueLamp(name, room_name, bridge_id=self.bridge_id)

    def create_thermostat(self, name: str, room_name: str) -> HueThermostat:
        return HueThermostat(name, room_name, bridge_id=self.bridge_id)

    def create_motion_sensor(self, name: str, room_name: str) -> HueMotionSensor:
        return HueMotionSensor(name, room_name, bridge_id=self.bridge_id)

    def create_door_sensor(self, name: str, room_name: str) -> HueDoorSensor:
        return HueDoorSensor(name, room_name, bridge_id=self.bridge_id)


class XiaomiFactory(SmartDeviceFactory):
    """ConcreteFactory: Xiaomi MiHome (Wi-Fi) ürün ailesi fabrikası."""

    def __init__(self, hub_id: str = "MIHOME-HUB-01") -> None:
        self.hub_id: str = hub_id

    def get_ecosystem_name(self) -> str:
        return f"Xiaomi MiHome ({self.hub_id})"

    def create_lamp(self, name: str, room_name: str) -> XiaomiLamp:
        return XiaomiLamp(name, room_name, hub_id=self.hub_id)

    def create_thermostat(self, name: str, room_name: str) -> XiaomiThermostat:
        return XiaomiThermostat(name, room_name, hub_id=self.hub_id)

    def create_motion_sensor(self, name: str, room_name: str) -> XiaomiMotionSensor:
        return XiaomiMotionSensor(name, room_name, hub_id=self.hub_id)

    def create_door_sensor(self, name: str, room_name: str) -> XiaomiDoorSensor:
        return XiaomiDoorSensor(name, room_name, hub_id=self.hub_id)


def build_standard_room(
    room: Room,
    factory: SmartDeviceFactory,
    include_door_sensor: bool = False,
) -> dict[str, Any]:
    """Client: Somut marka sınıflarını bilmeden seçilen fabrika ile odayı kurar."""
    lamp = factory.create_lamp(f"{room.name} Lambası", room.name)
    thermostat = factory.create_thermostat(f"{room.name} Termostatı", room.name)
    motion_sensor = factory.create_motion_sensor(f"{room.name} Hareket Sensörü", room.name)

    room.add(lamp)
    room.add(thermostat)
    room.add(motion_sensor)

    devices: dict[str, Any] = {
        "lamp": lamp,
        "thermostat": thermostat,
        "motion_sensor": motion_sensor,
    }

    if include_door_sensor:
        door_sensor = factory.create_door_sensor(f"{room.name} Kapı Sensörü", room.name)
        room.add(door_sensor)
        devices["door_sensor"] = door_sensor

    return devices
