"""Adapter tasarım kalıbı ile üçüncü parti eski tip cihaz entegrasyonu."""

from __future__ import annotations

from smart_home.base_devices import SmartThermostat
from smart_home.components import SmartComponent


class LegacyAirConditioner:
    """Adaptee: Mevcut SmartComponent arayüzüyle uyumsuz üçüncü parti klima."""

    def __init__(
        self,
        model_name: str = "Arçelik IR-9000",
        initial_celsius: int = 22,
    ) -> None:
        self.model_name: str = model_name
        self._min_celsius: int = 16
        self._max_celsius: int = 30
        self._standby_watts: float = 2.5
        self._running: bool = False
        if not self._min_celsius <= initial_celsius <= self._max_celsius:
            raise ValueError(
                f"Klima sıcaklığı {self._min_celsius} ile {self._max_celsius} °C arasında olmalıdır."
            )
        self._celsius: int = int(initial_celsius)

    def power_up(self) -> None:
        """Eski tip klimayı çalıştırır."""
        self._running = True

    def power_down(self) -> None:
        """Eski tip klimayı kapatır."""
        self._running = False

    def is_running(self) -> bool:
        """Klimanın çalışır durumda olup olmadığını döndürür."""
        return self._running

    def set_celsius(self, degree: int) -> None:
        """Hedef sıcaklığı tam sayı derece olarak ayarlar ve klimayı açar."""
        if not self._min_celsius <= degree <= self._max_celsius:
            raise ValueError(
                f"Klima sıcaklığı {self._min_celsius} ile {self._max_celsius} °C arasında olmalıdır."
            )
        self._celsius = int(degree)
        self._running = True

    def get_celsius(self) -> int:
        """Mevcut hedef sıcaklığı tam sayı derece cinsinden döndürür."""
        return self._celsius

    def read_watts(self) -> float:
        """Klimanın anlık güç tüketimini watt cinsinden hesaplar."""
        if not self._running:
            return self._standby_watts
        load_watts = 150.0 + abs(self._celsius - 22) * 35.0
        return round(self._standby_watts + load_watts, 2)

    def get_device_info(self) -> str:
        """Cihaz model ve çalışma özetini döndürür."""
        durum = "ÇALIŞIYOR" if self._running else "KAPALI"
        return f"{self.model_name} ({durum}, {self._celsius} °C)"


class LegacyACAdapter(SmartThermostat):
    """Adapter: LegacyAirConditioner nesnesini SmartThermostat arayüzüne uyarlar."""

    def __init__(
        self,
        name: str,
        room_name: str,
        legacy_ac: LegacyAirConditioner,
    ) -> None:
        super().__init__(
            name=name,
            room_name=room_name,
            brand="Legacy Klima",
            protocol="Kızılötesi (IR Köprü)",
            min_temp=16.0,
            max_temp=30.0,
            default_temp=float(legacy_ac.get_celsius()),
        )
        self._legacy_ac: LegacyAirConditioner = legacy_ac
        self._is_on = legacy_ac.is_running()

    def get_adaptee(self) -> LegacyAirConditioner:
        """Adaptörün sardığı özgün üçüncü parti klima nesnesini döndürür."""
        return self._legacy_ac

    def turn_on(self) -> None:
        self._legacy_ac.power_up()
        self._is_on = True

    def turn_off(self) -> None:
        self._legacy_ac.power_down()
        self._is_on = False

    def is_on(self) -> bool:
        return self._legacy_ac.is_running()

    def set_temperature(self, temp: float) -> None:
        if not self.min_temp <= temp <= self.max_temp:
            raise ValueError(
                f"Sıcaklık {self.min_temp:.0f} ile {self.max_temp:.0f} °C arasında olmalıdır."
            )
        rounded_degree = int(round(temp))
        self._legacy_ac.set_celsius(rounded_degree)
        self._temperature = float(rounded_degree)
        self._is_on = True

    def get_temperature(self) -> float:
        return float(self._legacy_ac.get_celsius())

    def get_power_consumption(self) -> float:
        return self._legacy_ac.read_watts()

    def snapshot_states(self) -> dict[SmartComponent, bool]:
        return {self: self.is_on()}

    def restore_states(self, states: dict[SmartComponent, bool]) -> None:
        if self in states:
            if states[self]:
                self.turn_on()
            else:
                self.turn_off()

    def get_status(self, indent: int = 0) -> str:
        prefix = " " * indent
        durum = "AÇIK" if self.is_on() else "KAPALI"
        return (
            f"{prefix}- [Termostat (Adaptör) | {self.brand} | {self.protocol}] "
            f"{self.name} ({self._legacy_ac.model_name}): "
            f"{durum} | Hedef: {self.get_temperature():.1f} °C | "
            f"Güç: {self.get_power_consumption():.2f} W"
        )
