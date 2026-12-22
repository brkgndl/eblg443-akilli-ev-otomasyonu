"""State tasarım kalıbı ile akıllı ev güvenlik sistemi."""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum

from smart_home.config import HomeSystemConfig
from smart_home.observer import EventType, NotificationService, SensorEvent, SensorObserver


class SecurityMode(Enum):
    """Güvenlik sisteminin bulunabileceği durumlar."""

    DISARMED = "Devre Dışı"
    ARMED_HOME = "Evde"
    ARMED_AWAY = "Dışarıda"
    ALARM = "Alarm"


class SecurityState(ABC):
    """State kalıbındaki soyut durum arayüzü."""

    @abstractmethod
    def get_mode(self) -> SecurityMode:
        pass

    @abstractmethod
    def handle_sensor_event(self, context: SecuritySystem, event: SensorEvent) -> str:
        pass

    @abstractmethod
    def arm_home(self, context: SecuritySystem) -> str:
        pass

    @abstractmethod
    def arm_away(self, context: SecuritySystem) -> str:
        pass

    @abstractmethod
    def disarm(self, context: SecuritySystem, pin: str) -> str:
        pass


class DisarmedState(SecurityState):
    """ConcreteState: Güvenlik sistemi devre dışı."""

    def get_mode(self) -> SecurityMode:
        return SecurityMode.DISARMED

    def handle_sensor_event(self, context: SecuritySystem, event: SensorEvent) -> str:
        return (
            f"Güvenlik [Devre Dışı]: {event.room_name} odasında {event.event_type.value} "
            "algılandı, sistem pasif olduğu için alarm verilmedi."
        )

    def arm_home(self, context: SecuritySystem) -> str:
        context.transition_to(ArmedHomeState())
        return "Güvenlik sistemi Evde moduna alındı."

    def arm_away(self, context: SecuritySystem) -> str:
        context.transition_to(ArmedAwayState())
        return "Güvenlik sistemi Dışarıda moduna alındı."

    def disarm(self, context: SecuritySystem, pin: str) -> str:
        return "Güvenlik sistemi zaten Devre Dışı durumunda."


class ArmedHomeState(SecurityState):
    """ConcreteState: Evde modu (hareket serbest, kapı açılması alarm verir)."""

    def get_mode(self) -> SecurityMode:
        return SecurityMode.ARMED_HOME

    def handle_sensor_event(self, context: SecuritySystem, event: SensorEvent) -> str:
        if event.event_type == EventType.DOOR_OPENED:
            context.transition_to(AlarmState())
            return (
                f"ALARM TETİKLENDİ! [Evde Modu] {event.room_name} kapı sensörü açıldı "
                f"({event.sensor_name})."
            )
        return (
            f"Güvenlik [Evde]: {event.room_name} içindeki {event.event_type.value} "
            "olayı normal kabul edildi."
        )

    def arm_home(self, context: SecuritySystem) -> str:
        return "Güvenlik sistemi zaten Evde modunda."

    def arm_away(self, context: SecuritySystem) -> str:
        context.transition_to(ArmedAwayState())
        return "Güvenlik sistemi Evde modundan Dışarıda moduna geçirildi."

    def disarm(self, context: SecuritySystem, pin: str) -> str:
        if not context.verify_pin(pin):
            return "Hatalı PIN! Güvenlik sistemi Evde modunda kalmaya devam ediyor."
        context.transition_to(DisarmedState())
        return "Güvenlik sistemi Devre Dışı bırakıldı."


class ArmedAwayState(SecurityState):
    """ConcreteState: Dışarıda modu (hareket ve kapı olayı alarm verir)."""

    def get_mode(self) -> SecurityMode:
        return SecurityMode.ARMED_AWAY

    def handle_sensor_event(self, context: SecuritySystem, event: SensorEvent) -> str:
        if event.event_type in (EventType.MOTION_DETECTED, EventType.DOOR_OPENED):
            context.transition_to(AlarmState())
            return (
                f"ALARM TETİKLENDİ! [Dışarıda Modu] {event.room_name} odasında "
                f"{event.event_type.value} algılandı ({event.sensor_name})."
            )
        return (
            f"Güvenlik [Dışarıda]: {event.room_name} odasında {event.event_type.value} "
            "kaydedildi."
        )

    def arm_home(self, context: SecuritySystem) -> str:
        context.transition_to(ArmedHomeState())
        return "Güvenlik sistemi Dışarıda modundan Evde moduna geçirildi."

    def arm_away(self, context: SecuritySystem) -> str:
        return "Güvenlik sistemi zaten Dışarıda modunda."

    def disarm(self, context: SecuritySystem, pin: str) -> str:
        if not context.verify_pin(pin):
            return "Hatalı PIN! Güvenlik sistemi Dışarıda modunda kalmaya devam ediyor."
        context.transition_to(DisarmedState())
        return "Güvenlik sistemi Devre Dışı bırakıldı."


class AlarmState(SecurityState):
    """ConcreteState: Alarm durumu (yalnızca geçerli PIN ile kapatılabilir)."""

    def get_mode(self) -> SecurityMode:
        return SecurityMode.ALARM

    def handle_sensor_event(self, context: SecuritySystem, event: SensorEvent) -> str:
        return (
            f"ALARM SÜRÜYOR! Yeni ihlal kaydı: {event.room_name} / "
            f"{event.sensor_name} ({event.event_type.value})."
        )

    def arm_home(self, context: SecuritySystem) -> str:
        return "Alarm aktifken Evde moduna geçilemez, önce geçerli PIN ile devre dışı bırakılmalıdır."

    def arm_away(self, context: SecuritySystem) -> str:
        return "Alarm aktifken Dışarıda moduna geçilemez, önce geçerli PIN ile devre dışı bırakılmalıdır."

    def disarm(self, context: SecuritySystem, pin: str) -> str:
        if not context.verify_pin(pin):
            return "Hatalı PIN! Alarm kapatılamadı."
        context.transition_to(DisarmedState())
        return "Geçerli PIN girildi. Alarm susturuldu ve sistem Devre Dışı bırakıldı."


class SecuritySystem(SensorObserver):
    """State Context ve Observer ConcreteObserver sınıfı."""

    def __init__(
        self,
        pin: str | None = None,
        notifier: NotificationService | None = None,
    ) -> None:
        self._state: SecurityState = DisarmedState()
        self._custom_pin: str | None = pin
        self._notifier: NotificationService | None = notifier
        self.event_log: list[str] = []

    @property
    def _config(self) -> HomeSystemConfig:
        return HomeSystemConfig.get_instance()

    def transition_to(self, new_state: SecurityState) -> None:
        self._state = new_state
        self._config.log_event("Güvenlik", f"Durum değişti -> {new_state.get_mode().value}")

    def get_mode(self) -> SecurityMode:
        return self._state.get_mode()

    def verify_pin(self, pin: str) -> bool:
        expected_pin = self._config.default_pin if self._custom_pin is None else self._custom_pin
        return pin == expected_pin

    def arm_home(self) -> str:
        return self._state.arm_home(self)

    def arm_away(self) -> str:
        return self._state.arm_away(self)

    def disarm(self, pin: str) -> str:
        return self._state.disarm(self, pin)

    def update(self, event: SensorEvent) -> None:
        result = self._state.handle_sensor_event(self, event)
        self.event_log.append(result)
        self._config.log_event("Güvenlik", result)
        if self._notifier is not None and self.get_mode() == SecurityMode.ALARM:
            self._notifier.send_alert(result)
