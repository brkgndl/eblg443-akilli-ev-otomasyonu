"""Observer tasarım kalıbı temel arayüzleri ve bildirim servisi."""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum


class EventType(Enum):
    """Sensörlerin üretebileceği olay türleri."""

    MOTION_DETECTED = "hareket"
    DOOR_OPENED = "kapı_açıldı"
    DOOR_CLOSED = "kapı_kapandı"


class SensorEvent:
    """Sensör tetiklendiğinde dinleyicilere gönderilen olay bilgisi."""

    def __init__(
        self,
        sensor_name: str,
        room_name: str,
        event_type: EventType,
        brand: str,
        timestamp: str,
        details: str = "",
    ) -> None:
        self.sensor_name: str = sensor_name
        self.room_name: str = room_name
        self.event_type: EventType = event_type
        self.brand: str = brand
        self.timestamp: str = timestamp
        self.details: str = details


class SensorObserver(ABC):
    """Observer kalıbındaki gözlemci (Observer) arayüzü."""

    @abstractmethod
    def update(self, event: SensorEvent) -> None:
        pass


class SensorSubject(ABC):
    """Observer kalıbındaki yayıncı (Subject) arayüzü."""

    @abstractmethod
    def attach(self, observer: SensorObserver) -> None:
        pass

    @abstractmethod
    def detach(self, observer: SensorObserver) -> None:
        pass

    @abstractmethod
    def notify(self, event: SensorEvent) -> None:
        pass


class NotificationService(SensorObserver):
    """ConcreteObserver: Sensör olaylarını ve güvenlik uyarılarını kaydeder."""

    def __init__(self, verbose: bool = False) -> None:
        self.messages: list[str] = []
        self.verbose: bool = verbose

    def update(self, event: SensorEvent) -> None:
        detay = f" ({event.details})" if event.details else ""
        mesaj = (
            f"[{event.timestamp}] BİLDİRİM - {event.room_name} / {event.sensor_name} "
            f"[{event.brand}]: {event.event_type.value}{detay}"
        )
        self.messages.append(mesaj)
        if self.verbose:
            print(mesaj)

    def send_alert(self, message: str) -> None:
        uyari = f"[UYARI] {message}"
        self.messages.append(uyari)
        if self.verbose:
            print(uyari)

    def get_messages(self) -> list[str]:
        return list(self.messages)

    def clear(self) -> None:
        self.messages.clear()
