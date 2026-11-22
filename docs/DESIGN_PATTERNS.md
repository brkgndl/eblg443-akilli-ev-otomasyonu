# Tasarim Kaliplari ve Mimari Ozeti

Bu dokumanda projede kullanilan bes GoF tasarim kalibinin hangi problemi cozdugu, katilimci sinif rolleri ve birbiriyle nasil baglandigi ozetlenmektedir. Tum soyut arayuzler Python `abc.ABC` ile yazilmistir.

---

## 1. Abstract Factory (Yaratimsal)

Sistemde `Philips Hue` (Zigbee / Hue Bridge) ve `Xiaomi` (Wi-Fi / MiHome Hub) olmak uzere iki farkli cihaz ekosistemi bulunur. Oda kurulum kodu somut marka siniflarini dogrudan bilmeden `SmartDeviceFactory` arayuzunu kullanir; boylece ayni odadaki lamba, termostat ve sensorlerin tek bir markaya ait ve uyumlu olarak uretilmesi saglanir, marka bazli `if/else` daginikligi olusmaz.

| Rol | Sinif / Fonksiyon | Dosya |
| :--- | :--- | :--- |
| AbstractFactory | `SmartDeviceFactory` | [factories.py](../smart_home/factories.py) |
| ConcreteFactory | `PhilipsHueFactory`, `XiaomiFactory` | [factories.py](../smart_home/factories.py) |
| AbstractProduct | `SmartLamp`, `SmartThermostat`, `SmartSensor` | [devices.py](../smart_home/devices.py) |
| ConcreteProduct | `HueLamp`, `HueThermostat`, `HueMotionSensor`, `HueDoorSensor`, `XiaomiLamp`, `XiaomiThermostat`, `XiaomiMotionSensor`, `XiaomiDoorSensor` | [devices.py](../smart_home/devices.py) |
| Client | `build_standard_room()` | [factories.py](../smart_home/factories.py) |

![Abstract Factory Sinif Diyagrami](diagrams/abstract_factory.png)

---

## 2. Composite (Yapisal)

Ev yapisi `Ev -> Kat -> Oda -> Cihaz` seklinde hiyerarsik bir agactir. Tekil cihazlar ile oda, kat ve ev gruplarinin ayni `SmartComponent` arayuzunu kullanmasi sayesinde kapatma, kategoriye gore filtreleme (or. sadece lambalari kapatma) ve toplam guc tuketimi (Watt) hesabi tip kontrolu yapilmadan alt bilesenlere iletilir.

| Rol | Sinif | Dosya |
| :--- | :--- | :--- |
| Component | `SmartComponent` | [components.py](../smart_home/components.py) |
| Composite | `DeviceGroup`, `House`, `Floor`, `Room` | [components.py](../smart_home/components.py) |
| Leaf | `SmartDevice`, `SmartLamp`, `SmartThermostat`, `SmartSensor` | [devices.py](../smart_home/devices.py) |

![Composite Sinif Diyagrami](diagrams/composite.png)

---

## 3. Command (Davranissal)

Acma, kapama, parlaklik/sicaklik ayari ve guvenlik modu degisimi gibi islemler `Command` nesnelerine donusturulmustur. Bu sayede `ControlPanel` cihazlarin ic detayina bagimli kalmadan `"Eve Gelis"` ve `"Gece Modu"` gibi cok adimli `MacroCommand` senaryolarini calistirabilir, `undo` gecmisi tutabilir ve `CommandScheduler` ile komutlari belirli simulasyon saatlerine zamanlayabilir.

| Rol | Sinif | Dosya |
| :--- | :--- | :--- |
| Command | `Command` | [commands.py](../smart_home/commands.py) |
| ConcreteCommand | `TurnOnCommand`, `TurnOffCommand`, `CategoryPowerCommand`, `SetBrightnessCommand`, `SetTemperatureCommand`, `SetSecurityModeCommand`, `MacroCommand` | [commands.py](../smart_home/commands.py) |
| Invoker | `ControlPanel`, `CommandScheduler` | [commands.py](../smart_home/commands.py) |
| Receiver | `SmartComponent`, `SmartLamp`, `SmartThermostat`, `SecuritySystem` | [components.py](../smart_home/components.py), [devices.py](../smart_home/devices.py), [security.py](../smart_home/security.py) |

![Command Sinif Diyagrami](diagrams/command.png)

---

## 4. Observer (Davranissal)

Hareket veya kapi sensoru tetiklendiginde bundan bildirim servisi, guvenlik sistemi ve otomasyon kurallari ayni anda haberdar olur. Sensor siniflari dinleyicileri dogrudan tanimaz; `attach`, `detach` ve `notify` metotlari uzerinden olay (`SensorEvent`) yayinlar. Boylece sensor koduna dokunmadan yeni dinleyiciler veya otomasyon kurallari eklenebilir.

| Rol | Sinif | Dosya |
| :--- | :--- | :--- |
| Subject | `SensorSubject` | [observer.py](../smart_home/observer.py) |
| ConcreteSubject | `SmartSensor` (ve alt siniflari) | [devices.py](../smart_home/devices.py) |
| Observer | `SensorObserver` | [observer.py](../smart_home/observer.py) |
| ConcreteObserver | `NotificationService`, `SecuritySystem`, `AutomationEngine` | [observer.py](../smart_home/observer.py), [security.py](../smart_home/security.py), [automation.py](../smart_home/automation.py) |

![Observer Sinif Diyagrami](diagrams/observer.png)

---

## 5. State (Davranissal)

Guvenlik sistemi `Devre Disi`, `Evde`, `Disarida` ve `Alarm` durumlarinda ayni sensor olayina farkli tepki verir (or. `Evde` modunda hareket normal sayilirken kapi acilmasi alarma gecer; `Alarm` modundayken dogru PIN girilmeden mod degistirilemez). Her moda ait davranis ve gecis kurallari ayri durum siniflarinda toplanarak `SecuritySystem` icindeki daginik kosul bloklari onlenmistir.

| Rol | Sinif | Dosya |
| :--- | :--- | :--- |
| Context | `SecuritySystem` | [security.py](../smart_home/security.py) |
| State | `SecurityState` | [security.py](../smart_home/security.py) |
| ConcreteState | `DisarmedState`, `ArmedHomeState`, `ArmedAwayState`, `AlarmState` | [security.py](../smart_home/security.py) |

![State Sinif Diyagrami](diagrams/state.png)

---

## 6. Kaliplarin Birlikte Calismasi

- **Abstract Factory**, marka ailelerine gore cihazlari uretir ve bunlar **Composite** (`House -> Floor -> Room -> Cihaz`) agacina eklenir.
- Agactaki sensorler tetiklendiginde **Observer** yapisi uzerinden `NotificationService`, `AutomationEngine` ve `SecuritySystem` nesnelerine haber verir.
- `SecuritySystem` gelen olayi aktif **State** nesnesine iletir ve gerekiyorsa `Alarm` durumuna gecer.
- `AutomationEngine` eslesen kural varsa, `ControlPanel` ve `CommandScheduler` ise kullanici veya zamanlayici istegiyle **Command** / `MacroCommand` nesnelerini **Composite** ve **SecuritySystem** uzerinde calistirir.
