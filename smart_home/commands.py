"""Command tasarım kalıbı, somut cihaz/güvenlik komutları, makro senaryolar ve kontrol paneli."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence

from smart_home.base_devices import SmartLamp, SmartThermostat
from smart_home.components import DeviceCategory, SmartComponent
from smart_home.config import HomeSystemConfig
from smart_home.security import SecurityMode, SecuritySystem


class Command(ABC):
    """Command kalıbındaki soyut komut (Command) arayüzü."""

    @abstractmethod
    def execute(self) -> str:
        pass

    @abstractmethod
    def undo(self) -> str:
        pass

    @abstractmethod
    def description(self) -> str:
        pass


class TurnOnCommand(Command):
    """ConcreteCommand: Bir cihazı veya bileşen grubunu açar."""

    def __init__(self, component: SmartComponent) -> None:
        self.component: SmartComponent = component
        self._previous_states: dict[SmartComponent, bool] = {}

    def execute(self) -> str:
        self._previous_states = self.component.snapshot_states()
        self.component.turn_on()
        return f"{self.component.name} açıldı."

    def undo(self) -> str:
        self.component.restore_states(self._previous_states)
        return f"{self.component.name} açma işlemi geri alındı."

    def description(self) -> str:
        return f"{self.component.name} aç"


class TurnOffCommand(Command):
    """ConcreteCommand: Bir cihazı veya bileşen grubunu kapatır."""

    def __init__(self, component: SmartComponent) -> None:
        self.component: SmartComponent = component
        self._previous_states: dict[SmartComponent, bool] = {}

    def execute(self) -> str:
        self._previous_states = self.component.snapshot_states()
        self.component.turn_off()
        return f"{self.component.name} kapatıldı."

    def undo(self) -> str:
        self.component.restore_states(self._previous_states)
        return f"{self.component.name} kapatma işlemi geri alındı."

    def description(self) -> str:
        return f"{self.component.name} kapat"


class CategoryPowerCommand(Command):
    """ConcreteCommand: Bir alanda yalnızca seçili kategorideki cihazları açar/kapatır."""

    def __init__(
        self,
        component: SmartComponent,
        category: DeviceCategory,
        turn_on: bool,
    ) -> None:
        self.component: SmartComponent = component
        self.category: DeviceCategory = category
        self.turn_on: bool = turn_on
        self._previous_states: dict[SmartComponent, bool] = {}

    def execute(self) -> str:
        self._previous_states = self.component.snapshot_states()
        if self.turn_on:
            self.component.turn_on_by_category(self.category)
            action = "açıldı"
        else:
            self.component.turn_off_by_category(self.category)
            action = "kapatıldı"
        return f"{self.component.name} içindeki tüm {self.category.value} cihazları {action}."

    def undo(self) -> str:
        self.component.restore_states(self._previous_states)
        return f"{self.component.name} ({self.category.value}) işlemi geri alındı."

    def description(self) -> str:
        action = "aç" if self.turn_on else "kapat"
        return f"{self.component.name} -> {self.category.value} {action}"


class SetBrightnessCommand(Command):
    """ConcreteCommand: Lamba parlaklığını ayarlar ve eski parlaklığı saklar."""

    def __init__(self, lamp: SmartLamp, brightness: int) -> None:
        self.lamp: SmartLamp = lamp
        self.brightness: int = brightness
        self._previous_brightness: int = lamp.get_brightness()
        self._previous_is_on: bool = lamp.is_on()

    def execute(self) -> str:
        self._previous_brightness = self.lamp.get_brightness()
        self._previous_is_on = self.lamp.is_on()
        self.lamp.set_brightness(self.brightness)
        return f"{self.lamp.name} parlaklığı %{self.brightness} olarak ayarlandı."

    def undo(self) -> str:
        self.lamp.set_brightness(self._previous_brightness)
        if not self._previous_is_on:
            self.lamp.turn_off()
        return f"{self.lamp.name} parlaklığı önceki değerine (%{self._previous_brightness}) döndürüldü."

    def description(self) -> str:
        return f"{self.lamp.name} parlaklık -> %{self.brightness}"


class SetTemperatureCommand(Command):
    """ConcreteCommand: Termostat sıcaklığını ayarlar ve eski durumu saklar."""

    def __init__(self, thermostat: SmartThermostat, temperature: float) -> None:
        self.thermostat: SmartThermostat = thermostat
        self.temperature: float = temperature
        self._previous_temperature: float = thermostat.get_temperature()
        self._previous_is_on: bool = thermostat.is_on()

    def execute(self) -> str:
        self._previous_temperature = self.thermostat.get_temperature()
        self._previous_is_on = self.thermostat.is_on()
        self.thermostat.set_temperature(self.temperature)
        return f"{self.thermostat.name} sıcaklığı {self.temperature:.1f} °C yapıldı."

    def undo(self) -> str:
        self.thermostat.set_temperature(self._previous_temperature)
        if not self._previous_is_on:
            self.thermostat.turn_off()
        return (
            f"{self.thermostat.name} sıcaklığı önceki değerine "
            f"({self._previous_temperature:.1f} °C) döndürüldü."
        )

    def description(self) -> str:
        return f"{self.thermostat.name} sıcaklık -> {self.temperature:.1f} °C"


class SetSecurityModeCommand(Command):
    """ConcreteCommand: Güvenlik sisteminin modunu değiştirir ve eski moda dönebilir."""

    def __init__(
        self,
        security: SecuritySystem,
        target_mode: SecurityMode,
        pin: str | None = None,
    ) -> None:
        self.security: SecuritySystem = security
        self.target_mode: SecurityMode = target_mode
        self._pin: str | None = pin
        self._previous_mode: SecurityMode | None = None
        self._mode_changed: bool = False

    @property
    def pin(self) -> str:
        return HomeSystemConfig.get_instance().default_pin if self._pin is None else self._pin

    def _apply_mode(self, mode: SecurityMode) -> str:
        if mode == SecurityMode.DISARMED:
            return self.security.disarm(self.pin)
        if mode == SecurityMode.ARMED_HOME:
            return self.security.arm_home()
        if mode == SecurityMode.ARMED_AWAY:
            return self.security.arm_away()
        return "Alarm moduna doğrudan geçiş yapılamaz."

    def execute(self) -> str:
        self._previous_mode = self.security.get_mode()
        result = self._apply_mode(self.target_mode)
        self._mode_changed = self.security.get_mode() == self.target_mode
        return result

    def undo(self) -> str:
        if self._previous_mode is None or not self._mode_changed:
            return "Geri alınacak bir güvenlik modu değişikliği yok."
        if (
            self.security.get_mode() == SecurityMode.ALARM
            and self._previous_mode != SecurityMode.DISARMED
        ):
            return "Sistem Alarm durumunda olduğu için önceki moda geri dönülemedi."
        return self._apply_mode(self._previous_mode)

    def description(self) -> str:
        return f"Güvenlik modu -> {self.target_mode.value}"


class MacroCommand(Command):
    """ConcreteCommand: Birden fazla komutu tek senaryo hâlinde çalıştırır."""

    def __init__(self, name: str, commands: Sequence[Command]) -> None:
        self.name: str = name
        self.commands: list[Command] = list(commands)

    def execute(self) -> str:
        results = [command.execute() for command in self.commands]
        summary = "\n  - ".join(results)
        return f"Senaryo '{self.name}' çalıştırıldı:\n  - {summary}"

    def undo(self) -> str:
        results = [command.undo() for command in reversed(self.commands)]
        summary = "\n  - ".join(results)
        return f"Senaryo '{self.name}' geri alındı:\n  - {summary}"

    def description(self) -> str:
        return f"Senaryo: {self.name}"


class ControlPanel:
    """Invoker: Komutları çalıştırır, senaryoları tutar ve geri alma geçmişini yönetir."""

    def __init__(self) -> None:
        self._history: list[Command] = []
        self._scenarios: dict[str, Command] = {}

    @property
    def _config(self) -> HomeSystemConfig:
        return HomeSystemConfig.get_instance()

    def register_scenario(self, name: str, command: Command) -> None:
        self._scenarios[name] = command

    def run_command(self, command: Command) -> str:
        result = command.execute()
        self._history.append(command)
        self._config.log_event("Kontrol Paneli", f"Çalıştırıldı: {command.description()}")
        return result

    def run_scenario(self, name: str) -> str:
        return self.run_command(self.get_scenario(name))

    def get_scenario(self, name: str) -> Command:
        if name not in self._scenarios:
            raise KeyError(f"Kayıtlı senaryo bulunamadı: {name}")
        return self._scenarios[name]

    def undo_last(self) -> str:
        if not self._history:
            return "Geri alınacak komut bulunamadı."
        last_command = self._history.pop()
        result = last_command.undo()
        self._config.log_event("Kontrol Paneli", f"Geri alındı: {last_command.description()}")
        return result

    def get_history(self) -> list[str]:
        return [command.description() for command in self._history]

    def list_scenarios(self) -> list[str]:
        return list(self._scenarios.keys())
