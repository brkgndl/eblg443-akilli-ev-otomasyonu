"""State kalibi birim testleri."""

import unittest

from smart_home.observer import EventType, NotificationService, SensorEvent
from smart_home.security import SecurityMode, SecurityState, SecuritySystem


def _make_event(event_type, room_name="Giris"):
    return SensorEvent(
        sensor_name="Test Sensoru",
        room_name=room_name,
        event_type=event_type,
        brand="Philips Hue",
        timestamp="12:00:00",
    )


class TestState(unittest.TestCase):
    """Guvenlik sistemi modlari ve durum gecis kurallari testleri."""

    def setUp(self):
        self.notifier = NotificationService(verbose=False)
        self.security = SecuritySystem(pin="1234", notifier=self.notifier)

    def test_abstract_state_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            SecurityState()

    def test_initial_mode_and_basic_transitions(self):
        self.assertEqual(self.security.get_mode(), SecurityMode.DISARMED)

        # Devre disiyken sensor olaylari alarm uretmemeli.
        self.security.update(_make_event(EventType.DOOR_OPENED))
        self.assertEqual(self.security.get_mode(), SecurityMode.DISARMED)

        self.security.arm_home()
        self.assertEqual(self.security.get_mode(), SecurityMode.ARMED_HOME)

        self.security.arm_away()
        self.assertEqual(self.security.get_mode(), SecurityMode.ARMED_AWAY)

        self.security.disarm("1234")
        self.assertEqual(self.security.get_mode(), SecurityMode.DISARMED)

    def test_armed_home_ignores_motion_but_triggers_alarm_on_door(self):
        self.security.arm_home()

        self.security.update(_make_event(EventType.MOTION_DETECTED, "Salon"))
        self.assertEqual(self.security.get_mode(), SecurityMode.ARMED_HOME)

        self.security.update(_make_event(EventType.DOOR_OPENED, "Giris"))
        self.assertEqual(self.security.get_mode(), SecurityMode.ALARM)

    def test_armed_away_triggers_alarm_on_motion_and_door(self):
        self.security.arm_away()
        self.security.update(_make_event(EventType.MOTION_DETECTED, "Salon"))
        self.assertEqual(self.security.get_mode(), SecurityMode.ALARM)

        self.security.disarm("1234")
        self.security.arm_away()
        self.security.update(_make_event(EventType.DOOR_OPENED, "Giris"))
        self.assertEqual(self.security.get_mode(), SecurityMode.ALARM)

    def test_alarm_state_blocks_mode_changes_until_valid_pin(self):
        self.security.arm_home()
        self.security.update(_make_event(EventType.DOOR_OPENED, "Giris"))
        self.assertEqual(self.security.get_mode(), SecurityMode.ALARM)

        # Alarmdayken mod degisimi ve yanlis PIN reddedilmeli.
        msg_home = self.security.arm_home()
        msg_away = self.security.arm_away()
        msg_wrong = self.security.disarm("9999")
        self.assertIn("Alarm aktifken", msg_home)
        self.assertIn("Alarm aktifken", msg_away)
        self.assertIn("Hatali PIN", msg_wrong)
        self.assertEqual(self.security.get_mode(), SecurityMode.ALARM)

        # Gecerli PIN ile sistem devre disi kalmali.
        msg_ok = self.security.disarm("1234")
        self.assertIn("Devre Disi", msg_ok)
        self.assertEqual(self.security.get_mode(), SecurityMode.DISARMED)

    def test_wrong_pin_does_not_disarm_armed_modes(self):
        self.security.arm_home()
        self.security.disarm("0000")
        self.assertEqual(self.security.get_mode(), SecurityMode.ARMED_HOME)

        self.security.arm_away()
        self.security.disarm("0000")
        self.assertEqual(self.security.get_mode(), SecurityMode.ARMED_AWAY)


if __name__ == "__main__":
    unittest.main()
