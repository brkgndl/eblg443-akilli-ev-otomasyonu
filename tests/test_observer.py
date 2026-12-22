"""Observer kalıbı ve otomasyon motoru testleri."""

from __future__ import annotations

import unittest

from smart_home.automation import AutomationEngine, AutomationRule
from smart_home.commands import ControlPanel, TurnOnCommand
from smart_home.components import Room
from smart_home.config import HomeSystemConfig
from smart_home.factories import PhilipsHueFactory, XiaomiFactory, build_standard_room
from smart_home.observer import EventType, NotificationService, SensorEvent, SensorObserver
from smart_home.security import SecurityMode, SecuritySystem


class _CountingObserver(SensorObserver):
    """Kaç olay aldığını sayan basit test gözlemcisi."""

    def __init__(self) -> None:
        self.events: list[SensorEvent] = []

    def update(self, event: SensorEvent) -> None:
        self.events.append(event)


class TestObserver(unittest.TestCase):
    """Subject, Observer, NotificationService ve AutomationEngine testleri."""

    def setUp(self) -> None:
        HomeSystemConfig.reset_instance()
        self.salon = Room("Salon")
        self.giris = Room("Giriş")
        self.salon_devs = build_standard_room(self.salon, PhilipsHueFactory())
        self.giris_devs = build_standard_room(self.giris, XiaomiFactory(), include_door_sensor=True)

        self.motion_sensor = self.salon_devs["motion_sensor"]
        self.giris_motion = self.giris_devs["motion_sensor"]
        self.giris_lamp = self.giris_devs["lamp"]

    def tearDown(self) -> None:
        HomeSystemConfig.reset_instance()

    def test_attach_notify_and_detach(self) -> None:
        counter = _CountingObserver()
        self.motion_sensor.attach(counter)
        # Aynı gözlemci iki kez eklenmemelidir.
        self.motion_sensor.attach(counter)

        event = self.motion_sensor.trigger("Test hareketi")
        self.assertIsNotNone(event)
        self.assertEqual(len(counter.events), 1)
        self.assertEqual(counter.events[0].room_name, "Salon")
        self.assertEqual(counter.events[0].event_type, EventType.MOTION_DETECTED)

        self.motion_sensor.detach(counter)
        self.motion_sensor.trigger("İkinci hareket")
        self.assertEqual(len(counter.events), 1)

    def test_disabled_sensor_does_not_notify(self) -> None:
        notifier = NotificationService(verbose=False)
        self.motion_sensor.attach(notifier)
        self.motion_sensor.turn_off()

        result = self.motion_sensor.trigger("Kapalıyken hareket")
        self.assertIsNone(result)
        self.assertEqual(notifier.get_messages(), [])

    def test_notification_service_and_security_observer(self) -> None:
        notifier = NotificationService(verbose=False)
        security = SecuritySystem(pin="1234", notifier=notifier)
        security.arm_away()

        door_sensor = self.giris_devs["door_sensor"]
        door_sensor.attach(notifier)
        door_sensor.attach(security)

        door_sensor.trigger("Kapı zorlandı")
        self.assertEqual(security.get_mode(), SecurityMode.ALARM)
        # Hem sensör bildirimi hem güvenlik uyarısı kaydedilmelidir.
        self.assertEqual(len(notifier.get_messages()), 2)

        notifier.clear()
        self.assertEqual(notifier.get_messages(), [])

    def test_automation_engine_matches_room_and_event(self) -> None:
        panel = ControlPanel()
        engine = AutomationEngine(panel)
        engine.add_rule(
            AutomationRule(
                name="Giriş Hareket Aydınlatma",
                event_type=EventType.MOTION_DETECTED,
                room_name="Giriş",
                command=TurnOnCommand(self.giris_lamp),
            )
        )

        self.motion_sensor.attach(engine)
        self.giris_motion.attach(engine)

        # Salon hareketi Giriş kuralını tetiklememelidir.
        self.motion_sensor.trigger()
        self.assertFalse(self.giris_lamp.is_on())
        self.assertEqual(len(engine.execution_log), 0)

        # Giriş hareketi kuralı tetiklemelidir.
        self.giris_motion.trigger()
        self.assertTrue(self.giris_lamp.is_on())
        self.assertEqual(len(engine.execution_log), 1)

        engine.remove_rule("Giriş Hareket Aydınlatma")
        self.assertEqual(engine.get_rules(), [])


if __name__ == "__main__":
    unittest.main()
