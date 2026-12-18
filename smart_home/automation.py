"""Sensor olaylarina bagli otomatik komut calistiran otomasyon motoru."""

from smart_home.config import HomeSystemConfig
from smart_home.observer import SensorObserver


class AutomationRule:
    """Belirli bir sensor olayi geldiginde calisacak kural tanimi."""

    def __init__(self, name, event_type, command, room_name=None, enabled=True):
        self.name = name
        self.event_type = event_type
        self.command = command
        self.room_name = room_name
        self.enabled = enabled

    def matches(self, event):
        if not self.enabled:
            return False
        if self.event_type != event.event_type:
            return False
        if self.room_name is not None and self.room_name != event.room_name:
            return False
        return True


class AutomationEngine(SensorObserver):
    """ConcreteObserver: Sensor olaylarina tepki olarak komutlari calistirir."""

    def __init__(self, control_panel):
        self.control_panel = control_panel
        self._rules = []
        self.execution_log = []

    @property
    def _config(self):
        return HomeSystemConfig.get_instance()

    def add_rule(self, rule):
        self._rules.append(rule)

    def remove_rule(self, rule_name):
        self._rules = [rule for rule in self._rules if rule.name != rule_name]

    def get_rules(self):
        return list(self._rules)

    def update(self, event):
        for rule in self._rules:
            if rule.matches(event):
                result = self.control_panel.run_command(rule.command)
                entry = f"[{event.timestamp}] Kural '{rule.name}' tetiklendi -> {result}"
                self.execution_log.append(entry)
                self._config.log_event("Otomasyon", f"Kural '{rule.name}' tetiklendi")
