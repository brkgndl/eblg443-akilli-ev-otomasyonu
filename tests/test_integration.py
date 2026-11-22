"""Bes tasarim kalibinin birlikte calismasini dogrulayan entegrasyon testi."""

import unittest

from main import create_demo_home
from smart_home.commands import CategoryPowerCommand, SetSecurityModeCommand, TurnOffCommand
from smart_home.components import DeviceCategory
from smart_home.security import SecurityMode


class TestSmartHomeIntegration(unittest.TestCase):
    """Sistem genelinde uctan uca senaryo testleri."""

    def test_end_to_end_demo_flow_with_all_five_patterns(self):
        ctx = create_demo_home(verbose_notifications=False)

        # 1. Abstract Factory ve Composite yapisi dogrulanir.
        self.assertEqual(ctx.devices["Salon"]["lamp"].brand, "Philips Hue")
        self.assertEqual(ctx.devices["Yatak Odasi"]["lamp"].brand, "Xiaomi")
        self.assertGreater(ctx.house.get_power_consumption(), 0.0)

        # 2. Eve Gelis makro komutu ve kategori komutu + Undo.
        ctx.control_panel.run_scenario("Eve Gelis")
        self.assertTrue(ctx.devices["Salon"]["lamp"].is_on())
        self.assertTrue(ctx.devices["Giris"]["lamp"].is_on())
        self.assertEqual(ctx.devices["Salon"]["thermostat"].get_temperature(), 22.5)

        ctx.control_panel.run_command(
            CategoryPowerCommand(ctx.salon, DeviceCategory.LAMP, turn_on=False)
        )
        self.assertFalse(ctx.devices["Salon"]["lamp"].is_on())
        self.assertTrue(ctx.devices["Salon"]["thermostat"].is_on())

        ctx.control_panel.undo_last()
        self.assertTrue(ctx.devices["Salon"]["lamp"].is_on())

        # 3. Observer + AutomationEngine: Giris hareketi giris lambasini acar.
        ctx.control_panel.run_command(TurnOffCommand(ctx.devices["Giris"]["lamp"]))
        self.assertFalse(ctx.devices["Giris"]["lamp"].is_on())
        ctx.sensors["Giris Hareket Sensoru"].trigger("Koridorda hareket")
        self.assertTrue(ctx.devices["Giris"]["lamp"].is_on())

        # 4. State: Evde modunda hareket guvenli, kapi acilmasi alarm verir.
        ctx.control_panel.run_command(
            SetSecurityModeCommand(ctx.security, SecurityMode.ARMED_HOME)
        )
        ctx.sensors["Salon Hareket Sensoru"].trigger()
        self.assertEqual(ctx.security.get_mode(), SecurityMode.ARMED_HOME)

        ctx.sensors["Giris Kapi Sensoru"].trigger()
        self.assertEqual(ctx.security.get_mode(), SecurityMode.ALARM)

        ctx.security.disarm("0000")
        self.assertEqual(ctx.security.get_mode(), SecurityMode.ALARM)
        ctx.security.disarm("1234")
        self.assertEqual(ctx.security.get_mode(), SecurityMode.DISARMED)

        # 5. Zamanlayici: 23:00'da Gece Modu devreye girer.
        outputs = ctx.scheduler.advance_to("23:00")
        self.assertEqual(len(outputs), 1)
        self.assertFalse(ctx.devices["Salon"]["lamp"].is_on())
        self.assertFalse(ctx.devices["Giris"]["lamp"].is_on())
        self.assertFalse(ctx.devices["Yatak Odasi"]["lamp"].is_on())
        self.assertEqual(ctx.devices["Yatak Odasi"]["thermostat"].get_temperature(), 19.0)
        self.assertEqual(ctx.security.get_mode(), SecurityMode.ARMED_HOME)


if __name__ == "__main__":
    unittest.main()
