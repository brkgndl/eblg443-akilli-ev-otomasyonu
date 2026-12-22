"""Akıllı Ev Otomasyon Sistemi konsol simülasyonu."""

from __future__ import annotations

import sys
from typing import Any

from smart_home.adapters import LegacyACAdapter, LegacyAirConditioner
from smart_home.automation import AutomationEngine, AutomationRule
from smart_home.base_devices import SmartSensor
from smart_home.commands import (
    CategoryPowerCommand,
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
from smart_home.scheduler import CommandScheduler
from smart_home.security import SecurityMode, SecuritySystem


class SmartHomeContext:
    """Simülasyonda kullanılan ana sistem bileşenlerini bir arada tutar."""

    def __init__(
        self,
        house: House,
        floor1: Floor,
        floor2: Floor,
        salon: Room,
        giris: Room,
        yatak_odasi: Room,
        rooms: dict[str, Room],
        devices: dict[str, dict[str, Any]],
        sensors: dict[str, SmartSensor],
        notifier: NotificationService,
        security: SecuritySystem,
        control_panel: ControlPanel,
        scheduler: CommandScheduler,
        automation: AutomationEngine,
        config: HomeSystemConfig | None = None,
    ) -> None:
        self.house: House = house
        self.floor1: Floor = floor1
        self.floor2: Floor = floor2
        self.salon: Room = salon
        self.giris: Room = giris
        self.yatak_odasi: Room = yatak_odasi
        self.rooms: dict[str, Room] = rooms
        self.devices: dict[str, dict[str, Any]] = devices
        self.sensors: dict[str, SmartSensor] = sensors
        self.notifier: NotificationService = notifier
        self.security: SecuritySystem = security
        self.control_panel: ControlPanel = control_panel
        self.scheduler: CommandScheduler = scheduler
        self.automation: AutomationEngine = automation
        self.config: HomeSystemConfig = config if config is not None else HomeSystemConfig.get_instance()


def create_demo_home(verbose_notifications: bool = True) -> SmartHomeContext:
    """Örnek evi, cihaz ailelerini, adaptörü, senaryoları ve kuralları oluşturur."""
    hue_factory = PhilipsHueFactory("HUE-BRIDGE-01")
    xiaomi_factory = XiaomiFactory("MIHOME-HUB-01")

    house = House("Akıllı Ev")
    floor1 = Floor("1. Kat")
    floor2 = Floor("2. Kat")

    salon = Room("Salon")
    giris = Room("Giriş")
    yatak_odasi = Room("Yatak Odası")

    # 1. Kat Philips Hue ekosistemi, 2. Kat Xiaomi ekosistemi ile kurulur.
    salon_devices = build_standard_room(salon, hue_factory, include_door_sensor=False)
    # Adapter: Üçüncü parti eski tip klima, SmartThermostat arayüzüne uyarlanarak Salona eklenir.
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

    sensors: dict[str, SmartSensor] = {
        "Salon Hareket Sensörü": salon_devices["motion_sensor"],
        "Giriş Hareket Sensörü": giris_devices["motion_sensor"],
        "Giriş Kapı Sensörü": giris_devices["door_sensor"],
        "Yatak Odası Hareket Sensörü": yatak_devices["motion_sensor"],
    }

    for sensor in sensors.values():
        sensor.attach(notifier)
        sensor.attach(security)
        sensor.attach(automation)

    automation.add_rule(
        AutomationRule(
            name="Giriş Otomatik Aydınlatma",
            event_type=EventType.MOTION_DETECTED,
            room_name="Giriş",
            command=TurnOnCommand(giris_devices["lamp"]),
        )
    )

    eve_gelis = MacroCommand(
        "Eve Geliş",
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

    control_panel.register_scenario("Eve Geliş", eve_gelis)
    control_panel.register_scenario("Gece Modu", gece_modu)
    scheduler.schedule("23:00", gece_modu)

    return SmartHomeContext(
        house=house,
        floor1=floor1,
        floor2=floor2,
        salon=salon,
        giris=giris,
        yatak_odasi=yatak_odasi,
        rooms={"Salon": salon, "Giriş": giris, "Yatak Odası": yatak_odasi},
        devices={"Salon": salon_devices, "Giriş": giris_devices, "Yatak Odası": yatak_devices},
        sensors=sensors,
        notifier=notifier,
        security=security,
        control_panel=control_panel,
        scheduler=scheduler,
        automation=automation,
        config=config,
    )


def run_demo(ctx: SmartHomeContext | None = None) -> None:
    """Yedi tasarım kalıbını adım adım gösteren demo akışı."""
    if ctx is None:
        ctx = create_demo_home(verbose_notifications=True)

    print("\n=== 1. ABSTRACT FACTORY & COMPOSITE: EV HİYERARŞİSİ ===")
    print(ctx.house.get_status())
    print(f"Güvenlik Modu: {ctx.security.get_mode().value} | Saat: {ctx.scheduler.get_current_time()}")

    print("\n=== 2. COMMAND & ADAPTER: 'Eve Geliş' SENARYOSU VE UNDO ===")
    print(ctx.control_panel.run_scenario("Eve Geliş"))
    total_watt = ctx.house.get_power_consumption()
    print(
        f"Senaryo sonrası ev toplam gücü: {total_watt:.2f} W "
        f"(Tahmini saatlik maliyet: {ctx.config.estimate_hourly_cost(total_watt):.2f} TL)"
    )
    if ctx.config.is_power_over_threshold(total_watt):
        print(
            f"[GÜÇ UYARISI] Anlık tüketim ({total_watt:.2f} W), "
            f"tanımlı eşiği ({ctx.config.max_power_warning_watt:.2f} W) aştı!"
        )
    print(ctx.devices["Salon"]["legacy_ac"].get_status())
    print(ctx.control_panel.run_command(CategoryPowerCommand(ctx.salon, DeviceCategory.LAMP, False)))
    print(f"Salon lambası açık mı? {ctx.devices['Salon']['lamp'].is_on()}")
    print(ctx.control_panel.undo_last())
    print(f"Undo sonrası salon lambası açık mı? {ctx.devices['Salon']['lamp'].is_on()}")

    print("\n=== 3. OBSERVER & OTOMASYON: GİRİŞ HAREKET SENSÖRÜ ===")
    giris_lambasi = ctx.devices["Giriş"]["lamp"]
    ctx.control_panel.run_command(TurnOffCommand(giris_lambasi))
    ctx.sensors["Giriş Hareket Sensörü"].trigger("Koridorda hareket")
    print(f"Tetikleme sonrası Giriş lambası: {'AÇIK' if giris_lambasi.is_on() else 'KAPALI'}")

    print("\n=== 4. STATE: GÜVENLİK MODLARI VE SENSÖR TEPKİLERİ ===")
    print(ctx.control_panel.run_command(SetSecurityModeCommand(ctx.security, SecurityMode.ARMED_HOME)))
    ctx.sensors["Salon Hareket Sensörü"].trigger("Oturma alanında hareket")
    print(f"Evde modunda hareket sonrası durum: {ctx.security.get_mode().value}")
    ctx.sensors["Giriş Kapı Sensörü"].trigger("Ön kapı açıldı")
    print(f"Evde modunda kapı sonrası durum: {ctx.security.get_mode().value}")
    print(ctx.security.arm_away())
    print(ctx.security.disarm("0000"))
    print(ctx.security.disarm(ctx.config.default_pin))

    print("\n=== 5. ZAMANLAYICI: SAAT 23:00'A İLERLETİLİYOR ===")
    for line in ctx.scheduler.advance_to("23:00"):
        print(line)

    print("\n=== 6. SINGLETON: MERKEZİ YAPILANDIRMA VE DENETİM GÜNLÜĞÜ ===")
    audit_entries = ctx.config.get_audit_log()
    print(
        f"kWh Birim Fiyatı: {ctx.config.kwh_unit_price:.2f} TL | "
        f"Güç Uyarı Eşiği: {ctx.config.max_power_warning_watt:.2f} W | "
        f"Toplam Denetim Kaydı: {len(audit_entries)}"
    )
    for entry in audit_entries[-5:]:
        print(f"  {entry}")

    print("\n=== SON DURUM ÖZETİ ===")
    print(ctx.house.get_status())
    print(f"Güvenlik Modu: {ctx.security.get_mode().value} | Saat: {ctx.scheduler.get_current_time()}")


def run_interactive_menu() -> None:
    """Kullanıcı etkileşimli konsol menüsünü çalıştırır."""
    ctx = create_demo_home(verbose_notifications=True)
    print(f"Akıllı Ev Otomasyon Sistemi Konsol Simülasyonu (Varsayılan PIN: {ctx.config.default_pin})")

    while True:
        print(
            f"\n[Saat: {ctx.scheduler.get_current_time()} | "
            f"Güvenlik: {ctx.security.get_mode().value} | "
            f"Toplam Güç: {ctx.house.get_power_consumption():.2f} W]"
        )
        print("1. Ev durumunu ve güç tüketimini göster")
        print("2. Alan/cihaz kontrol et")
        print("3. Hazır senaryo çalıştır (Eve Geliş / Gece Modu)")
        print("4. Son komutu geri al (Undo)")
        print("5. Sensör tetikle (Hareket / Kapı)")
        print("6. Güvenlik modunu değiştir")
        print("7. Simülasyon saatini ileri al (Zamanlayıcı)")
        print("8. Otomatik demoyu çalıştır")
        print("0. Çıkış")

        secim = input("Seçiminiz: ").strip()
        if secim == "1":
            print("\n" + ctx.house.get_status())
        elif secim == "2":
            print("1) Tüm evi kapat  2) Salon lambalarını kapat  3) Salon lambalarını aç  4) Salon sıcaklığı")
            alt = input("İşlem: ").strip()
            if alt == "1":
                print(ctx.control_panel.run_command(TurnOffCommand(ctx.house)))
            elif alt == "2":
                print(ctx.control_panel.run_command(CategoryPowerCommand(ctx.salon, DeviceCategory.LAMP, False)))
            elif alt == "3":
                print(ctx.control_panel.run_command(CategoryPowerCommand(ctx.salon, DeviceCategory.LAMP, True)))
            elif alt == "4":
                try:
                    derece = float(input("Salon hedef sıcaklığı (°C): ").strip())
                    print(ctx.control_panel.run_command(SetTemperatureCommand(ctx.devices["Salon"]["thermostat"], derece)))
                except ValueError as err:
                    print(f"Hata: {err}")
        elif secim == "3":
            print("1) Eve Geliş  2) Gece Modu")
            s = input("Senaryo: ").strip()
            if s == "1":
                print(ctx.control_panel.run_scenario("Eve Geliş"))
            elif s == "2":
                print(ctx.control_panel.run_scenario("Gece Modu"))
        elif secim == "4":
            print(ctx.control_panel.undo_last())
        elif secim == "5":
            sensor_list = list(ctx.sensors.keys())
            for i, ad in enumerate(sensor_list, start=1):
                print(f"{i}) {ad}")
            no = input("Sensör no: ").strip()
            if no.isdigit() and 1 <= int(no) <= len(sensor_list):
                secilen = ctx.sensors[sensor_list[int(no) - 1]]
                if secilen.trigger("Kullanıcı tetiklemesi") is None:
                    print(f"{secilen.name} kapalı olduğu için olay üretmedi.")
        elif secim == "6":
            print("1) Devre Dışı  2) Evde  3) Dışarıda")
            m = input("Hedef mod: ").strip()
            if m == "1":
                pin = input("PIN: ").strip()
                print(ctx.control_panel.run_command(SetSecurityModeCommand(ctx.security, SecurityMode.DISARMED, pin)))
            elif m == "2":
                print(ctx.control_panel.run_command(SetSecurityModeCommand(ctx.security, SecurityMode.ARMED_HOME)))
            elif m == "3":
                print(ctx.control_panel.run_command(SetSecurityModeCommand(ctx.security, SecurityMode.ARMED_AWAY)))
        elif secim == "7":
            saat = input("Hedef saat (SS:DD, örnek 23:00): ").strip()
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
            print("Simülasyon sonlandırıldı.")
            break
        else:
            print("Geçersiz seçim.")


def main() -> None:
    if "--demo" in sys.argv:
        run_demo()
    else:
        run_interactive_menu()


if __name__ == "__main__":
    main()
