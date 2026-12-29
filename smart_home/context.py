"""Akıllı ev alt sistem bileşenlerini oluşturan ve bir arada tutan bağlam modülü."""

from __future__ import annotations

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
    """Akıllı ev alt sistem bileşenlerini bir arada tutan çalışma bağlamı."""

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
        self._explicit_config: HomeSystemConfig | None = config

    @property
    def config(self) -> HomeSystemConfig:
        if self._explicit_config is not None:
            return self._explicit_config
        return HomeSystemConfig.get_instance()


def build_default_context(verbose_notifications: bool = True) -> SmartHomeContext:
    """Örnek ev hiyerarşisini, marka ailelerini, adaptörü, senaryoları ve kuralları kurar."""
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
    salon_ac = LegacyACAdapter(
        "Salon Eski Tip Klima",
        "Salon",
        LegacyAirConditioner("Arçelik IR-9000"),
    )
    salon.add(salon_ac)
    salon_devices["legacy_ac"] = salon_ac
    giris_devices = build_standard_room(giris, hue_factory, include_door_sensor=True)
    yatak_devices = build_standard_room(yatak_odasi, xiaomi_factory, include_door_sensor=False)

    floor1.add(salon)
    floor1.add(giris)
    floor2.add(yatak_odasi)
    house.add(floor1)
    house.add(floor2)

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
    )
