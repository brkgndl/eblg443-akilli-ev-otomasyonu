"""Command kalıbı, makro senaryolar ve zamanlayıcı testleri."""

from __future__ import annotations

import unittest

from smart_home.commands import (
    CategoryPowerCommand,
    Command,
    ControlPanel,
    MacroCommand,
    SetBrightnessCommand,
    SetSecurityModeCommand,
    SetTemperatureCommand,
    TurnOffCommand,
    TurnOnCommand,
)
from smart_home.components import DeviceCategory, Room
from smart_home.config import HomeSystemConfig
from smart_home.factories import PhilipsHueFactory, build_standard_room
from smart_home.scheduler import CommandScheduler
from smart_home.security import SecurityMode, SecuritySystem


class _OrderTrackerCommand(Command):
    """MacroCommand çalıştırma ve ters sırada geri alma sırasını test etmek için yardımcı."""

    def __init__(self, label: str, log: list[str]) -> None:
        self.label: str = label
        self.log: list[str] = log

    def execute(self) -> str:
        self.log.append(f"exec:{self.label}")
        return f"exec:{self.label}"

    def undo(self) -> str:
        self.log.append(f"undo:{self.label}")
        return f"undo:{self.label}"

    def description(self) -> str:
        return self.label


class TestCommand(unittest.TestCase):
    """Command, MacroCommand, ControlPanel ve CommandScheduler testleri."""

    def setUp(self) -> None:
        HomeSystemConfig.reset_instance()
        self.room = Room("Salon")
        self.devices = build_standard_room(self.room, PhilipsHueFactory())
        self.lamp = self.devices["lamp"]
        self.thermostat = self.devices["thermostat"]
        self.security = SecuritySystem(pin="1234")
        self.panel = ControlPanel()

    def tearDown(self) -> None:
        HomeSystemConfig.reset_instance()

    def test_single_commands_and_undo(self) -> None:
        self.panel.run_command(TurnOnCommand(self.lamp))
        self.assertTrue(self.lamp.is_on())
        self.panel.undo_last()
        self.assertFalse(self.lamp.is_on())

        self.panel.run_command(SetBrightnessCommand(self.lamp, 40))
        self.assertTrue(self.lamp.is_on())
        self.assertEqual(self.lamp.get_brightness(), 40)
        self.panel.undo_last()
        self.assertFalse(self.lamp.is_on())
        self.assertEqual(self.lamp.get_brightness(), 100)

        self.panel.run_command(SetTemperatureCommand(self.thermostat, 24.5))
        self.assertTrue(self.thermostat.is_on())
        self.assertEqual(self.thermostat.get_temperature(), 24.5)
        self.panel.undo_last()
        self.assertFalse(self.thermostat.is_on())
        self.assertEqual(self.thermostat.get_temperature(), 21.0)

    def test_room_turn_off_undo_restores_partial_states(self) -> None:
        self.lamp.turn_on()
        self.thermostat.turn_off()
        self.panel.run_command(TurnOffCommand(self.room))
        self.assertFalse(self.lamp.is_on())
        self.assertFalse(self.devices["motion_sensor"].is_on())

        self.panel.undo_last()
        self.assertTrue(self.lamp.is_on())
        self.assertFalse(self.thermostat.is_on())
        self.assertTrue(self.devices["motion_sensor"].is_on())

    def test_category_command_and_security_command_undo(self) -> None:
        self.lamp.turn_on()
        self.thermostat.turn_on()

        self.panel.run_command(CategoryPowerCommand(self.room, DeviceCategory.LAMP, False))
        self.assertFalse(self.lamp.is_on())
        self.assertTrue(self.thermostat.is_on())
        self.panel.undo_last()
        self.assertTrue(self.lamp.is_on())

        self.panel.run_command(SetSecurityModeCommand(self.security, SecurityMode.ARMED_HOME))
        self.assertEqual(self.security.get_mode(), SecurityMode.ARMED_HOME)
        self.panel.undo_last()
        self.assertEqual(self.security.get_mode(), SecurityMode.DISARMED)

    def test_macro_command_executes_and_undoes_in_reverse_order(self) -> None:
        trace: list[str] = []
        macro = MacroCommand(
            "Sıralı Test",
            [
                _OrderTrackerCommand("1", trace),
                _OrderTrackerCommand("2", trace),
                _OrderTrackerCommand("3", trace),
            ],
        )
        self.panel.register_scenario("Test", macro)
        self.panel.run_scenario("Test")
        self.assertEqual(trace, ["exec:1", "exec:2", "exec:3"])

        self.panel.undo_last()
        self.assertEqual(trace, ["exec:1", "exec:2", "exec:3", "undo:3", "undo:2", "undo:1"])

    def test_control_panel_empty_undo_and_unknown_scenario(self) -> None:
        message = self.panel.undo_last()
        self.assertIn("bulunamadı", message)
        with self.assertRaises(KeyError):
            self.panel.run_scenario("Olmayan Senaryo")

    def test_scheduler_chronological_execution(self) -> None:
        scheduler = CommandScheduler(self.panel, start_time="08:00")
        scheduler.schedule("23:00", TurnOffCommand(self.lamp))
        scheduler.schedule("19:30", TurnOnCommand(self.lamp))

        outputs = scheduler.advance_to("20:00")
        self.assertEqual(len(outputs), 1)
        self.assertIn("[19:30]", outputs[0])
        self.assertTrue(self.lamp.is_on())
        self.assertEqual(scheduler.get_current_time(), "20:00")

        outputs2 = scheduler.advance_to("23:00")
        self.assertEqual(scheduler.get_current_time(), "23:00")
        self.assertEqual(len(outputs2), 1)
        self.assertIn("[23:00]", outputs2[0])
        self.assertFalse(self.lamp.is_on())
        self.assertEqual(scheduler.get_pending_tasks(), [])

        with self.assertRaises(ValueError):
            scheduler.advance_to("10:00")


if __name__ == "__main__":
    unittest.main()
