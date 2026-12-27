"""Facade tasarım kalıbı ile birleşik akıllı ev yönetim cephesi."""

from __future__ import annotations

from typing import Any

from smart_home.adapters import LegacyACAdapter, LegacyAirConditioner
from smart_home.automation import AutomationEngine, AutomationRule
from smart_home.base_devices import SmartSensor, SmartThermostat
from smart_home.commands import (
    CategoryPowerCommand,
    ControlPanel,
    MacroCommand,
    SetSecurityModeCommand,
    SetTemperatureCommand,
    TurnOffCommand,
    TurnOnCommand,
)
from smart_home.components import DeviceCategory, Floor, House, Room, SmartComponent
from smart_home.config import HomeSystemConfig
from smart_home.factories import PhilipsHueFactory, XiaomiFactory, build_standard_room
from smart_home.observer import EventType, NotificationService, SensorEvent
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


def _build_default_context(verbose_notifications: bool = True) -> SmartHomeContext:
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


class SmartHomeFacade:
    """Facade: Çok sayıda alt sistem sınıfını tek ve sade bir üst arayüz altında birleştirir."""

    def __init__(
        self,
        verbose_notifications: bool = True,
        context: SmartHomeContext | None = None,
    ) -> None:
        self._context: SmartHomeContext = (
            context if context is not None else _build_default_context(verbose_notifications)
        )

    @property
    def config(self) -> HomeSystemConfig:
        """Aktif Singleton sistem yapılandırmasını döndürür."""
        return self._context.config

    def get_context(self) -> SmartHomeContext:
        """Gelişmiş kullanım veya raporlama için alt sistem bağlamını döndürür."""
        return self._context

    def _get_room(self, room_name: str) -> Room:
        if room_name not in self._context.rooms:
            raise KeyError(f"Oda bulunamadı: {room_name}")
        return self._context.rooms[room_name]

    def _get_device(self, room_name: str, device_key: str) -> SmartComponent:
        if room_name not in self._context.devices:
            raise KeyError(f"Oda bulunamadı: {room_name}")
        room_devices = self._context.devices[room_name]
        if device_key not in room_devices:
            raise KeyError(f"'{room_name}' odasında '{device_key}' cihazı bulunamadı.")
        return room_devices[device_key]

    def get_house_status(self) -> str:
        """Evin tüm kat, oda ve cihaz durumlarını hiyerarşik metin olarak döndürür."""
        return self._context.house.get_status()

    def get_power_summary(self) -> dict[str, float | bool]:
        """Anlık toplam güç, saatlik maliyet ve eşik aşım özetini hesaplar."""
        total_watt = self._context.house.get_power_consumption()
        return {
            "total_watt": total_watt,
            "hourly_cost_tl": self.config.estimate_hourly_cost(total_watt),
            "warning_threshold_watt": self.config.max_power_warning_watt,
            "is_over_threshold": self.config.is_power_over_threshold(total_watt),
        }

    def turn_on_house(self) -> str:
        """Evdeki tüm cihazları komut geçmişine ekleyerek açar."""
        return self._context.control_panel.run_command(TurnOnCommand(self._context.house))

    def turn_off_house(self) -> str:
        """Evdeki tüm cihazları komut geçmişine ekleyerek kapatır."""
        return self._context.control_panel.run_command(TurnOffCommand(self._context.house))

    def set_room_lights(self, room_name: str, turn_on: bool) -> str:
        """Belirtilen odadaki yalnızca lamba kategorisindeki cihazları açar veya kapatır."""
        room = self._get_room(room_name)
        return self._context.control_panel.run_command(
            CategoryPowerCommand(room, DeviceCategory.LAMP, turn_on)
        )

    def set_room_temperature(
        self,
        room_name: str,
        temperature: float,
        use_legacy_ac: bool = False,
    ) -> str:
        """Belirtilen odanın termostat veya adaptörlü klima sıcaklığını ayarlar."""
        device_key = "legacy_ac" if use_legacy_ac else "thermostat"
        device = self._get_device(room_name, device_key)
        if not isinstance(device, SmartThermostat):
            raise TypeError(f"'{device_key}' cihazı termostat arayüzünü desteklemiyor.")
        return self._context.control_panel.run_command(
            SetTemperatureCommand(device, temperature)
        )

    def turn_on_device(self, room_name: str, device_key: str) -> str:
        """Belirtilen odadaki tek bir cihazı açar."""
        device = self._get_device(room_name, device_key)
        return self._context.control_panel.run_command(TurnOnCommand(device))

    def turn_off_device(self, room_name: str, device_key: str) -> str:
        """Belirtilen odadaki tek bir cihazı kapatır."""
        device = self._get_device(room_name, device_key)
        return self._context.control_panel.run_command(TurnOffCommand(device))

    def is_device_on(self, room_name: str, device_key: str) -> bool:
        """Belirtilen odadaki cihazın açık olup olmadığını döndürür."""
        return self._get_device(room_name, device_key).is_on()

    def get_device_status(self, room_name: str, device_key: str) -> str:
        """Belirtilen odadaki tek bir cihazın durum satırını döndürür."""
        return self._get_device(room_name, device_key).get_status()

    def run_scenario(self, scenario_name: str) -> str:
        """Kayıtlı bir makro senaryoyu çalıştırır."""
        return self._context.control_panel.run_scenario(scenario_name)

    def list_scenarios(self) -> list[str]:
        """Kayıtlı makro senaryo adlarını döndürür."""
        return self._context.control_panel.list_scenarios()

    def undo_last_action(self) -> str:
        """Kontrol panelinde çalıştırılan son komutu geri alır."""
        return self._context.control_panel.undo_last()

    def get_command_history(self) -> list[str]:
        """Çalıştırılan komutların geçmiş açıklamalarını döndürür."""
        return self._context.control_panel.get_history()

    def list_sensors(self) -> list[str]:
        """Sistemde kayıtlı tüm sensör adlarını döndürür."""
        return list(self._context.sensors.keys())

    def trigger_sensor(self, sensor_name: str, details: str = "") -> SensorEvent | None:
        """Adı verilen sensörü tetikler ve oluşan olayı döndürür."""
        if sensor_name not in self._context.sensors:
            raise KeyError(f"Sensör bulunamadı: {sensor_name}")
        return self._context.sensors[sensor_name].trigger(details)

    def get_security_mode(self) -> SecurityMode:
        """Aktif güvenlik modunu döndürür."""
        return self._context.security.get_mode()

    def set_security_mode(self, target_mode: SecurityMode, pin: str | None = None) -> str:
        """Güvenlik modunu komut geçmişine ekleyerek değiştirir."""
        return self._context.control_panel.run_command(
            SetSecurityModeCommand(self._context.security, target_mode, pin=pin)
        )

    def get_current_time(self) -> str:
        """Mevcut simülasyon saatini 'SS:DD' biçiminde döndürür."""
        return self._context.scheduler.get_current_time()

    def advance_time(self, time_str: str) -> list[str]:
        """Simülasyon saatini ileri alır ve zamanı gelen görevleri çalıştırır."""
        return self._context.scheduler.advance_to(time_str)

    def get_audit_log(self) -> list[str]:
        """Merkezi Singleton denetim günlüğünün kopyasını döndürür."""
        return self.config.get_audit_log()

    def get_notifications(self) -> list[str]:
        """Bildirim servisinde kaydedilen tüm bildirim ve uyarıları döndürür."""
        return self._context.notifier.get_messages()

    def get_automation_log(self) -> list[str]:
        """Otomasyon motorunun tetiklediği kuralların kayıtlarını döndürür."""
        return list(self._context.automation.execution_log)
