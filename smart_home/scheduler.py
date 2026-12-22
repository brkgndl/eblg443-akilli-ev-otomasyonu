"""Simülasyon saatine bağlı komut zamanlayıcı (Command Invoker)."""

from __future__ import annotations

from smart_home.commands import Command, ControlPanel


class ScheduledTask:
    """Belirli bir simülasyon saatine zamanlanmış komut kaydı."""

    def __init__(self, hour: int, minute: int, command: Command) -> None:
        self.hour: int = hour
        self.minute: int = minute
        self.command: Command = command
        self.executed: bool = False
        self.time_str: str = f"{hour:02d}:{minute:02d}"
        self.total_minutes: int = hour * 60 + minute


class CommandScheduler:
    """Invoker: Zamanlanmış komutları simülasyon saati ilerledikçe çalıştırır."""

    def __init__(self, control_panel: ControlPanel, start_time: str = "08:00") -> None:
        self.control_panel: ControlPanel = control_panel
        self.current_hour: int
        self.current_minute: int
        self.current_hour, self.current_minute = self._parse_time(start_time)
        self._tasks: list[ScheduledTask] = []

    def _parse_time(self, time_str: str) -> tuple[int, int]:
        parts = time_str.strip().split(":")
        if len(parts) != 2:
            raise ValueError("Saat formatı 'SS:DD' şeklinde olmalıdır (örnek: 22:30).")
        hour, minute = int(parts[0]), int(parts[1])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError("Saat 00-23, dakika 00-59 aralığında olmalıdır.")
        return hour, minute

    def get_current_time(self) -> str:
        return f"{self.current_hour:02d}:{self.current_minute:02d}"

    def schedule(self, time_str: str, command: Command) -> ScheduledTask:
        hour, minute = self._parse_time(time_str)
        task = ScheduledTask(hour, minute, command)
        self._tasks.append(task)
        return task

    def advance_to(self, time_str: str) -> list[str]:
        target_hour, target_minute = self._parse_time(time_str)
        current_total = self.current_hour * 60 + self.current_minute
        target_total = target_hour * 60 + target_minute
        if target_total < current_total:
            raise ValueError("Hedef saat mevcut simülasyon saatinden önce olamaz.")
        self.current_hour, self.current_minute = target_hour, target_minute

        due_tasks = [
            task
            for task in self._tasks
            if not task.executed and task.total_minutes <= target_total
        ]
        due_tasks.sort(key=lambda t: t.total_minutes)
        outputs: list[str] = []
        for task in due_tasks:
            task.executed = True
            output = self.control_panel.run_command(task.command)
            outputs.append(f"[{task.time_str}] {output}")
        return outputs

    def get_pending_tasks(self) -> list[ScheduledTask]:
        pending = [task for task in self._tasks if not task.executed]
        pending.sort(key=lambda t: t.total_minutes)
        return pending
