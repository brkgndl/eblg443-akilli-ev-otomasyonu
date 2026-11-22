"""Abstract Factory kalibi ile marka bazli uyumlu cihaz aileleri uretimi."""

from abc import ABC, abstractmethod

from smart_home.devices import (
    HueDoorSensor,
    HueLamp,
    HueMotionSensor,
    HueThermostat,
    XiaomiDoorSensor,
    XiaomiLamp,
    XiaomiMotionSensor,
    XiaomiThermostat,
)


class SmartDeviceFactory(ABC):
    """AbstractFactory: Marka ailelerinden cihaz ureten soyut fabrika."""

    @abstractmethod
    def get_ecosystem_name(self):
        pass

    @abstractmethod
    def create_lamp(self, name, room_name):
        pass

    @abstractmethod
    def create_thermostat(self, name, room_name):
        pass

    @abstractmethod
    def create_motion_sensor(self, name, room_name):
        pass

    @abstractmethod
    def create_door_sensor(self, name, room_name):
        pass


class PhilipsHueFactory(SmartDeviceFactory):
    """ConcreteFactory: Philips Hue (Zigbee) urun ailesi fabrikasi."""

    def __init__(self, bridge_id="HUE-BRIDGE-01"):
        self.bridge_id = bridge_id

    def get_ecosystem_name(self):
        return f"Philips Hue ({self.bridge_id})"

    def create_lamp(self, name, room_name):
        return HueLamp(name, room_name, bridge_id=self.bridge_id)

    def create_thermostat(self, name, room_name):
        return HueThermostat(name, room_name, bridge_id=self.bridge_id)

    def create_motion_sensor(self, name, room_name):
        return HueMotionSensor(name, room_name, bridge_id=self.bridge_id)

    def create_door_sensor(self, name, room_name):
        return HueDoorSensor(name, room_name, bridge_id=self.bridge_id)


class XiaomiFactory(SmartDeviceFactory):
    """ConcreteFactory: Xiaomi MiHome (Wi-Fi) urun ailesi fabrikasi."""

    def __init__(self, hub_id="MIHOME-HUB-01"):
        self.hub_id = hub_id

    def get_ecosystem_name(self):
        return f"Xiaomi MiHome ({self.hub_id})"

    def create_lamp(self, name, room_name):
        return XiaomiLamp(name, room_name, hub_id=self.hub_id)

    def create_thermostat(self, name, room_name):
        return XiaomiThermostat(name, room_name, hub_id=self.hub_id)

    def create_motion_sensor(self, name, room_name):
        return XiaomiMotionSensor(name, room_name, hub_id=self.hub_id)

    def create_door_sensor(self, name, room_name):
        return XiaomiDoorSensor(name, room_name, hub_id=self.hub_id)


def build_standard_room(room, factory, include_door_sensor=False):
    # Client: Somut marka siniflarini bilmeden secilen fabrika ile odayi kurar.
    lamp = factory.create_lamp(f"{room.name} Lambasi", room.name)
    thermostat = factory.create_thermostat(f"{room.name} Termostati", room.name)
    motion_sensor = factory.create_motion_sensor(f"{room.name} Hareket Sensoru", room.name)

    room.add(lamp)
    room.add(thermostat)
    room.add(motion_sensor)

    devices = {
        "lamp": lamp,
        "thermostat": thermostat,
        "motion_sensor": motion_sensor,
    }

    if include_door_sensor:
        door_sensor = factory.create_door_sensor(f"{room.name} Kapi Sensoru", room.name)
        room.add(door_sensor)
        devices["door_sensor"] = door_sensor

    return devices
