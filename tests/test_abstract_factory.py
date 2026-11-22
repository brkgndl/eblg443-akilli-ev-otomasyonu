"""Abstract Factory kalibi birim testleri."""

import unittest

from smart_home.components import Room
from smart_home.devices import (
    HueDoorSensor,
    HueLamp,
    HueMotionSensor,
    HueThermostat,
    SmartLamp,
    SmartSensor,
    SmartThermostat,
    XiaomiDoorSensor,
    XiaomiLamp,
    XiaomiMotionSensor,
    XiaomiThermostat,
)
from smart_home.factories import (
    PhilipsHueFactory,
    SmartDeviceFactory,
    XiaomiFactory,
    build_standard_room,
)


class TestAbstractFactory(unittest.TestCase):
    """Marka fabrikalari ve urun aileleri icin testler."""

    def test_abstract_classes_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            SmartDeviceFactory()
        with self.assertRaises(TypeError):
            SmartLamp("L", "Salon", "Test", "Test")
        with self.assertRaises(TypeError):
            SmartThermostat("T", "Salon", "Test", "Test", 10.0, 30.0)
        with self.assertRaises(TypeError):
            SmartSensor("S", "Salon", "Test", "Test")

    def test_philips_hue_factory_creates_consistent_family(self):
        factory = PhilipsHueFactory("HUE-TEST-01")
        lamp = factory.create_lamp("Salon Lambasi", "Salon")
        thermostat = factory.create_thermostat("Salon Termostati", "Salon")
        motion = factory.create_motion_sensor("Salon Hareket", "Salon")
        door = factory.create_door_sensor("Giris Kapi", "Giris")

        self.assertIsInstance(lamp, HueLamp)
        self.assertIsInstance(thermostat, HueThermostat)
        self.assertIsInstance(motion, HueMotionSensor)
        self.assertIsInstance(door, HueDoorSensor)

        for device in (lamp, thermostat, motion, door):
            self.assertEqual(device.brand, "Philips Hue")
            self.assertIn("Zigbee", device.protocol)
            self.assertIn("HUE-TEST-01", device.protocol)

    def test_xiaomi_factory_creates_consistent_family(self):
        factory = XiaomiFactory("MI-TEST-01")
        lamp = factory.create_lamp("Yatak Lambasi", "Yatak Odasi")
        thermostat = factory.create_thermostat("Yatak Termostati", "Yatak Odasi")
        motion = factory.create_motion_sensor("Yatak Hareket", "Yatak Odasi")
        door = factory.create_door_sensor("Balkon Kapi", "Yatak Odasi")

        self.assertIsInstance(lamp, XiaomiLamp)
        self.assertIsInstance(thermostat, XiaomiThermostat)
        self.assertIsInstance(motion, XiaomiMotionSensor)
        self.assertIsInstance(door, XiaomiDoorSensor)

        for device in (lamp, thermostat, motion, door):
            self.assertEqual(device.brand, "Xiaomi")
            self.assertIn("Wi-Fi", device.protocol)
            self.assertIn("MI-TEST-01", device.protocol)

    def test_brand_specific_features_and_validation(self):
        hue_lamp = PhilipsHueFactory().create_lamp("Hue", "Salon")
        self.assertIsInstance(hue_lamp, HueLamp)
        hue_lamp.set_color_temp(4500)
        self.assertEqual(hue_lamp.color_temp, 4500)
        with self.assertRaises(ValueError):
            hue_lamp.set_color_temp(9000)

        xiaomi_lamp = XiaomiFactory().create_lamp("Mi", "Yatak")
        self.assertIsInstance(xiaomi_lamp, XiaomiLamp)
        xiaomi_lamp.turn_on()
        normal_power = xiaomi_lamp.get_power_consumption()
        xiaomi_lamp.set_eco_mode(True)
        eco_power = xiaomi_lamp.get_power_consumption()
        self.assertLess(eco_power, normal_power)

        xiaomi_thermostat = XiaomiFactory().create_thermostat("MiT", "Yatak")
        with self.assertRaises(ValueError):
            xiaomi_thermostat.set_temperature(35.0)

    def test_build_standard_room_works_with_any_factory(self):
        hue_room = Room("Salon")
        hue_devices = build_standard_room(hue_room, PhilipsHueFactory(), include_door_sensor=True)
        self.assertEqual(len(hue_room.get_children()), 4)
        self.assertEqual(hue_devices["lamp"].brand, "Philips Hue")
        self.assertEqual(hue_devices["door_sensor"].brand, "Philips Hue")

        xiaomi_room = Room("Calisma Odasi")
        xiaomi_devices = build_standard_room(xiaomi_room, XiaomiFactory(), include_door_sensor=False)
        self.assertEqual(len(xiaomi_room.get_children()), 3)
        self.assertEqual(xiaomi_devices["lamp"].brand, "Xiaomi")
        self.assertEqual(xiaomi_devices["thermostat"].brand, "Xiaomi")


if __name__ == "__main__":
    unittest.main()
