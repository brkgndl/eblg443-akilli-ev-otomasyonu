"""Soyut urun siniflari ve marka bazli somut akilli ev cihazlari."""

from abc import ABC, abstractmethod
from datetime import datetime

from smart_home.components import DeviceCategory, SmartComponent
from smart_home.observer import EventType, SensorEvent, SensorSubject


class SmartDevice(SmartComponent, ABC):
    """Composite Leaf: Tekil cihazlar icin ortak taban sinif."""

    def __init__(self, name, room_name, brand, protocol):
        super().__init__(name)
        self.room_name = room_name
        self.brand = brand
        self.protocol = protocol
        self._is_on = False

    def turn_on(self):
        self._is_on = True

    def turn_off(self):
        self._is_on = False

    def turn_on_by_category(self, category):
        if self.get_category() == category:
            self.turn_on()

    def turn_off_by_category(self, category):
        if self.get_category() == category:
            self.turn_off()

    def is_on(self):
        return self._is_on

    def snapshot_states(self):
        return {self: self._is_on}

    def restore_states(self, states):
        if self in states:
            if states[self]:
                self.turn_on()
            else:
                self.turn_off()


class SmartLamp(SmartDevice, ABC):
    """AbstractProduct: Soyut akilli lamba sinifi."""

    def __init__(self, name, room_name, brand, protocol):
        super().__init__(name, room_name, brand, protocol)
        self._brightness = 100

    def get_category(self):
        return DeviceCategory.LAMP

    def turn_on(self):
        if self._brightness == 0:
            self._brightness = 100
        self._is_on = True

    def set_brightness(self, level):
        if not 0 <= level <= 100:
            raise ValueError("Parlaklik seviyesi 0 ile 100 arasinda olmalidir.")
        self._brightness = level
        self._is_on = level > 0

    def get_brightness(self):
        return self._brightness


class SmartThermostat(SmartDevice, ABC):
    """AbstractProduct: Soyut akilli termostat sinifi."""

    def __init__(self, name, room_name, brand, protocol, min_temp, max_temp, default_temp=21.0):
        super().__init__(name, room_name, brand, protocol)
        self.min_temp = min_temp
        self.max_temp = max_temp
        self._temperature = default_temp

    def get_category(self):
        return DeviceCategory.THERMOSTAT

    def set_temperature(self, temp):
        if not self.min_temp <= temp <= self.max_temp:
            raise ValueError(
                f"Sicaklik {self.min_temp} ile {self.max_temp} derece arasinda olmalidir."
            )
        self._temperature = round(float(temp), 1)
        self._is_on = True

    def get_temperature(self):
        return self._temperature


class SmartSensor(SmartDevice, SensorSubject, ABC):
    """AbstractProduct ve Observer Subject: Soyut sensor sinifi."""

    def __init__(self, name, room_name, brand, protocol):
        super().__init__(name, room_name, brand, protocol)
        # Sensorler baslangicta aktif olur.
        self._is_on = True
        self._observers = []

    def get_category(self):
        return DeviceCategory.SENSOR

    def attach(self, observer):
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer):
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event):
        for observer in list(self._observers):
            observer.update(event)

    @abstractmethod
    def get_event_type(self):
        pass

    @abstractmethod
    def get_sensor_kind(self):
        pass

    def trigger(self, details=""):
        if not self._is_on:
            return None
        timestamp = datetime.now().strftime("%H:%M:%S")
        event = SensorEvent(
            sensor_name=self.name,
            room_name=self.room_name,
            event_type=self.get_event_type(),
            brand=self.brand,
            timestamp=timestamp,
            details=details,
        )
        self.notify(event)
        return event


# --- Philips Hue Urun Ailesi (Zigbee / Hue Bridge) ---


class HueLamp(SmartLamp):
    """ConcreteProduct: Philips Hue renk sicakligi destekli lamba."""

    def __init__(self, name, room_name, bridge_id="HUE-BRIDGE-01"):
        super().__init__(name, room_name, brand="Philips Hue", protocol=f"Zigbee ({bridge_id})")
        self.color_temp = 3000

    def set_color_temp(self, kelvin):
        if not 2000 <= kelvin <= 6500:
            raise ValueError("Renk sicakligi 2000K ile 6500K arasinda olmalidir.")
        self.color_temp = kelvin

    def get_power_consumption(self):
        if not self._is_on:
            return 0.4
        return round(0.4 + 9.1 * (self._brightness / 100.0), 2)

    def get_status(self, indent=0):
        prefix = " " * indent
        durum = "ACIK" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [Lamba | {self.brand} | {self.protocol}] {self.name}: "
            f"{durum} | Parlaklik: %{self._brightness} | Renk: {self.color_temp}K | "
            f"Guc: {self.get_power_consumption():.2f} W"
        )


class HueThermostat(SmartThermostat):
    """ConcreteProduct: Philips Hue akilli termostat."""

    def __init__(self, name, room_name, bridge_id="HUE-BRIDGE-01"):
        super().__init__(
            name,
            room_name,
            brand="Philips Hue",
            protocol=f"Zigbee ({bridge_id})",
            min_temp=10.0,
            max_temp=32.0,
        )

    def get_power_consumption(self):
        if not self._is_on:
            return 1.2
        heating_load = max(0.0, self._temperature - 18.0) * 12.0
        return round(1.2 + heating_load, 2)

    def get_status(self, indent=0):
        prefix = " " * indent
        durum = "ACIK" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [Termostat | {self.brand} | {self.protocol}] {self.name}: "
            f"{durum} | Hedef: {self._temperature:.1f} C | Guc: {self.get_power_consumption():.2f} W"
        )


class HueMotionSensor(SmartSensor):
    """ConcreteProduct: Philips Hue hareket sensoru."""

    def __init__(self, name, room_name, bridge_id="HUE-BRIDGE-01"):
        super().__init__(name, room_name, brand="Philips Hue", protocol=f"Zigbee ({bridge_id})")

    def get_event_type(self):
        return EventType.MOTION_DETECTED

    def get_sensor_kind(self):
        return "Hareket Sensoru"

    def get_power_consumption(self):
        return 0.2 if self._is_on else 0.0

    def get_status(self, indent=0):
        prefix = " " * indent
        durum = "AKTIF" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [{self.get_sensor_kind()} | {self.brand} | {self.protocol}] "
            f"{self.name}: {durum} | Guc: {self.get_power_consumption():.2f} W"
        )


class HueDoorSensor(SmartSensor):
    """ConcreteProduct: Philips Hue kapi sensoru."""

    def __init__(self, name, room_name, bridge_id="HUE-BRIDGE-01"):
        super().__init__(name, room_name, brand="Philips Hue", protocol=f"Zigbee ({bridge_id})")

    def get_event_type(self):
        return EventType.DOOR_OPENED

    def get_sensor_kind(self):
        return "Kapi Sensoru"

    def get_power_consumption(self):
        return 0.15 if self._is_on else 0.0

    def get_status(self, indent=0):
        prefix = " " * indent
        durum = "AKTIF" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [{self.get_sensor_kind()} | {self.brand} | {self.protocol}] "
            f"{self.name}: {durum} | Guc: {self.get_power_consumption():.2f} W"
        )


# --- Xiaomi Urun Ailesi (Wi-Fi / MiHome Hub) ---


class XiaomiLamp(SmartLamp):
    """ConcreteProduct: Xiaomi eco-mod destekli lamba."""

    def __init__(self, name, room_name, hub_id="MIHOME-HUB-01"):
        super().__init__(name, room_name, brand="Xiaomi", protocol=f"Wi-Fi ({hub_id})")
        self.eco_mode = False

    def set_eco_mode(self, enabled):
        self.eco_mode = enabled

    def get_power_consumption(self):
        if not self._is_on:
            return 0.8
        active = 10.2 * (self._brightness / 100.0)
        if self.eco_mode:
            active *= 0.75
        return round(0.8 + active, 2)

    def get_status(self, indent=0):
        prefix = " " * indent
        durum = "ACIK" if self._is_on else "KAPALI"
        eco_text = "Acik" if self.eco_mode else "Kapali"
        return (
            f"{prefix}- [Lamba | {self.brand} | {self.protocol}] {self.name}: "
            f"{durum} | Parlaklik: %{self._brightness} | Eco Mod: {eco_text} | "
            f"Guc: {self.get_power_consumption():.2f} W"
        )


class XiaomiThermostat(SmartThermostat):
    """ConcreteProduct: Xiaomi akilli termostat."""

    def __init__(self, name, room_name, hub_id="MIHOME-HUB-01"):
        super().__init__(
            name,
            room_name,
            brand="Xiaomi",
            protocol=f"Wi-Fi ({hub_id})",
            min_temp=12.0,
            max_temp=30.0,
        )

    def get_power_consumption(self):
        if not self._is_on:
            return 1.5
        heating_load = max(0.0, self._temperature - 18.0) * 10.5
        return round(1.5 + heating_load, 2)

    def get_status(self, indent=0):
        prefix = " " * indent
        durum = "ACIK" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [Termostat | {self.brand} | {self.protocol}] {self.name}: "
            f"{durum} | Hedef: {self._temperature:.1f} C | Guc: {self.get_power_consumption():.2f} W"
        )


class XiaomiMotionSensor(SmartSensor):
    """ConcreteProduct: Xiaomi hareket sensoru."""

    def __init__(self, name, room_name, hub_id="MIHOME-HUB-01"):
        super().__init__(name, room_name, brand="Xiaomi", protocol=f"Wi-Fi ({hub_id})")

    def get_event_type(self):
        return EventType.MOTION_DETECTED

    def get_sensor_kind(self):
        return "Hareket Sensoru"

    def get_power_consumption(self):
        return 0.6 if self._is_on else 0.0

    def get_status(self, indent=0):
        prefix = " " * indent
        durum = "AKTIF" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [{self.get_sensor_kind()} | {self.brand} | {self.protocol}] "
            f"{self.name}: {durum} | Guc: {self.get_power_consumption():.2f} W"
        )


class XiaomiDoorSensor(SmartSensor):
    """ConcreteProduct: Xiaomi kapi sensoru."""

    def __init__(self, name, room_name, hub_id="MIHOME-HUB-01"):
        super().__init__(name, room_name, brand="Xiaomi", protocol=f"Wi-Fi ({hub_id})")

    def get_event_type(self):
        return EventType.DOOR_OPENED

    def get_sensor_kind(self):
        return "Kapi Sensoru"

    def get_power_consumption(self):
        return 0.5 if self._is_on else 0.0

    def get_status(self, indent=0):
        prefix = " " * indent
        durum = "AKTIF" if self._is_on else "KAPALI"
        return (
            f"{prefix}- [{self.get_sensor_kind()} | {self.brand} | {self.protocol}] "
            f"{self.name}: {durum} | Guc: {self.get_power_consumption():.2f} W"
        )
