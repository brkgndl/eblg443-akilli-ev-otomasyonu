# Akilli Ev Otomasyon Sistemi

**Ders:** EBLG443 Tasarim Kaliplari - Donem Projesi  
**Ogrenci:** Sefa Burak Gundal - 20232013030  
**Dil:** Python 3 (ek kutuphane bagimliligi yoktur)

---

## 1. Problem Tanimi ve Kapsam

Bu proje, farkli markalara (`Philips Hue`, `Xiaomi`) ait akilli lamba, termostat, hareket sensoru ve kapi sensorlerinin tek bir merkezden yonetildigi konsol tabanli bir akilli ev simulasyonudur.

Sistemde ev `Ev -> Kat -> Oda -> Cihaz` hiyerarsisinde modellenmistir. Kullanici tek bir cihazi kontrol edebilecegi gibi sadece bir odadaki ya da tum evdeki lambalari kapatabilir, `"Eve Gelis"` ve `"Gece Modu"` gibi cok adimli senaryolari calistirip geri alabilir (`undo`) ve sensor tetiklemelerine bagli guvenlik ile otomasyon tepkilerini gozlemleyebilir. Ayrica `"Gece Modu"` senaryosu 23:00'e zamanlidir ve simulasyon saati ileri alindiginda otomatik calisir (`CommandScheduler` ile kod uzerinden yeni gorevler de zamanlanabilir).

Tum tasarim kaliplari dis kutuphane veya hazir cati kullanilmadan `abc.ABC` soyut siniflariyla sifirdan yazilmistir.

---

## 2. Kullanilan GoF Tasarim Kaliplari

| Kalip | Grup | Cozdugu Problem | Katilimci Roller | Kod Konumu |
| :--- | :--- | :--- | :--- | :--- |
| **Abstract Factory** | Yaratimsal | Hue (Zigbee) ve Xiaomi (Wi-Fi) urun ailelerini uyumlu ve karismadan uretme | `SmartDeviceFactory`, `PhilipsHueFactory`, `XiaomiFactory`, `SmartLamp`, `SmartThermostat`, `SmartSensor` | [factories.py](smart_home/factories.py), [devices.py](smart_home/devices.py) |
| **Composite** | Yapisal | Tekil cihazlar ile oda/kat/ev gruplarini ayni arayuzle yonetme ve guc toplama | `SmartComponent`, `DeviceGroup`, `Room`, `Floor`, `House`, `SmartDevice` | [components.py](smart_home/components.py), [devices.py](smart_home/devices.py) |
| **Command** | Davranissal | Cihaz/alan islemlerini nesneye cevirme, makro senaryo, zamanlama ve `undo` | `Command`, `TurnOnCommand`, `TurnOffCommand`, `CategoryPowerCommand`, `MacroCommand`, `ControlPanel`, `CommandScheduler` | [commands.py](smart_home/commands.py) |
| **Observer** | Davranissal | Sensor tetiklendiginde dinleyicilere gevsek bagli bildirim iletme | `SensorSubject`, `SensorObserver`, `SmartSensor`, `NotificationService`, `SecuritySystem`, `AutomationEngine` | [observer.py](smart_home/observer.py), [devices.py](smart_home/devices.py), [automation.py](smart_home/automation.py) |
| **State** | Davranissal | Guvenlik modlarina (`Devre Disi`, `Evde`, `Disarida`, `Alarm`) gore degisen davranis ve gecis kurallari | `SecuritySystem`, `SecurityState`, `DisarmedState`, `ArmedHomeState`, `ArmedAwayState`, `AlarmState` | [security.py](smart_home/security.py) |

---

## 3. Proje Klasor Yapisi

```text
.
├── main.py                        # Etkilesimli konsol menusu ve --demo akisi
├── smart_home/
│   ├── __init__.py
│   ├── observer.py                # Observer kalibi arayuzleri ve NotificationService
│   ├── components.py              # Composite kalibi (SmartComponent, House, Floor, Room)
│   ├── devices.py                 # Soyut urunler ve Hue / Xiaomi somut cihazlari
│   ├── factories.py               # Abstract Factory (PhilipsHueFactory, XiaomiFactory)
│   ├── security.py                # State kalibi (4 guvenlik modu ve gecis kurallari)
│   ├── commands.py                # Command, MacroCommand, ControlPanel, CommandScheduler
│   └── automation.py              # Sensor olaylarini komutlara baglayan AutomationEngine
├── tests/
│   ├── __init__.py
│   ├── test_abstract_factory.py
│   ├── test_composite.py
│   ├── test_command.py
│   ├── test_observer.py
│   ├── test_state.py
│   └── test_integration.py
└── docs/
    ├── diagrams/                  # 5 GoF kalibina ait UML sinif diyagramlari (PNG)
    ├── DESIGN_PATTERNS.md         # Kalip rolleri ve mimari aciklamalar
    ├── INSTALLATION.md            # Kurulum ve calistirma kilavuzu
    └── TEST_DOCUMENT.md           # Test senaryolari ve dogrulama sonuclari
```

---

## 4. Hizli Baslangic

Proje yalnizca Python 3 standart kutuphanelerini kullanir; ek paket kurulumu gerektirmez.

```bash
# Etkilesimli konsol simulasyonunu baslatmak icin:
python3 main.py

# Bes tasarim kalibini bastan sona gosteren otomatik demo icin:
python3 main.py --demo

# Tum birim ve entegrasyon testlerini calistirmak icin:
python3 -m unittest discover -s tests -v
```

---

## 5. Dokumantasyon

- Tasarim kaliplari, katilimci rolleri ve sinif diyagramlari: [docs/DESIGN_PATTERNS.md](docs/DESIGN_PATTERNS.md)
- Kurulum ve calistirma kilavuzu: [docs/INSTALLATION.md](docs/INSTALLATION.md)
- Test senaryolari ve sonuclari: [docs/TEST_DOCUMENT.md](docs/TEST_DOCUMENT.md)

---

## 6. Sonraki Gelistirme Asamalari

Ilk teslim kapsamindaki 5 GoF kalibi ve konsol simulasyonu tamamlanmistir. Sonraki asamalarda sisteme su ozelliklerin eklenmesi planlanmaktadir:

1. **Dogal Dil Asistani:** Siri/Alexa benzeri sekilde dogal dil komutlarini mevcut komut yapisina cevirerek cihazlari kontrol edebilen yapay zeka modulu.
2. **Interaktif Gorsel Simulasyon Ekrani:** Ev kat planini, oda cihaz durumlarini, guvenlik modlarini ve sensor olaylarini gorsel olarak takip etmeye yarayan arayuz.
