"""Singleton tasarım kalıbı ile merkezi sistem yapılandırması ve denetim günlüğü."""

from __future__ import annotations

from datetime import datetime
import math
import threading


class HomeSystemConfig:
    """Singleton: Tüm akıllı ev alt sistemlerinin paylaştığı tekil yapılandırma ve günlük yöneticisi."""

    _instance: HomeSystemConfig | None = None
    _lock: threading.Lock = threading.Lock()

    def __new__(cls) -> HomeSystemConfig:
        instance = cls._instance
        if instance is None:
            with cls._lock:
                instance = cls._instance
                if instance is None:
                    instance = super().__new__(cls)
                    instance._default_pin = "1234"
                    instance._kwh_unit_price = 2.60
                    instance._max_power_warning_watt = 200.0
                    instance._audit_log = []
                    instance._log_lock = threading.Lock()
                    # Önce başlangıç ayarları kurulur, ardından tekil örnek atanır.
                    cls._instance = instance
        return instance

    def __init__(self) -> None:
        # Kurulum __new__ içinde bir kez yapılır.
        pass

    @classmethod
    def get_instance(cls) -> HomeSystemConfig:
        """Tekil HomeSystemConfig örneğini döndürür."""
        return cls()

    @classmethod
    def reset_instance(cls) -> None:
        """Test izolasyonu için tekil örneği sıfırlar."""
        with cls._lock:
            cls._instance = None

    @property
    def default_pin(self) -> str:
        """Güvenlik sistemi için varsayılan PIN kodunu döndürür."""
        return self._default_pin

    def set_default_pin(self, pin: str) -> None:
        """Varsayılan güvenlik PIN kodunu günceller."""
        cleaned = pin.strip()
        if len(cleaned) < 4:
            raise ValueError("PIN kodu en az 4 karakter olmalıdır.")
        self._default_pin = cleaned

    @property
    def kwh_unit_price(self) -> float:
        """Elektrik kWh birim fiyatını (TL) döndürür."""
        return self._kwh_unit_price

    def set_kwh_unit_price(self, price: float) -> None:
        """Elektrik kWh birim fiyatını günceller."""
        if isinstance(price, bool) or not math.isfinite(price) or price <= 0:
            raise ValueError("kWh birim fiyatı sıfırdan büyük geçerli bir sayı olmalıdır.")
        rounded = round(float(price), 4)
        if rounded <= 0:
            raise ValueError("kWh birim fiyatı sıfırdan büyük geçerli bir sayı olmalıdır.")
        self._kwh_unit_price = rounded

    @property
    def max_power_warning_watt(self) -> float:
        """Anlık güç uyarı eşiğini (Watt) döndürür."""
        return self._max_power_warning_watt

    def set_max_power_warning_watt(self, watts: float) -> None:
        """Maksimum güç uyarı eşiğini (Watt) günceller."""
        if isinstance(watts, bool) or not math.isfinite(watts) or watts <= 0:
            raise ValueError("Güç uyarı eşiği sıfırdan büyük geçerli bir sayı olmalıdır.")
        rounded = round(float(watts), 2)
        if rounded <= 0:
            raise ValueError("Güç uyarı eşiği sıfırdan büyük geçerli bir sayı olmalıdır.")
        self._max_power_warning_watt = rounded

    def estimate_hourly_cost(self, watts: float) -> float:
        """Verilen anlık Watt tüketimi için tahmini saatlik elektrik maliyetini (TL) hesaplar."""
        if isinstance(watts, bool) or not math.isfinite(watts) or watts < 0:
            raise ValueError("Güç tüketimi negatif olmayan geçerli bir sayı olmalıdır.")
        return round((watts / 1000.0) * self._kwh_unit_price, 4)

    def is_power_over_threshold(self, watts: float) -> bool:
        """Anlık gücün tanımlı uyarı eşiğini aşıp aşmadığını kontrol eder."""
        if isinstance(watts, bool) or not math.isfinite(watts) or watts < 0:
            raise ValueError("Güç tüketimi negatif olmayan geçerli bir sayı olmalıdır.")
        return watts > self._max_power_warning_watt

    def log_event(self, source: str, message: str) -> str:
        """Merkezi denetim günlüğüne zaman damgalı kayıt ekler."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        entry = f"[{timestamp}] [{source}] {message}"
        with self._log_lock:
            self._audit_log.append(entry)
        return entry

    def get_audit_log(self) -> list[str]:
        """Merkezi denetim günlüğünün kopyasını döndürür."""
        with self._log_lock:
            return list(self._audit_log)

    def clear_audit_log(self) -> None:
        """Merkezi denetim günlüğünü temizler."""
        with self._log_lock:
            self._audit_log.clear()
