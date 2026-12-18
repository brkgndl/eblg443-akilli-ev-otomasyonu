"""Akilli Ev Otomasyon Sistemi konsol simulasyonu."""

import sys

from smart_home.adapters import LegacyACAdapter, LegacyAirConditioner
from smart_home.automation import AutomationEngine, AutomationRule
from smart_home.commands import (
    CategoryPowerCommand,
    CommandScheduler,
    ControlPanel,
    MacroCommand,
    SetSecurityModeCommand,
    SetTemperatureCommand,
    TurnOffCommand,
    TurnOnCommand,
)
from smart_home.components import DeviceCategory, Floor, House, Room
from smart_home.config import HomeSystemConfig
from smart_home.factories import PhilipsHueFactory, XiaomiFactory, build_standard_room
from smart_home.observer import EventType, NotificationService
from smart_home.security import SecurityMode, SecuritySystem


class SmartHomeContext:
    """Simulasyonda kullanilan ana sistem bilesenlerini bir arada tutar."""

    def __init__(
        self,
        house,
        floor1,
        floor2,
        salon,
        giris,
        yatak_odasi,
        rooms,
        devices,
        sensors,
        notifier,
        security,
        control_panel,
        scheduler,
        automation,
        config=None,
    ):
        self.house = house
        self.floor1 = floor1
        self.floor2 = floor2
        self.salon = salon
        self.giris = giris
        self.yatak_odasi = yatak_odasi
        self.rooms = rooms
        self.devices = devices
        self.sensors = sensors
        self.notifier = notifier
        self.security = security
        self.control_panel = control_panel
        self.scheduler = scheduler
        self.automation = automation
        self.config = config if config is not None else HomeSystemConfig.get_instance()


def create_demo_home(verbose_notifications=True):
    """Ornek evi, cihaz ailelerini, senaryolari ve kurallari olusturur."""
    hue_factory = PhilipsHueFactory("HUE-BRIDGE-01")
    xiaomi_factory = XiaomiFactory("MIHOME-HUB-01")

    house = House("Akilli Ev")
    floor1 = Floor("1. Kat")
    floor2 = Floor("2. Kat")

    salon = Room("Salon")
    giris = Room("Giris")
    yatak_odasi = Room("Yatak Odasi")

    # 1. Kat Philips Hue ekosistemi, 2. Kat Xiaomi ekosistemi ile kurulur.
    salon_devices = build_standard_room(salon, hue_factory, include_door_sensor=False)
    # Adapter: Ucuncu parti eski tip klima, SmartThermostat arayuzune uyarlanarak Salona eklenir.
    salon_ac = LegacyACAdapter("Salon Eski Tip Klima", "Salon", LegacyAirConditioner("Arçelik IR-9000"))
    salon.add(salon_ac)
    salon_devices["legacy_ac"] = salon_ac
    giris_devices = build_standard_room(giris, hue_factory, include_door_sensor=True)
    yatak_devices = build_standard_room(yatak_odasi, xiaomi_factory, include_door_sensor=False)

    floor1.add(salon)
    floor1.add(giris)
    floor2.add(yatak_odasi)
    house.add(floor1)
    house.add(floor2)

    config = HomeSystemConfig.get_instance()
    notifier = NotificationService(verbose=verbose_notifications)
    security = SecuritySystem(notifier=notifier)
    control_panel = ControlPanel()
    scheduler = CommandScheduler(control_panel, start_time="08:00")
    automation = AutomationEngine(control_panel)

    sensors = {
        "Salon Hareket Sensoru": salon_devices["motion_sensor"],
        "Giris Hareket Sensoru": giris_devices["motion_sensor"],
        "Giris Kapi Sensoru": giris_devices["door_sensor"],
        "Yatak Odasi Hareket Sensoru": yatak_devices["motion_sensor"],
    }

    for sensor in sensors.values():
        sensor.attach(notifier)
        sensor.attach(security)
        sensor.attach(automation)

    automation.add_rule(
        AutomationRule(
            name="Giris Otomatik Aydinlatma",
            event_type=EventType.MOTION_DETECTED,
            room_name="Giris",
            command=TurnOnCommand(giris_devices["lamp"]),
        )
    )

    eve_gelis = MacroCommand(
        "Eve Gelis",
        [
            SetSecurityModeCommand(security, SecurityMode.DISARMED),
            TurnOnCommand(giris_devices["lamp"]),
            TurnOnCommand(salon_devices["lamp"]),
            SetTemperatureCommand(salon_devices["thermostat"], 22.5),
            SetTemperatureCommand(salon_ac, 23.0),
        ],
    )

    gece_modu = MacroCommand(
        "Gece Modu",
        [
            CategoryPowerCommand(house, DeviceCategory.LAMP, turn_on=False),
            SetTemperatureCommand(salon_devices["thermostat"], 19.0),
            SetTemperatureCommand(giris_devices["thermostat"], 19.0),
            SetTemperatureCommand(yatak_devices["thermostat"], 19.0),
            TurnOffCommand(salon_ac),
            SetSecurityModeCommand(security, SecurityMode.ARMED_HOME),
        ],
    )

    control_panel.register_scenario("Eve Gelis", eve_gelis)
    control_panel.register_scenario("Gece Modu", gece_modu)
    scheduler.schedule("23:00", gece_modu)

    return SmartHomeContext(
        house=house,
        floor1=floor1,
        floor2=floor2,
        salon=salon,
        giris=giris,
        yatak_odasi=yatak_odasi,
        rooms={"Salon": salon, "Giris": giris, "Yatak Odasi": yatak_odasi},
        devices={"Salon": salon_devices, "Giris": giris_devices, "Yatak Odasi": yatak_devices},
        sensors=sensors,
        notifier=notifier,
        security=security,
        control_panel=control_panel,
        scheduler=scheduler,
        automation=automation,
        config=config,
    )


def run_demo(ctx=None):
    """Tasarim kaliplarini adim adim gosteren demo akisi."""
    if ctx is None:
        ctx = create_demo_home(verbose_notifications=True)

    print("\n=== 1. ABSTRACT FACTORY & COMPOSITE: EV HIYERARSISI ===")
    print(ctx.house.get_status())
    print(f"Guvenlik Modu: {ctx.security.get_mode().value} | Saat: {ctx.scheduler.get_current_time()}")

    print("\n=== 2. COMMAND & ADAPTER: 'Eve Gelis' SENARYOSU VE UNDO ===")
    print(ctx.control_panel.run_scenario("Eve Gelis"))
    total_watt = ctx.house.get_power_consumption()
    print(
        f"Senaryo sonrasi ev toplam gucu: {total_watt:.2f} W "
        f"(Tahmini saatlik maliyet: {ctx.config.estimate_hourly_cost(total_watt):.2f} TL)"
    )
    if ctx.config.is_power_over_threshold(total_watt):
        print(
            f"[GUC UYARISI] Anlik tuketim ({total_watt:.2f} W), "
            f"tanimli esigi ({ctx.config.max_power_warning_watt:.2f} W) asti!"
        )
    print(ctx.devices["Salon"]["legacy_ac"].get_status())
    print(ctx.control_panel.run_command(CategoryPowerCommand(ctx.salon, DeviceCategory.LAMP, False)))
    print(f"Salon lambasi acik mi? {ctx.devices['Salon']['lamp'].is_on()}")
    print(ctx.control_panel.undo_last())
    print(f"Undo sonrasi salon lambasi acik mi? {ctx.devices['Salon']['lamp'].is_on()}")

    print("\n=== 3. OBSERVER & OTOMASYON: GIRIS HAREKET SENSORU ===")
    giris_lambasi = ctx.devices["Giris"]["lamp"]
    ctx.control_panel.run_command(TurnOffCommand(giris_lambasi))
    ctx.sensors["Giris Hareket Sensoru"].trigger("Koridorda hareket")
    print(f"Tetikleme sonrasi Giris lambasi: {'ACIK' if giris_lambasi.is_on() else 'KAPALI'}")

    print("\n=== 4. STATE: GUVENLIK MODLARI VE SENSOR TEPKILERI ===")
    print(ctx.control_panel.run_command(SetSecurityModeCommand(ctx.security, SecurityMode.ARMED_HOME)))
    ctx.sensors["Salon Hareket Sensoru"].trigger("Oturma alaninda hareket")
    print(f"Evde modunda hareket sonrasi durum: {ctx.security.get_mode().value}")
    ctx.sensors["Giris Kapi Sensoru"].trigger("On kapi acildi")
    print(f"Evde modunda kapi sonrasi durum: {ctx.security.get_mode().value}")
    print(ctx.security.arm_away())
    print(ctx.security.disarm("0000"))
    print(ctx.security.disarm(ctx.config.default_pin))

    print("\n=== 5. ZAMANLAYICI: SAAT 23:00'A ILERLETILIYOR ===")
    for line in ctx.scheduler.advance_to("23:00"):
        print(line)

    print("\n=== 6. SINGLETON: MERKEZI YAPILANDIRMA VE DENETIM GUNLUGU ===")
    audit_entries = ctx.config.get_audit_log()
    print(
        f"kWh Birim Fiyati: {ctx.config.kwh_unit_price:.2f} TL | "
        f"Guc Uyari Esigi: {ctx.config.max_power_warning_watt:.2f} W | "
        f"Toplam Denetim Kaydi: {len(audit_entries)}"
    )
    for entry in audit_entries[-5:]:
        print(f"  {entry}")

    print("\n=== SON DURUM OZETI ===")
    print(ctx.house.get_status())
    print(f"Guvenlik Modu: {ctx.security.get_mode().value} | Saat: {ctx.scheduler.get_current_time()}")


def run_interactive_menu():
    ctx = create_demo_home(verbose_notifications=True)
    print(f"Akilli Ev Otomasyon Sistemi Konsol Simulasyonu (Varsayilan PIN: {ctx.config.default_pin})")

    while True:
        print(
            f"\n[Saat: {ctx.scheduler.get_current_time()} | "
            f"Guvenlik: {ctx.security.get_mode().value} | "
            f"Toplam Guc: {ctx.house.get_power_consumption():.2f} W]"
        )
        print("1. Ev durumunu ve guc tuketimini goster")
        print("2. Alan/cihaz kontrol et")
        print("3. Hazir senaryo calistir (Eve Gelis / Gece Modu)")
        print("4. Son komutu geri al (Undo)")
        print("5. Sensor tetikle (Hareket / Kapi)")
        print("6. Guvenlik modunu degistir")
        print("7. Simulasyon saatini ileri al (Zamanlayici)")
        print("8. Otomatik demoyu calistir")
        print("0. Cikis")

        secim = input("Seciminiz: ").strip()
        if secim == "1":
            print("\n" + ctx.house.get_status())
        elif secim == "2":
            print("1) Tum evi kapat  2) Salon lambalarini kapat  3) Salon lambalarini ac  4) Salon sicakligi")
            alt = input("Islem: ").strip()
            if alt == "1":
                print(ctx.control_panel.run_command(TurnOffCommand(ctx.house)))
            elif alt == "2":
                print(ctx.control_panel.run_command(CategoryPowerCommand(ctx.salon, DeviceCategory.LAMP, False)))
            elif alt == "3":
                print(ctx.control_panel.run_command(CategoryPowerCommand(ctx.salon, DeviceCategory.LAMP, True)))
            elif alt == "4":
                try:
                    derece = float(input("Salon hedef sicakligi (C): ").strip())
                    print(ctx.control_panel.run_command(SetTemperatureCommand(ctx.devices["Salon"]["thermostat"], derece)))
                except ValueError as err:
                    print(f"Hata: {err}")
        elif secim == "3":
            print("1) Eve Gelis  2) Gece Modu")
            s = input("Senaryo: ").strip()
            if s == "1":
                print(ctx.control_panel.run_scenario("Eve Gelis"))
            elif s == "2":
                print(ctx.control_panel.run_scenario("Gece Modu"))
        elif secim == "4":
            print(ctx.control_panel.undo_last())
        elif secim == "5":
            sensor_list = list(ctx.sensors.keys())
            for i, ad in enumerate(sensor_list, start=1):
                print(f"{i}) {ad}")
            no = input("Sensor no: ").strip()
            if no.isdigit() and 1 <= int(no) <= len(sensor_list):
                secilen = ctx.sensors[sensor_list[int(no) - 1]]
                if secilen.trigger("Kullanici tetiklemesi") is None:
                    print(f"{secilen.name} kapali oldugu icin olay uretmedi.")
        elif secim == "6":
            print("1) Devre Disi  2) Evde  3) Disarida")
            m = input("Hedef mod: ").strip()
            if m == "1":
                pin = input("PIN: ").strip()
                print(ctx.control_panel.run_command(SetSecurityModeCommand(ctx.security, SecurityMode.DISARMED, pin)))
            elif m == "2":
                print(ctx.control_panel.run_command(SetSecurityModeCommand(ctx.security, SecurityMode.ARMED_HOME)))
            elif m == "3":
                print(ctx.control_panel.run_command(SetSecurityModeCommand(ctx.security, SecurityMode.ARMED_AWAY)))
        elif secim == "7":
            saat = input("Hedef saat (SS:DD, ornek 23:00): ").strip()
            try:
                sonuclar = ctx.scheduler.advance_to(saat)
                print(f"Yeni saat: {ctx.scheduler.get_current_time()}")
                for satir in sonuclar:
                    print(satir)
            except ValueError as err:
                print(f"Hata: {err}")
        elif secim == "8":
            run_demo(create_demo_home(verbose_notifications=True))
        elif secim == "0":
            print("Simulasyon sonlandirildi.")
            break
        else:
            print("Gecersiz secim.")


def main():
    if "--demo" in sys.argv:
        run_demo()
    else:
        run_interactive_menu()


if __name__ == "__main__":
    main()
