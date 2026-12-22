"""Adapter tasarım kalıbı (LegacyAirConditioner ve LegacyACAdapter) birim testleri."""

from __future__ import annotations

import unittest

from smart_home.adapters import LegacyACAdapter, LegacyAirConditioner
from smart_home.base_devices import SmartThermostat
from smart_home.commands import (
    CategoryPowerCommand,
    ControlPanel,
    SetTemperatureCommand,
    TurnOffCommand,
)
from smart_home.components import DeviceCategory, Room, SmartComponent
from smart_home.config import HomeSystemConfig
from smart_home.factories import PhilipsHueFactory, build_standard_room


class TestAdapter(unittest.TestCase):
    """Üçüncü parti eski tip klima adaptörünün sistemle entegrasyon testleri."""

    def setUp(self) -> None:
        HomeSystemConfig.reset_instance()
        self.legacy_ac = LegacyAirConditioner(model_name="Arçelik IR-9000", initial_celsius=22)
        self.adapter = LegacyACAdapter(
            name="Salon Eski Tip Klima",
            room_name="Salon",
            legacy_ac=self.legacy_ac,
        )

    def tearDown(self) -> None:
        HomeSystemConfig.reset_instance()

    def test_adaptee_is_independent_from_smart_component(self) -> None:
        self.assertNotIsInstance(self.legacy_ac, SmartComponent)
        self.assertNotIsInstance(self.legacy_ac, SmartThermostat)
        self.assertFalse(self.legacy_ac.is_running())
        self.assertEqual(self.legacy_ac.get_celsius(), 22)

    def test_adapter_implements_target_interfaces(self) -> None:
        self.assertIsInstance(self.adapter, SmartComponent)
        self.assertIsInstance(self.adapter, SmartThermostat)
        self.assertEqual(self.adapter.get_category(), DeviceCategory.THERMOSTAT)
        self.assertIs(self.adapter.get_adaptee(), self.legacy_ac)

    def test_power_control_delegates_to_adaptee(self) -> None:
        standby_power = self.adapter.get_power_consumption()
        self.assertEqual(standby_power, 2.5)
        self.assertFalse(self.adapter.is_on())

        self.adapter.turn_on()
        self.assertTrue(self.adapter.is_on())
        self.assertTrue(self.legacy_ac.is_running())
        self.assertGreater(self.adapter.get_power_consumption(), standby_power)

        self.adapter.turn_off()
        self.assertFalse(self.adapter.is_on())
        self.assertFalse(self.legacy_ac.is_running())
        self.assertEqual(self.adapter.get_power_consumption(), 2.5)

    def test_temperature_translation_and_range_validation(self) -> None:
        self.adapter.set_temperature(24.6)
        self.assertTrue(self.adapter.is_on())
        self.assertEqual(self.legacy_ac.get_celsius(), 25)
        self.assertEqual(self.adapter.get_temperature(), 25.0)
        # 25 °C -> 2.5 + 150.0 + |25 - 22| * 35.0 = 257.5 W
        self.assertEqual(self.adapter.get_power_consumption(), 257.5)

        with self.assertRaises(ValueError):
            self.adapter.set_temperature(10.0)
        with self.assertRaises(ValueError):
            self.adapter.set_temperature(33.0)
        with self.assertRaises(ValueError):
            LegacyAirConditioner("Hatalı", initial_celsius=35)

    def test_composite_room_and_category_integration(self) -> None:
        salon = Room("Salon")
        salon_devices = build_standard_room(salon, PhilipsHueFactory())
        salon.add(self.adapter)

        salon.turn_on()
        self.assertTrue(self.adapter.is_on())
        self.assertTrue(salon_devices["lamp"].is_on())

        expected_watt = round(
            sum(child.get_power_consumption() for child in salon.get_children()), 2
        )
        self.assertEqual(salon.get_power_consumption(), expected_watt)

        # Sadece lambalar kapatıldığında adaptörlü klima etkilenmemelidir.
        salon.turn_off_by_category(DeviceCategory.LAMP)
        self.assertFalse(salon_devices["lamp"].is_on())
        self.assertTrue(self.adapter.is_on())

        # Tüm oda kapatıldığında eski tip klima da kapanmalıdır.
        salon.turn_off()
        self.assertFalse(self.adapter.is_on())
        self.assertFalse(self.legacy_ac.is_running())

    def test_category_power_command_controls_adapter_as_thermostat(self) -> None:
        salon = Room("Salon")
        salon_devices = build_standard_room(salon, PhilipsHueFactory())
        salon.add(self.adapter)
        salon.turn_on()

        panel = ControlPanel()
        panel.run_command(CategoryPowerCommand(salon, DeviceCategory.THERMOSTAT, False))
        self.assertFalse(salon_devices["thermostat"].is_on())
        self.assertFalse(self.adapter.is_on())
        self.assertTrue(salon_devices["lamp"].is_on())

        panel.undo_last()
        self.assertTrue(salon_devices["thermostat"].is_on())
        self.assertTrue(self.adapter.is_on())

    def test_command_and_undo_integration(self) -> None:
        panel = ControlPanel()

        panel.run_command(SetTemperatureCommand(self.adapter, 26.0))
        self.assertTrue(self.adapter.is_on())
        self.assertEqual(self.adapter.get_temperature(), 26.0)

        panel.run_command(TurnOffCommand(self.adapter))
        self.assertFalse(self.adapter.is_on())

        panel.undo_last()
        self.assertTrue(self.adapter.is_on())
        self.assertEqual(self.adapter.get_temperature(), 26.0)

        panel.undo_last()
        self.assertFalse(self.adapter.is_on())
        self.assertEqual(self.adapter.get_temperature(), 22.0)

    def test_snapshot_and_restore_states(self) -> None:
        self.adapter.turn_on()
        snapshot = self.adapter.snapshot_states()

        self.adapter.turn_off()
        self.assertFalse(self.legacy_ac.is_running())

        self.adapter.restore_states(snapshot)
        self.assertTrue(self.adapter.is_on())
        self.assertTrue(self.legacy_ac.is_running())

    def test_status_includes_model_and_adapter_details(self) -> None:
        self.adapter.set_temperature(20.0)
        status = self.adapter.get_status(indent=2)
        self.assertIn("Adaptör", status)
        self.assertIn("Arçelik IR-9000", status)
        self.assertIn("AÇIK", status)
        self.assertIn("20.0 °C", status)
        self.assertIn("222.50 W", status)


if __name__ == "__main__":
    unittest.main()
