"""Observer tasarim kalibi temel arayuzleri ve bildirim servisi."""

from abc import ABC, abstractmethod
from enum import Enum


class EventType(Enum):
    """Sensorlerin uretebilecegi olay turleri."""

    MOTION_DETECTED = "hareket"
    DOOR_OPENED = "kapi_acildi"
    DOOR_CLOSED = "kapi_kapandi"


class SensorEvent:
    """Sensor tetiklendiginde dinleyicilere gonderilen olay bilgisi."""

    def __init__(self, sensor_name, room_name, event_type, brand, timestamp, details=""):
        self.sensor_name = sensor_name
        self.room_name = room_name
        self.event_type = event_type
        self.brand = brand
        self.timestamp = timestamp
        self.details = details


class SensorObserver(ABC):
    """Observer kalibindaki gozlemci (Observer) arayuzu."""

    @abstractmethod
    def update(self, event):
        pass


class SensorSubject(ABC):
    """Observer kalibindaki yayinci (Subject) arayuzu."""

    @abstractmethod
    def attach(self, observer):
        pass

    @abstractmethod
    def detach(self, observer):
        pass

    @abstractmethod
    def notify(self, event):
        pass


class NotificationService(SensorObserver):
    """ConcreteObserver: Sensor olaylarini ve guvenlik uyarilarini kaydeder."""

    def __init__(self, verbose=False):
        self.messages = []
        self.verbose = verbose

    def update(self, event):
        detay = f" ({event.details})" if event.details else ""
        mesaj = (
            f"[{event.timestamp}] BILDIRIM - {event.room_name} / {event.sensor_name} "
            f"[{event.brand}]: {event.event_type.value}{detay}"
        )
        self.messages.append(mesaj)
        if self.verbose:
            print(mesaj)

    def send_alert(self, message):
        uyari = f"[UYARI] {message}"
        self.messages.append(uyari)
        if self.verbose:
            print(uyari)

    def get_messages(self):
        return list(self.messages)

    def clear(self):
        self.messages.clear()
