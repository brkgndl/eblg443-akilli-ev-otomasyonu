"""State tasarim kalibi ile akilli ev guvenlik sistemi."""

from abc import ABC, abstractmethod
from enum import Enum

from smart_home.config import HomeSystemConfig
from smart_home.observer import EventType, SensorObserver


class SecurityMode(Enum):
    """Guvenlik sisteminin bulunabilecegi durumlar."""

    DISARMED = "Devre Disi"
    ARMED_HOME = "Evde"
    ARMED_AWAY = "Disarida"
    ALARM = "Alarm"


class SecurityState(ABC):
    """State kalibindaki soyut durum arayuzu."""

    @abstractmethod
    def get_mode(self):
        pass

    @abstractmethod
    def handle_sensor_event(self, context, event):
        pass

    @abstractmethod
    def arm_home(self, context):
        pass

    @abstractmethod
    def arm_away(self, context):
        pass

    @abstractmethod
    def disarm(self, context, pin):
        pass


class DisarmedState(SecurityState):
    """ConcreteState: Guvenlik sistemi devre disi."""

    def get_mode(self):
        return SecurityMode.DISARMED

    def handle_sensor_event(self, context, event):
        return (
            f"Guvenlik [Devre Disi]: {event.room_name} odasinda {event.event_type.value} "
            "algilandi, sistem pasif oldugu icin alarm verilmedi."
        )

    def arm_home(self, context):
        context.transition_to(ArmedHomeState())
        return "Guvenlik sistemi Evde moduna alindi."

    def arm_away(self, context):
        context.transition_to(ArmedAwayState())
        return "Guvenlik sistemi Disarida moduna alindi."

    def disarm(self, context, pin):
        return "Guvenlik sistemi zaten Devre Disi durumunda."


class ArmedHomeState(SecurityState):
    """ConcreteState: Evde modu (hareket serbest, kapi acilmasi alarm verir)."""

    def get_mode(self):
        return SecurityMode.ARMED_HOME

    def handle_sensor_event(self, context, event):
        if event.event_type == EventType.DOOR_OPENED:
            context.transition_to(AlarmState())
            return (
                f"ALARM TETIKLENDI! [Evde Modu] {event.room_name} kapi sensoru acildi "
                f"({event.sensor_name})."
            )
        return (
            f"Guvenlik [Evde]: {event.room_name} icindeki {event.event_type.value} "
            "olayi normal kabul edildi."
        )

    def arm_home(self, context):
        return "Guvenlik sistemi zaten Evde modunda."

    def arm_away(self, context):
        context.transition_to(ArmedAwayState())
        return "Guvenlik sistemi Evde modundan Disarida moduna gecirildi."

    def disarm(self, context, pin):
        if not context.verify_pin(pin):
            return "Hatali PIN! Guvenlik sistemi Evde modunda kalmaya devam ediyor."
        context.transition_to(DisarmedState())
        return "Guvenlik sistemi Devre Disi birakildi."


class ArmedAwayState(SecurityState):
    """ConcreteState: Disarida modu (hareket ve kapi olayi alarm verir)."""

    def get_mode(self):
        return SecurityMode.ARMED_AWAY

    def handle_sensor_event(self, context, event):
        if event.event_type in (EventType.MOTION_DETECTED, EventType.DOOR_OPENED):
            context.transition_to(AlarmState())
            return (
                f"ALARM TETIKLENDI! [Disarida Modu] {event.room_name} odasinda "
                f"{event.event_type.value} algilandi ({event.sensor_name})."
            )
        return (
            f"Guvenlik [Disarida]: {event.room_name} odasinda {event.event_type.value} "
            "kaydedildi."
        )

    def arm_home(self, context):
        context.transition_to(ArmedHomeState())
        return "Guvenlik sistemi Disarida modundan Evde moduna gecirildi."

    def arm_away(self, context):
        return "Guvenlik sistemi zaten Disarida modunda."

    def disarm(self, context, pin):
        if not context.verify_pin(pin):
            return "Hatali PIN! Guvenlik sistemi Disarida modunda kalmaya devam ediyor."
        context.transition_to(DisarmedState())
        return "Guvenlik sistemi Devre Disi birakildi."


class AlarmState(SecurityState):
    """ConcreteState: Alarm durumu (yalnizca gecerli PIN ile kapatilabilir)."""

    def get_mode(self):
        return SecurityMode.ALARM

    def handle_sensor_event(self, context, event):
        return (
            f"ALARM SURUYOR! Yeni ihlal kaydi: {event.room_name} / "
            f"{event.sensor_name} ({event.event_type.value})."
        )

    def arm_home(self, context):
        return "Alarm aktifken Evde moduna gecilemez, once gecerli PIN ile devre disi birakilmalidir."

    def arm_away(self, context):
        return "Alarm aktifken Disarida moduna gecilemez, once gecerli PIN ile devre disi birakilmalidir."

    def disarm(self, context, pin):
        if not context.verify_pin(pin):
            return "Hatali PIN! Alarm kapatilamadi."
        context.transition_to(DisarmedState())
        return "Gecerli PIN girildi. Alarm susturuldu ve sistem Devre Disi birakildi."


class SecuritySystem(SensorObserver):
    """State Context ve Observer ConcreteObserver sinifi."""

    def __init__(self, pin=None, notifier=None):
        self._state = DisarmedState()
        self._custom_pin = pin
        self._notifier = notifier
        self.event_log = []

    @property
    def _config(self):
        return HomeSystemConfig.get_instance()

    def transition_to(self, new_state):
        self._state = new_state
        self._config.log_event("Guvenlik", f"Durum degisti -> {new_state.get_mode().value}")

    def get_mode(self):
        return self._state.get_mode()

    def verify_pin(self, pin):
        expected_pin = self._config.default_pin if self._custom_pin is None else self._custom_pin
        return pin == expected_pin

    def arm_home(self):
        return self._state.arm_home(self)

    def arm_away(self):
        return self._state.arm_away(self)

    def disarm(self, pin):
        return self._state.disarm(self, pin)

    def update(self, event):
        result = self._state.handle_sensor_event(self, event)
        self.event_log.append(result)
        self._config.log_event("Guvenlik", result)
        if self._notifier is not None and self.get_mode() == SecurityMode.ALARM:
            self._notifier.send_alert(result)
