"""Observer kalibi ve otomasyon motoru testleri."""

import unittest

from smart_home.automation import AutomationEngine, AutomationRule
from smart_home.commands import ControlPanel, TurnOnCommand
from smart_home.components import Room
from smart_home.factories import PhilipsHueFactory, XiaomiFactory, build_standard_room
from smart_home.observer import EventType, NotificationService, SensorObserver
from smart_home.security import SecurityMode, SecuritySystem


class _CountingObserver(SensorObserver):
    """Kac olay aldigini sayan basit test gozlemcisi."""

    def __init__(self):
        self.events = []

    def update(self, event):
        self.events.append(event)


class TestObserver(unittest.TestCase):
    """Subject, Observer, NotificationService ve AutomationEngine testleri."""

    def setUp(self):
        self.salon = Room("Salon")
        self.giris = Room("Giris")
        self.salon_devs = build_standard_room(self.salon, PhilipsHueFactory())
        self.giris_devs = build_standard_room(self.giris, XiaomiFactory(), include_door_sensor=True)

        self.motion_sensor = self.salon_devs["motion_sensor"]
        self.giris_motion = self.giris_devs["motion_sensor"]
        self.giris_lamp = self.giris_devs["lamp"]

    def test_attach_notify_and_detach(self):
        counter = _CountingObserver()
        self.motion_sensor.attach(counter)
        # Ayni gozlemci iki kez eklenmemeli.
        self.motion_sensor.attach(counter)

        event = self.motion_sensor.trigger("Test hareketi")
        self.assertIsNotNone(event)
        self.assertEqual(len(counter.events), 1)
        self.assertEqual(counter.events[0].room_name, "Salon")
        self.assertEqual(counter.events[0].event_type, EventType.MOTION_DETECTED)

        self.motion_sensor.detach(counter)
        self.motion_sensor.trigger("Ikinci hareket")
        self.assertEqual(len(counter.events), 1)

    def test_disabled_sensor_does_not_notify(self):
        notifier = NotificationService(verbose=False)
        self.motion_sensor.attach(notifier)
        self.motion_sensor.turn_off()

        result = self.motion_sensor.trigger("Kapaliyken hareket")
        self.assertIsNone(result)
        self.assertEqual(notifier.get_messages(), [])

    def test_notification_service_and_security_observer(self):
        notifier = NotificationService(verbose=False)
        security = SecuritySystem(pin="1234", notifier=notifier)
        security.arm_away()

        door_sensor = self.giris_devs["door_sensor"]
        door_sensor.attach(notifier)
        door_sensor.attach(security)

        door_sensor.trigger("Kapi zorlandi")
        self.assertEqual(security.get_mode(), SecurityMode.ALARM)
        # Hem sensor bildirimi hem guvenlik uyarisi kaydedilmeli.
        self.assertEqual(len(notifier.get_messages()), 2)

        notifier.clear()
        self.assertEqual(notifier.get_messages(), [])

    def test_automation_engine_matches_room_and_event(self):
        panel = ControlPanel()
        engine = AutomationEngine(panel)
        engine.add_rule(
            AutomationRule(
                name="Giris Hareket Aydinlatma",
                event_type=EventType.MOTION_DETECTED,
                room_name="Giris",
                command=TurnOnCommand(self.giris_lamp),
            )
        )

        self.motion_sensor.attach(engine)
        self.giris_motion.attach(engine)

        # Salon hareketi Giris kuralini tetiklememeli.
        self.motion_sensor.trigger()
        self.assertFalse(self.giris_lamp.is_on())
        self.assertEqual(len(engine.execution_log), 0)

        # Giris hareketi kurali tetiklemeli.
        self.giris_motion.trigger()
        self.assertTrue(self.giris_lamp.is_on())
        self.assertEqual(len(engine.execution_log), 1)

        engine.remove_rule("Giris Hareket Aydinlatma")
        self.assertEqual(engine.get_rules(), [])


if __name__ == "__main__":
    unittest.main()
