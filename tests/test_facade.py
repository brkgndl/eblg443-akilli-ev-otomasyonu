"""Facade tasarım kalıbı (SmartHomeFacade) birim ve entegrasyon testleri."""

from __future__ import annotations

import unittest

from smart_home.config import HomeSystemConfig
from smart_home.facade import SmartHomeFacade
from smart_home.security import SecurityMode


class TestFacade(unittest.TestCase):
    """SmartHomeFacade üst düzey arayüzü ve alt sistem koordinasyon testleri."""

    def setUp(self) -> None:
        HomeSystemConfig.reset_instance()
        self.facade = SmartHomeFacade(verbose_notifications=False)

    def tearDown(self) -> None:
        HomeSystemConfig.reset_instance()

    def test_initial_house_status_and_subsystem_listings(self) -> None:
        status = self.facade.get_house_status()
        self.assertIn("Akıllı Ev", status)
        self.assertIn("Philips Hue", status)
        self.assertIn("Xiaomi", status)
        self.assertIn("Arçelik IR-9000", status)

        self.assertEqual(self.facade.get_security_mode(), SecurityMode.DISARMED)
        self.assertEqual(self.facade.get_current_time(), "08:00")
        self.assertIn("Eve Geliş", self.facade.list_scenarios())
        self.assertIn("Gece Modu", self.facade.list_scenarios())
        self.assertEqual(len(self.facade.list_sensors()), 4)

    def test_power_summary_combines_composite_and_singleton_config(self) -> None:
        initial = self.facade.get_power_summary()
        self.assertEqual(initial["total_watt"], 9.15)
        self.assertFalse(initial["is_over_threshold"])

        self.facade.run_scenario("Eve Geliş")
        active = self.facade.get_power_summary()
        self.assertEqual(active["total_watt"], 266.35)
        self.assertTrue(active["is_over_threshold"])
        self.assertEqual(
            active["hourly_cost_tl"],
            self.facade.config.estimate_hourly_cost(266.35),
        )

    def test_house_and_room_light_controls_with_undo(self) -> None:
        self.facade.set_room_lights("Salon", turn_on=True)
        self.assertTrue(self.facade.is_device_on("Salon", "lamp"))
        self.assertFalse(self.facade.is_device_on("Giriş", "lamp"))

        self.facade.turn_off_house()
        self.assertFalse(self.facade.is_device_on("Salon", "lamp"))

        self.facade.undo_last_action()
        self.assertTrue(self.facade.is_device_on("Salon", "lamp"))

        self.facade.turn_on_house()
        self.assertTrue(self.facade.is_device_on("Yatak Odası", "lamp"))
        self.assertTrue(self.facade.is_device_on("Salon", "legacy_ac"))

    def test_room_temperature_controls_thermostat_and_legacy_ac(self) -> None:
        self.facade.set_room_temperature("Salon", 24.5)
        self.assertTrue(self.facade.is_device_on("Salon", "thermostat"))
        self.assertIn("24.5 °C", self.facade.get_device_status("Salon", "thermostat"))

        self.facade.set_room_temperature("Salon", 25.0, use_legacy_ac=True)
        self.assertTrue(self.facade.is_device_on("Salon", "legacy_ac"))
        self.assertIn("25.0 °C", self.facade.get_device_status("Salon", "legacy_ac"))

        self.facade.undo_last_action()
        self.assertFalse(self.facade.is_device_on("Salon", "legacy_ac"))

    def test_scenarios_and_reverse_undo_through_facade(self) -> None:
        self.facade.run_scenario("Eve Geliş")
        self.assertTrue(self.facade.is_device_on("Salon", "lamp"))
        self.assertTrue(self.facade.is_device_on("Giriş", "lamp"))
        self.assertTrue(self.facade.is_device_on("Salon", "legacy_ac"))
        self.assertEqual(len(self.facade.get_command_history()), 1)

        self.facade.undo_last_action()
        self.assertFalse(self.facade.is_device_on("Salon", "lamp"))
        self.assertFalse(self.facade.is_device_on("Giriş", "lamp"))
        self.assertFalse(self.facade.is_device_on("Salon", "legacy_ac"))
        self.assertEqual(self.facade.get_command_history(), [])

    def test_sensor_trigger_runs_observer_automation_and_notifications(self) -> None:
        self.facade.turn_off_device("Giriş", "lamp")
        self.assertFalse(self.facade.is_device_on("Giriş", "lamp"))

        event = self.facade.trigger_sensor("Giriş Hareket Sensörü", "Koridor hareketi")
        self.assertIsNotNone(event)
        self.assertTrue(self.facade.is_device_on("Giriş", "lamp"))
        self.assertGreaterEqual(len(self.facade.get_notifications()), 1)
        self.assertEqual(len(self.facade.get_automation_log()), 1)

    def test_security_mode_alarm_and_singleton_pin_via_facade(self) -> None:
        self.facade.config.set_default_pin("9876")
        self.facade.set_security_mode(SecurityMode.ARMED_HOME)
        self.assertEqual(self.facade.get_security_mode(), SecurityMode.ARMED_HOME)

        self.facade.trigger_sensor("Giriş Kapı Sensörü", "Kapı açıldı")
        self.assertEqual(self.facade.get_security_mode(), SecurityMode.ALARM)

        wrong_msg = self.facade.set_security_mode(SecurityMode.DISARMED, pin="1234")
        self.assertIn("Hatalı PIN", wrong_msg)
        self.assertEqual(self.facade.get_security_mode(), SecurityMode.ALARM)

        ok_msg = self.facade.set_security_mode(SecurityMode.DISARMED)
        self.assertIn("Devre Dışı", ok_msg)
        self.assertEqual(self.facade.get_security_mode(), SecurityMode.DISARMED)

    def test_advance_time_triggers_scheduled_gece_modu(self) -> None:
        self.facade.run_scenario("Eve Geliş")
        outputs = self.facade.advance_time("23:00")

        self.assertEqual(len(outputs), 1)
        self.assertEqual(self.facade.get_current_time(), "23:00")
        self.assertFalse(self.facade.is_device_on("Salon", "lamp"))
        self.assertFalse(self.facade.is_device_on("Salon", "legacy_ac"))
        self.assertEqual(self.facade.get_security_mode(), SecurityMode.ARMED_HOME)

    def test_invalid_room_device_or_sensor_raises_key_error(self) -> None:
        with self.assertRaises(KeyError):
            self.facade.set_room_lights("Mutfak", turn_on=True)
        with self.assertRaises(KeyError):
            self.facade.set_room_temperature("Giriş", 22.0, use_legacy_ac=True)
        with self.assertRaises(KeyError):
            self.facade.turn_on_device("Salon", "kamera")
        with self.assertRaises(KeyError):
            self.facade.trigger_sensor("Olmayan Sensör")

    def test_invalid_scenario_temperature_and_time_raise_errors(self) -> None:
        with self.assertRaises(KeyError):
            self.facade.run_scenario("Olmayan Senaryo")
        with self.assertRaises(ValueError):
            self.facade.set_room_temperature("Salon", 50.0)
        with self.assertRaises(ValueError):
            self.facade.advance_time("07:00")

    def test_custom_context_and_audit_log_access(self) -> None:
        self.facade.turn_on_device("Salon", "lamp")
        ctx = self.facade.get_context()
        reused = SmartHomeFacade(context=ctx)

        self.assertTrue(reused.is_device_on("Salon", "lamp"))
        logs = reused.get_audit_log()
        self.assertTrue(any("[Kontrol Paneli]" in entry for entry in logs))


if __name__ == "__main__":
    unittest.main()
