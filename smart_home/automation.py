"""Sensör olaylarına bağlı otomatik komut çalıştıran otomasyon motoru."""

from __future__ import annotations

from smart_home.commands import Command, ControlPanel
from smart_home.config import HomeSystemConfig
from smart_home.observer import EventType, SensorEvent, SensorObserver


class AutomationRule:
    """Belirli bir sensör olayı geldiğinde çalışacak kural tanımı."""

    def __init__(
        self,
        name: str,
        event_type: EventType,
        command: Command,
        room_name: str | None = None,
        enabled: bool = True,
    ) -> None:
        self.name: str = name
        self.event_type: EventType = event_type
        self.command: Command = command
        self.room_name: str | None = room_name
        self.enabled: bool = enabled

    def matches(self, event: SensorEvent) -> bool:
        if not self.enabled:
            return False
        if self.event_type != event.event_type:
            return False
        if self.room_name is not None and self.room_name != event.room_name:
            return False
        return True


class AutomationEngine(SensorObserver):
    """ConcreteObserver: Sensör olaylarına tepki olarak komutları çalıştırır."""

    def __init__(self, control_panel: ControlPanel) -> None:
        self.control_panel: ControlPanel = control_panel
        self._rules: list[AutomationRule] = []
        self.execution_log: list[str] = []

    @property
    def _config(self) -> HomeSystemConfig:
        return HomeSystemConfig.get_instance()

    def add_rule(self, rule: AutomationRule) -> None:
        self._rules.append(rule)

    def remove_rule(self, rule_name: str) -> None:
        self._rules = [rule for rule in self._rules if rule.name != rule_name]

    def get_rules(self) -> list[AutomationRule]:
        return list(self._rules)

    def update(self, event: SensorEvent) -> None:
        for rule in self._rules:
            if rule.matches(event):
                result = self.control_panel.run_command(rule.command)
                entry = f"[{event.timestamp}] Kural '{rule.name}' tetiklendi -> {result}"
                self.execution_log.append(entry)
                self._config.log_event("Otomasyon", f"Kural '{rule.name}' tetiklendi")
