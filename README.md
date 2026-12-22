# Akıllı Ev Otomasyon Sistemi

**Ders:** EBLG443 Tasarım Kalıpları - Dönem Projesi  
**Öğrenci:** Sefa Burak Gündal - 20232013030  
**Dil:** Python 3 (ek kütüphane bağımlılığı yoktur)

---

## 1. Problem Tanımı ve Kapsam

Bu proje; farklı markalara (`Philips Hue`, `Xiaomi`) ait akıllı lamba, termostat, hareket sensörü ve kapı sensörleri ile üçüncü parti kızılötesi eski tip bir klimanın tek merkezden yönetildiği konsol tabanlı bir akıllı ev simülasyonudur.

Sistemde ev `Ev -> Kat -> Oda -> Cihaz` hiyerarşisinde modellenmiştir. Kullanıcı tek bir cihazı kontrol edebileceği gibi yalnızca bir odadaki veya tüm evdeki belirli kategorideki cihazları (ör. lambalar) kapatabilir, `"Eve Geliş"` ve `"Gece Modu"` gibi çok adımlı senaryoları çalıştırıp geri alabilir (`undo`), sensör tetiklemelerine bağlı güvenlik ile otomasyon tepkilerini izleyebilir ve merkezi sistem yapılandırması üzerinden anlık güç eşiği uyarısı ile denetim kayıtlarını takip edebilir. `"Gece Modu"` senaryosu 23:00'e zamanlıdır ve simülasyon saati ileri alındığında otomatik çalışır (`CommandScheduler` ile kod üzerinden yeni görevler de zamanlanabilir).

Tüm tasarım kalıpları dış kütüphane veya hazır çatı kullanılmadan Python `abc.ABC` soyut sınıfları ve açık tip ipuçlarıyla (`type hints`) sıfırdan yazılmıştır.

---

## 2. Kullanılan GoF Tasarım Kalıpları

| Kalıp | Grup | Çözdüğü Problem | Katılımcı Roller | Kod Konumu |
| :--- | :--- | :--- | :--- | :--- |
| **Abstract Factory** | Yaratımsal | Hue (Zigbee) ve Xiaomi (Wi-Fi) ürün ailelerini uyumlu ve karışmadan üretme | `SmartDeviceFactory`, `PhilipsHueFactory`, `XiaomiFactory`, `SmartLamp`, `SmartThermostat`, `SmartSensor` | [factories.py](smart_home/factories.py), [base_devices.py](smart_home/base_devices.py), [hue_devices.py](smart_home/hue_devices.py), [xiaomi_devices.py](smart_home/xiaomi_devices.py) |
| **Singleton** | Yaratımsal | Tüm alt sistemlerin paylaştığı merkezi yapılandırma (PIN, kWh birim fiyatı, güç eşiği) ve denetim günlüğünü iş parçacığı güvenli tek örnekte toplama | `HomeSystemConfig` (`get_instance`, `_instance`, `_lock`) | [config.py](smart_home/config.py) |
| **Composite** | Yapısal | Tekil cihazlar ile oda/kat/ev gruplarını aynı arayüzle yönetme ve güç toplama | `SmartComponent`, `DeviceGroup`, `Room`, `Floor`, `House`, `SmartDevice` | [components.py](smart_home/components.py), [base_devices.py](smart_home/base_devices.py) |
| **Adapter** | Yapısal | Uyumsuz arayüzlü üçüncü parti eski tip klimayı kaynak koduna dokunmadan `SmartThermostat` arayüzüne uyarlama | `SmartThermostat` (Target), `LegacyACAdapter` (Adapter), `LegacyAirConditioner` (Adaptee) | [adapters.py](smart_home/adapters.py) |
| **Command** | Davranışsal | Cihaz/alan işlemlerini nesneye çevirme, makro senaryo, zamanlama ve `undo` | `Command`, `TurnOnCommand`, `TurnOffCommand`, `CategoryPowerCommand`, `MacroCommand`, `ControlPanel`, `CommandScheduler` | [commands.py](smart_home/commands.py), [scheduler.py](smart_home/scheduler.py) |
| **Observer** | Davranışsal | Sensör tetiklendiğinde dinleyicilere gevşek bağlı bildirim iletme | `SensorSubject`, `SensorObserver`, `SmartSensor`, `NotificationService`, `SecuritySystem`, `AutomationEngine` | [observer.py](smart_home/observer.py), [base_devices.py](smart_home/base_devices.py), [automation.py](smart_home/automation.py) |
| **State** | Davranışsal | Güvenlik modlarına (`Devre Dışı`, `Evde`, `Dışarıda`, `Alarm`) göre değişen davranış ve geçiş kuralları | `SecuritySystem`, `SecurityState`, `DisarmedState`, `ArmedHomeState`, `ArmedAwayState`, `AlarmState` | [security.py](smart_home/security.py) |

---

## 3. Proje Klasör Yapısı

```text
.
├── main.py                        # Etkileşimli konsol menüsü ve --demo akışı
├── smart_home/
│   ├── __init__.py
│   ├── observer.py                # Observer kalıbı arayüzleri ve NotificationService
│   ├── components.py              # Composite kalıbı (SmartComponent, House, Floor, Room)
│   ├── base_devices.py            # Soyut ürün ve yaprak sınıfları (SmartDevice, SmartLamp, SmartThermostat, SmartSensor)
│   ├── hue_devices.py             # Philips Hue somut ürün ailesi (Zigbee)
│   ├── xiaomi_devices.py          # Xiaomi MiHome somut ürün ailesi (Wi-Fi)
│   ├── factories.py               # Abstract Factory (PhilipsHueFactory, XiaomiFactory)
│   ├── adapters.py                # Adapter kalıbı (LegacyAirConditioner, LegacyACAdapter)
│   ├── config.py                  # Singleton kalıbı (HomeSystemConfig merkezi ayar ve günlük)
│   ├── security.py                # State kalıbı (4 güvenlik modu ve geçiş kuralları)
│   ├── commands.py                # Command, somut komutlar, MacroCommand ve ControlPanel
│   ├── scheduler.py               # Simülasyon saati ve CommandScheduler
│   └── automation.py              # Sensör olaylarını komutlara bağlayan AutomationEngine
├── tests/
│   ├── __init__.py
│   ├── test_abstract_factory.py
│   ├── test_singleton.py
│   ├── test_composite.py
│   ├── test_adapter.py
│   ├── test_command.py
│   ├── test_observer.py
│   ├── test_state.py
│   └── test_integration.py
└── docs/
    ├── diagrams/                  # 7 GoF kalıbına ait UML sınıf diyagramları (PNG)
    ├── DESIGN_PATTERNS.md         # Kalıp rolleri ve mimari açıklamalar
    ├── INSTALLATION.md            # Kurulum ve çalıştırma kılavuzu
    └── TEST_DOCUMENT.md           # Test senaryoları ve doğrulama sonuçları
```

---

## 4. Hızlı Başlangıç

Proje yalnızca Python 3 standart kütüphanelerini kullanır; ek paket kurulumu gerektirmez.

```bash
# Etkileşimli konsol simülasyonunu başlatmak için:
python3 main.py

# Yedi tasarım kalıbını baştan sona gösteren otomatik demo için:
python3 main.py --demo

# Tüm birim ve entegrasyon testlerini çalıştırmak için:
python3 -m unittest discover -s tests -v
```

---

## 5. Dokümantasyon

- Tasarım kalıpları, katılımcı rolleri ve sınıf diyagramları: [docs/DESIGN_PATTERNS.md](docs/DESIGN_PATTERNS.md)
- Kurulum ve çalıştırma kılavuzu: [docs/INSTALLATION.md](docs/INSTALLATION.md)
- Test senaryoları ve sonuçları: [docs/TEST_DOCUMENT.md](docs/TEST_DOCUMENT.md)

---

## 6. Sonraki Geliştirme Aşamaları

Mevcut yedi GoF kalıbı ve konsol simülasyonu üzerine sonraki aşamalarda şu özelliklerin eklenmesi planlanmaktadır:

1. **Üst Düzey Sistem Cephesi ve Raporlama:** Alt sistemleri tek arayüz altında sadeleştiren yapı ve enerji/güvenlik raporu üretim iskeleti.
2. **Doğal Dil Asistanı ve Görsel Simülasyon:** Siri/Alexa benzeri doğal dil komutlarını mevcut komut yapısına çeviren modül ve etkileşimli simülasyon ekranı.
