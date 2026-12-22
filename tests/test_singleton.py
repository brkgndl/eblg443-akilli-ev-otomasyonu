"""Singleton tasarım kalıbı (HomeSystemConfig) birim ve entegrasyon testleri."""

from __future__ import annotations

import threading
import unittest

from smart_home.automation import AutomationEngine, AutomationRule
from smart_home.commands import ControlPanel, SetSecurityModeCommand, TurnOnCommand
from smart_home.config import HomeSystemConfig
from smart_home.factories import PhilipsHueFactory
from smart_home.observer import EventType
from smart_home.security import SecurityMode, SecuritySystem


class TestSingleton(unittest.TestCase):
    """HomeSystemConfig tekil örneği, iş parçacığı güvenliği ve modül entegrasyonu testleri."""

    def setUp(self) -> None:
        HomeSystemConfig.reset_instance()

    def tearDown(self) -> None:
        HomeSystemConfig.reset_instance()

    def test_get_instance_and_constructor_return_same_object(self) -> None:
        config_a = HomeSystemConfig.get_instance()
        config_b = HomeSystemConfig()
        config_c = HomeSystemConfig.get_instance()

        self.assertIs(config_a, config_b)
        self.assertIs(config_b, config_c)
        self.assertEqual(id(config_a), id(config_b))

    def test_thread_safety_under_concurrent_access(self) -> None:
        collected_ids: list[int] = []
        id_lock = threading.Lock()
        barrier = threading.Barrier(12)

        def worker(use_get_instance: bool) -> None:
            barrier.wait()
            instance = HomeSystemConfig.get_instance() if use_get_instance else HomeSystemConfig()
            with id_lock:
                collected_ids.append(id(instance))

        threads = [
            threading.Thread(target=worker, args=(idx % 2 == 0,))
            for idx in range(12)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(len(collected_ids), 12)
        self.assertEqual(len(set(collected_ids)), 1)

    def test_shared_configuration_updates_and_validation(self) -> None:
        ref1 = HomeSystemConfig.get_instance()
        ref2 = HomeSystemConfig()

        ref1.set_default_pin("5678")
        ref1.set_kwh_unit_price(3.25)
        ref1.set_max_power_warning_watt(350.0)

        self.assertEqual(ref2.default_pin, "5678")
        self.assertEqual(ref2.kwh_unit_price, 3.25)
        self.assertEqual(ref2.max_power_warning_watt, 350.0)

        # İkinci kurucu çağrısı mevcut ayarları sıfırlamamalıdır.
        ref3 = HomeSystemConfig()
        self.assertEqual(ref3.default_pin, "5678")
        self.assertEqual(ref3.kwh_unit_price, 3.25)

        with self.assertRaises(ValueError):
            ref1.set_default_pin("12")
        with self.assertRaises(ValueError):
            ref1.set_kwh_unit_price(0.0)
        with self.assertRaises(ValueError):
            ref1.set_max_power_warning_watt(-50.0)

    def test_power_threshold_and_hourly_cost_calculations(self) -> None:
        config = HomeSystemConfig.get_instance()
        config.set_kwh_unit_price(2.50)
        config.set_max_power_warning_watt(150.0)

        self.assertFalse(config.is_power_over_threshold(150.0))
        self.assertTrue(config.is_power_over_threshold(150.1))
        self.assertEqual(config.estimate_hourly_cost(1000.0), 2.5)
        self.assertEqual(config.estimate_hourly_cost(200.0), 0.5)

        with self.assertRaises(ValueError):
            config.estimate_hourly_cost(-10.0)

    def test_audit_log_copy_and_clear(self) -> None:
        config = HomeSystemConfig.get_instance()
        entry = config.log_event("Test", "Merkezi kayıt testi")

        logs = config.get_audit_log()
        self.assertEqual(logs, [entry])
        self.assertIn("[Test]", entry)

        # Dönen listenin dışarıdan değiştirilmesi iç listeyi bozmamalıdır.
        logs.append("Sahte kayıt")
        self.assertEqual(len(config.get_audit_log()), 1)

        config.clear_audit_log()
        self.assertEqual(config.get_audit_log(), [])

    def test_security_system_uses_singleton_pin_and_audit_log(self) -> None:
        config = HomeSystemConfig.get_instance()
        security = SecuritySystem()
        config.set_default_pin("9876")

        security.arm_home()
        security.disarm("1234")
        self.assertEqual(security.get_mode(), SecurityMode.ARMED_HOME)

        security.disarm("9876")
        self.assertEqual(security.get_mode(), SecurityMode.DISARMED)

        logs = config.get_audit_log()
        self.assertTrue(any("[Güvenlik]" in line and "Evde" in line for line in logs))
        self.assertTrue(any("[Güvenlik]" in line and "Devre Dışı" in line for line in logs))

    def test_control_panel_and_automation_share_singleton_audit_log(self) -> None:
        config = HomeSystemConfig.get_instance()
        panel = ControlPanel()
        engine = AutomationEngine(panel)

        factory = PhilipsHueFactory()
        lamp = factory.create_lamp("Giriş Lambası", "Giriş")
        motion = factory.create_motion_sensor("Giriş Hareket", "Giriş")
        motion.attach(engine)

        engine.add_rule(
            AutomationRule(
                name="Giriş Otomatik Işık",
                event_type=EventType.MOTION_DETECTED,
                room_name="Giriş",
                command=TurnOnCommand(lamp),
            )
        )

        motion.trigger("Hareket algılandı")
        panel.undo_last()

        logs = config.get_audit_log()
        self.assertTrue(any("[Otomasyon]" in line for line in logs))
        self.assertTrue(any("[Kontrol Paneli]" in line and "Çalıştırıldı" in line for line in logs))
        self.assertTrue(any("[Kontrol Paneli]" in line and "Geri alındı" in line for line in logs))

    def test_reset_instance_creates_fresh_singleton(self) -> None:
        first = HomeSystemConfig.get_instance()
        first.set_default_pin("4321")
        first.log_event("Test", "Eski kayıt")

        HomeSystemConfig.reset_instance()
        second = HomeSystemConfig.get_instance()

        self.assertIsNot(first, second)
        self.assertEqual(second.default_pin, "1234")
        self.assertEqual(second.get_audit_log(), [])

    def test_security_command_undo_uses_updated_singleton_pin(self) -> None:
        config = HomeSystemConfig.get_instance()
        config.set_default_pin("9876")

        security = SecuritySystem()
        panel = ControlPanel()
        panel.run_command(SetSecurityModeCommand(security, SecurityMode.ARMED_HOME))
        self.assertEqual(security.get_mode(), SecurityMode.ARMED_HOME)

        panel.undo_last()
        self.assertEqual(security.get_mode(), SecurityMode.DISARMED)

    def test_concurrent_audit_logging_and_invalid_values(self) -> None:
        config = HomeSystemConfig.get_instance()
        barrier = threading.Barrier(10)

        def writer(worker_id: int) -> None:
            barrier.wait()
            for step in range(5):
                config.log_event(f"Kaynak-{worker_id}", f"Olay {step}")

        threads = [threading.Thread(target=writer, args=(idx,)) for idx in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(len(config.get_audit_log()), 50)
        with self.assertRaises(ValueError):
            config.set_kwh_unit_price(float("nan"))
        with self.assertRaises(ValueError):
            config.set_kwh_unit_price(0.00001)
        with self.assertRaises(ValueError):
            config.set_max_power_warning_watt(float("inf"))
        with self.assertRaises(ValueError):
            config.set_max_power_warning_watt(True)
        with self.assertRaises(ValueError):
            config.is_power_over_threshold(-1.0)


if __name__ == "__main__":
    unittest.main()
