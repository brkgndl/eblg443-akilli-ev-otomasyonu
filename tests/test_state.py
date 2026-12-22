"""State kalıbı birim testleri."""

from __future__ import annotations

import unittest

from smart_home.config import HomeSystemConfig
from smart_home.observer import EventType, NotificationService, SensorEvent
from smart_home.security import SecurityMode, SecurityState, SecuritySystem


def _make_event(event_type: EventType, room_name: str = "Giriş") -> SensorEvent:
    return SensorEvent(
        sensor_name="Test Sensörü",
        room_name=room_name,
        event_type=event_type,
        brand="Philips Hue",
        timestamp="12:00:00",
    )


class TestState(unittest.TestCase):
    """Güvenlik sistemi modları ve durum geçiş kuralları testleri."""

    def setUp(self) -> None:
        HomeSystemConfig.reset_instance()
        self.notifier = NotificationService(verbose=False)
        self.security = SecuritySystem(pin="1234", notifier=self.notifier)

    def tearDown(self) -> None:
        HomeSystemConfig.reset_instance()

    def test_abstract_state_cannot_be_instantiated(self) -> None:
        with self.assertRaises(TypeError):
            SecurityState()  # type: ignore[abstract]

    def test_initial_mode_and_basic_transitions(self) -> None:
        self.assertEqual(self.security.get_mode(), SecurityMode.DISARMED)

        # Devre dışıyken sensör olayları alarm üretmemelidir.
        self.security.update(_make_event(EventType.DOOR_OPENED))
        self.assertEqual(self.security.get_mode(), SecurityMode.DISARMED)

        self.security.arm_home()
        self.assertEqual(self.security.get_mode(), SecurityMode.ARMED_HOME)

        self.security.arm_away()
        self.assertEqual(self.security.get_mode(), SecurityMode.ARMED_AWAY)

        self.security.disarm("1234")
        self.assertEqual(self.security.get_mode(), SecurityMode.DISARMED)

    def test_armed_home_ignores_motion_but_triggers_alarm_on_door(self) -> None:
        self.security.arm_home()

        self.security.update(_make_event(EventType.MOTION_DETECTED, "Salon"))
        self.assertEqual(self.security.get_mode(), SecurityMode.ARMED_HOME)

        self.security.update(_make_event(EventType.DOOR_OPENED, "Giriş"))
        self.assertEqual(self.security.get_mode(), SecurityMode.ALARM)

    def test_armed_away_triggers_alarm_on_motion_and_door(self) -> None:
        self.security.arm_away()
        self.security.update(_make_event(EventType.MOTION_DETECTED, "Salon"))
        self.assertEqual(self.security.get_mode(), SecurityMode.ALARM)

        self.security.disarm("1234")
        self.security.arm_away()
        self.security.update(_make_event(EventType.DOOR_OPENED, "Giriş"))
        self.assertEqual(self.security.get_mode(), SecurityMode.ALARM)

    def test_alarm_state_blocks_mode_changes_until_valid_pin(self) -> None:
        self.security.arm_home()
        self.security.update(_make_event(EventType.DOOR_OPENED, "Giriş"))
        self.assertEqual(self.security.get_mode(), SecurityMode.ALARM)

        # Alarmdayken mod değişimi ve yanlış PIN reddedilmelidir.
        msg_home = self.security.arm_home()
        msg_away = self.security.arm_away()
        msg_wrong = self.security.disarm("9999")
        self.assertIn("Alarm aktifken", msg_home)
        self.assertIn("Alarm aktifken", msg_away)
        self.assertIn("Hatalı PIN", msg_wrong)
        self.assertEqual(self.security.get_mode(), SecurityMode.ALARM)

        # Geçerli PIN ile sistem devre dışı kalmalıdır.
        msg_ok = self.security.disarm("1234")
        self.assertIn("Devre Dışı", msg_ok)
        self.assertEqual(self.security.get_mode(), SecurityMode.DISARMED)

    def test_wrong_pin_does_not_disarm_armed_modes(self) -> None:
        self.security.arm_home()
        self.security.disarm("0000")
        self.assertEqual(self.security.get_mode(), SecurityMode.ARMED_HOME)

        self.security.arm_away()
        self.security.disarm("0000")
        self.assertEqual(self.security.get_mode(), SecurityMode.ARMED_AWAY)


if __name__ == "__main__":
    unittest.main()
