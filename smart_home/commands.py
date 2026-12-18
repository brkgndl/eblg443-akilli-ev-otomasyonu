"""Command tasarim kalibi, makro senaryolar, kontrol paneli ve zamanlayici."""

from abc import ABC, abstractmethod

from smart_home.config import HomeSystemConfig
from smart_home.security import SecurityMode


class Command(ABC):
    """Command kalibindaki soyut komut (Command) arayuzu."""

    @abstractmethod
    def execute(self):
        pass

    @abstractmethod
    def undo(self):
        pass

    @abstractmethod
    def description(self):
        pass


class TurnOnCommand(Command):
    """ConcreteCommand: Bir cihazi veya bilesen grubunu acar."""

    def __init__(self, component):
        self.component = component
        self._previous_states = {}

    def execute(self):
        self._previous_states = self.component.snapshot_states()
        self.component.turn_on()
        return f"{self.component.name} acildi."

    def undo(self):
        self.component.restore_states(self._previous_states)
        return f"{self.component.name} acma islemi geri alindi."

    def description(self):
        return f"{self.component.name} ac"


class TurnOffCommand(Command):
    """ConcreteCommand: Bir cihazi veya bilesen grubunu kapatir."""

    def __init__(self, component):
        self.component = component
        self._previous_states = {}

    def execute(self):
        self._previous_states = self.component.snapshot_states()
        self.component.turn_off()
        return f"{self.component.name} kapatildi."

    def undo(self):
        self.component.restore_states(self._previous_states)
        return f"{self.component.name} kapatma islemi geri alindi."

    def description(self):
        return f"{self.component.name} kapat"


class CategoryPowerCommand(Command):
    """ConcreteCommand: Bir alanda yalnizca secili kategorideki cihazlari acar/kapatir."""

    def __init__(self, component, category, turn_on):
        self.component = component
        self.category = category
        self.turn_on = turn_on
        self._previous_states = {}

    def execute(self):
        self._previous_states = self.component.snapshot_states()
        if self.turn_on:
            self.component.turn_on_by_category(self.category)
            action = "acildi"
        else:
            self.component.turn_off_by_category(self.category)
            action = "kapatildi"
        return f"{self.component.name} icindeki tum {self.category.value} cihazlari {action}."

    def undo(self):
        self.component.restore_states(self._previous_states)
        return f"{self.component.name} ({self.category.value}) islemi geri alindi."

    def description(self):
        action = "ac" if self.turn_on else "kapat"
        return f"{self.component.name} -> {self.category.value} {action}"


class SetBrightnessCommand(Command):
    """ConcreteCommand: Lamba parlakligini ayarlar ve eski parlakligi saklar."""

    def __init__(self, lamp, brightness):
        self.lamp = lamp
        self.brightness = brightness
        self._previous_brightness = lamp.get_brightness()
        self._previous_is_on = lamp.is_on()

    def execute(self):
        self._previous_brightness = self.lamp.get_brightness()
        self._previous_is_on = self.lamp.is_on()
        self.lamp.set_brightness(self.brightness)
        return f"{self.lamp.name} parlakligi %{self.brightness} olarak ayarlandi."

    def undo(self):
        self.lamp.set_brightness(self._previous_brightness)
        if not self._previous_is_on:
            self.lamp.turn_off()
        return f"{self.lamp.name} parlakligi onceki degerine (%{self._previous_brightness}) donduruldu."

    def description(self):
        return f"{self.lamp.name} parlaklik -> %{self.brightness}"


class SetTemperatureCommand(Command):
    """ConcreteCommand: Termostat sicakligini ayarlar ve eski durumu saklar."""

    def __init__(self, thermostat, temperature):
        self.thermostat = thermostat
        self.temperature = temperature
        self._previous_temperature = thermostat.get_temperature()
        self._previous_is_on = thermostat.is_on()

    def execute(self):
        self._previous_temperature = self.thermostat.get_temperature()
        self._previous_is_on = self.thermostat.is_on()
        self.thermostat.set_temperature(self.temperature)
        return f"{self.thermostat.name} sicakligi {self.temperature:.1f} C yapildi."

    def undo(self):
        self.thermostat.set_temperature(self._previous_temperature)
        if not self._previous_is_on:
            self.thermostat.turn_off()
        return (
            f"{self.thermostat.name} sicakligi onceki degerine "
            f"({self._previous_temperature:.1f} C) donduruldu."
        )

    def description(self):
        return f"{self.thermostat.name} sicaklik -> {self.temperature:.1f} C"


class SetSecurityModeCommand(Command):
    """ConcreteCommand: Guvenlik sisteminin modunu degistirir ve eski moda donebilir."""

    def __init__(self, security, target_mode, pin=None):
        self.security = security
        self.target_mode = target_mode
        self._pin = pin
        self._previous_mode = None
        self._mode_changed = False

    @property
    def pin(self):
        return HomeSystemConfig.get_instance().default_pin if self._pin is None else self._pin

    def _apply_mode(self, mode):
        if mode == SecurityMode.DISARMED:
            return self.security.disarm(self.pin)
        if mode == SecurityMode.ARMED_HOME:
            return self.security.arm_home()
        if mode == SecurityMode.ARMED_AWAY:
            return self.security.arm_away()
        return "Alarm moduna dogrudan gecis yapilamaz."

    def execute(self):
        self._previous_mode = self.security.get_mode()
        result = self._apply_mode(self.target_mode)
        self._mode_changed = self.security.get_mode() == self.target_mode
        return result

    def undo(self):
        if self._previous_mode is None or not self._mode_changed:
            return "Geri alinacak bir guvenlik modu degisikligi yok."
        if (
            self.security.get_mode() == SecurityMode.ALARM
            and self._previous_mode != SecurityMode.DISARMED
        ):
            return "Sistem Alarm durumunda oldugu icin onceki moda geri donulemedi."
        return self._apply_mode(self._previous_mode)

    def description(self):
        return f"Guvenlik modu -> {self.target_mode.value}"


class MacroCommand(Command):
    """ConcreteCommand: Birden fazla komutu tek senaryo halinde calistirir."""

    def __init__(self, name, commands):
        self.name = name
        self.commands = list(commands)

    def execute(self):
        results = [command.execute() for command in self.commands]
        summary = "\n  - ".join(results)
        return f"Senaryo '{self.name}' calistirildi:\n  - {summary}"

    def undo(self):
        results = [command.undo() for command in reversed(self.commands)]
        summary = "\n  - ".join(results)
        return f"Senaryo '{self.name}' geri alindi:\n  - {summary}"

    def description(self):
        return f"Senaryo: {self.name}"


class ControlPanel:
    """Invoker: Komutlari calistirir, senaryolari tutar ve geri alma gecmisini yonetir."""

    def __init__(self):
        self._history = []
        self._scenarios = {}

    @property
    def _config(self):
        return HomeSystemConfig.get_instance()

    def register_scenario(self, name, command):
        self._scenarios[name] = command

    def run_command(self, command):
        result = command.execute()
        self._history.append(command)
        self._config.log_event("Kontrol Paneli", f"Calistirildi: {command.description()}")
        return result

    def run_scenario(self, name):
        return self.run_command(self.get_scenario(name))

    def get_scenario(self, name):
        if name not in self._scenarios:
            raise KeyError(f"Kayitli senaryo bulunamadi: {name}")
        return self._scenarios[name]

    def undo_last(self):
        if not self._history:
            return "Geri alinacak komut bulunamadi."
        last_command = self._history.pop()
        result = last_command.undo()
        self._config.log_event("Kontrol Paneli", f"Geri alindi: {last_command.description()}")
        return result

    def get_history(self):
        return [command.description() for command in self._history]

    def list_scenarios(self):
        return list(self._scenarios.keys())


class ScheduledTask:
    """Belirli bir simulasyon saatine zamanlanmis komut kaydi."""

    def __init__(self, hour, minute, command):
        self.hour = hour
        self.minute = minute
        self.command = command
        self.executed = False
        self.time_str = f"{hour:02d}:{minute:02d}"
        self.total_minutes = hour * 60 + minute


class CommandScheduler:
    """Invoker: Zamanlanmis komutlari simulasyon saati ilerledikce calistirir."""

    def __init__(self, control_panel, start_time="08:00"):
        self.control_panel = control_panel
        self.current_hour, self.current_minute = self._parse_time(start_time)
        self._tasks = []

    def _parse_time(self, time_str):
        parts = time_str.strip().split(":")
        if len(parts) != 2:
            raise ValueError("Saat formati 'SS:DD' seklinde olmalidir (ornek: 22:30).")
        hour, minute = int(parts[0]), int(parts[1])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError("Saat 00-23, dakika 00-59 araliginda olmalidir.")
        return hour, minute

    def get_current_time(self):
        return f"{self.current_hour:02d}:{self.current_minute:02d}"

    def schedule(self, time_str, command):
        hour, minute = self._parse_time(time_str)
        task = ScheduledTask(hour, minute, command)
        self._tasks.append(task)
        return task

    def advance_to(self, time_str):
        target_hour, target_minute = self._parse_time(time_str)
        current_total = self.current_hour * 60 + self.current_minute
        target_total = target_hour * 60 + target_minute
        if target_total < current_total:
            raise ValueError("Hedef saat mevcut simulasyon saatinden once olamaz.")
        self.current_hour, self.current_minute = target_hour, target_minute

        due_tasks = [
            task
            for task in self._tasks
            if not task.executed and task.total_minutes <= target_total
        ]
        due_tasks.sort(key=lambda t: t.total_minutes)
        outputs = []
        for task in due_tasks:
            task.executed = True
            output = self.control_panel.run_command(task.command)
            outputs.append(f"[{task.time_str}] {output}")
        return outputs

    def get_pending_tasks(self):
        pending = [task for task in self._tasks if not task.executed]
        pending.sort(key=lambda t: t.total_minutes)
        return pending
