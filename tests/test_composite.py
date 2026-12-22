"""Composite kalıbı birim testleri."""

from __future__ import annotations

import unittest

from smart_home.components import DeviceCategory, Floor, House, Room, SmartComponent
from smart_home.factories import PhilipsHueFactory, XiaomiFactory, build_standard_room


class TestComposite(unittest.TestCase):
    """Ev -> Kat -> Oda -> Cihaz hiyerarşisi testleri."""

    def setUp(self) -> None:
        self.hue_factory = PhilipsHueFactory()
        self.xiaomi_factory = XiaomiFactory()

        self.house = House("Test Evi")
        self.floor1 = Floor("1. Kat")
        self.floor2 = Floor("2. Kat")

        self.salon = Room("Salon")
        self.yatak = Room("Yatak Odası")

        self.salon_devs = build_standard_room(self.salon, self.hue_factory)
        self.yatak_devs = build_standard_room(self.yatak, self.xiaomi_factory)

        self.floor1.add(self.salon)
        self.floor2.add(self.yatak)
        self.house.add(self.floor1)
        self.house.add(self.floor2)

    def test_abstract_component_cannot_be_instantiated(self) -> None:
        with self.assertRaises(TypeError):
            SmartComponent("Soyut")  # type: ignore[abstract]

    def test_hierarchical_turn_on_and_off(self) -> None:
        self.house.turn_on()
        self.assertTrue(self.salon_devs["lamp"].is_on())
        self.assertTrue(self.salon_devs["thermostat"].is_on())
        self.assertTrue(self.yatak_devs["lamp"].is_on())

        self.floor1.turn_off()
        self.assertFalse(self.salon_devs["lamp"].is_on())
        self.assertFalse(self.salon_devs["thermostat"].is_on())
        self.assertFalse(self.salon_devs["motion_sensor"].is_on())
        # 2. Kat etkilenmemelidir.
        self.assertTrue(self.yatak_devs["lamp"].is_on())

    def test_turn_off_by_category_only_affects_lamps(self) -> None:
        self.salon.turn_on()
        self.salon.turn_off_by_category(DeviceCategory.LAMP)

        self.assertFalse(self.salon_devs["lamp"].is_on())
        self.assertTrue(self.salon_devs["thermostat"].is_on())
        self.assertTrue(self.salon_devs["motion_sensor"].is_on())

    def test_power_consumption_aggregation(self) -> None:
        self.salon_devs["lamp"].turn_on()
        self.yatak_devs["thermostat"].set_temperature(24.0)

        salon_sum = round(
            sum(child.get_power_consumption() for child in self.salon.get_children()), 2
        )
        yatak_sum = round(
            sum(child.get_power_consumption() for child in self.yatak.get_children()), 2
        )

        self.assertEqual(self.salon.get_power_consumption(), salon_sum)
        self.assertEqual(self.floor1.get_power_consumption(), salon_sum)
        self.assertEqual(self.yatak.get_power_consumption(), yatak_sum)
        self.assertEqual(self.house.get_power_consumption(), round(salon_sum + yatak_sum, 2))

    def test_add_and_remove_component(self) -> None:
        extra_lamp = self.hue_factory.create_lamp("Okuma Lambası", "Salon")
        extra_lamp.turn_on()
        before_power = self.salon.get_power_consumption()

        self.salon.add(extra_lamp)
        self.assertIn(extra_lamp, self.salon.get_children())
        self.assertGreater(self.salon.get_power_consumption(), before_power)

        self.salon.remove(extra_lamp)
        self.assertNotIn(extra_lamp, self.salon.get_children())
        self.assertEqual(self.salon.get_power_consumption(), before_power)

    def test_snapshot_and_restore_states_with_duplicate_device_names(self) -> None:
        # İki ayrı odada aynı isimli cihaz olsa bile nesne bazlı anahtarlar karışmamalıdır.
        lamp1 = self.hue_factory.create_lamp("Tavan Lambası", "Salon")
        lamp2 = self.xiaomi_factory.create_lamp("Tavan Lambası", "Yatak Odası")
        self.salon.add(lamp1)
        self.yatak.add(lamp2)

        lamp1.turn_on()
        lamp2.turn_off()

        snapshot = self.house.snapshot_states()
        self.house.turn_off()
        self.assertFalse(lamp1.is_on())

        self.house.restore_states(snapshot)
        self.assertTrue(lamp1.is_on())
        self.assertFalse(lamp2.is_on())


if __name__ == "__main__":
    unittest.main()
