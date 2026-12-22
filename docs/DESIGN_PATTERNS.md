# Tasarım Kalıpları ve Mimari Özeti

Bu dokümanda projede kullanılan yedi GoF tasarım kalıbının hangi problemi çözdüğü, katılımcı sınıf rolleri ve birbiriyle nasıl bağlandığı özetlenmektedir. Tüm soyut arayüzler Python `abc.ABC` ile yazılmıştır.

---

## 1. Abstract Factory (Yaratımsal)

Sistemde `Philips Hue` (Zigbee / Hue Bridge) ve `Xiaomi` (Wi-Fi / MiHome Hub) olmak üzere iki farklı cihaz ekosistemi bulunur. Oda kurulum kodu somut marka sınıflarını doğrudan bilmeden `SmartDeviceFactory` arayüzünü kullanır; böylece aynı odadaki lamba, termostat ve sensörlerin tek bir markaya ait ve uyumlu olarak üretilmesi sağlanır, marka bazlı `if/else` dağınıklığı oluşmaz.

| Rol | Sınıf / Fonksiyon | Dosya |
| :--- | :--- | :--- |
| AbstractFactory | `SmartDeviceFactory` | [factories.py](../smart_home/factories.py) |
| ConcreteFactory | `PhilipsHueFactory`, `XiaomiFactory` | [factories.py](../smart_home/factories.py) |
| AbstractProduct | `SmartLamp`, `SmartThermostat`, `SmartSensor` | [base_devices.py](../smart_home/base_devices.py) |
| ConcreteProduct | `HueLamp`, `HueThermostat`, `HueMotionSensor`, `HueDoorSensor`, `XiaomiLamp`, `XiaomiThermostat`, `XiaomiMotionSensor`, `XiaomiDoorSensor` | [hue_devices.py](../smart_home/hue_devices.py), [xiaomi_devices.py](../smart_home/xiaomi_devices.py) |
| Client | `build_standard_room()` | [factories.py](../smart_home/factories.py) |

![Abstract Factory Sınıf Diyagramı](diagrams/abstract_factory.png)

---

## 2. Singleton (Yaratımsal)

Ev genelinde tüm alt sistemlerin ortak kullandığı yapılandırma parametreleri (varsayılan güvenlik PIN'i, elektrik kWh birim fiyatı, anlık güç uyarı eşiği) ve `SecuritySystem`, `ControlPanel`, `AutomationEngine` bileşenlerinden akan merkezi denetim günlüğü (`_audit_log`) tek bir `HomeSystemConfig` örneğinde tutulur. `threading.Lock()` destekli çift kontrollü kilitleme sayesinde hem `HomeSystemConfig.get_instance()` hem de doğrudan kurucu çağrılarında sistem genelinde aynı tekil nesne döner.

| Rol | Sınıf / Metot | Dosya |
| :--- | :--- | :--- |
| Singleton | `HomeSystemConfig` (`get_instance`, `reset_instance`) | [config.py](../smart_home/config.py) |
| Client | `SecuritySystem`, `ControlPanel`, `AutomationEngine`, `SetSecurityModeCommand` | [security.py](../smart_home/security.py), [commands.py](../smart_home/commands.py), [automation.py](../smart_home/automation.py) |

![Singleton Sınıf Diyagramı](diagrams/singleton.png)

---

## 3. Composite (Yapısal)

Ev yapısı `Ev -> Kat -> Oda -> Cihaz` şeklinde hiyerarşik bir ağaçtır. Tekil cihazlar ile oda, kat ve ev gruplarının aynı `SmartComponent` arayüzünü kullanması sayesinde kapatma, kategoriye göre filtreleme (ör. sadece lambaları veya termostatları kapatma) ve toplam güç tüketimi (Watt) hesabı tip kontrolü yapılmadan alt bileşenlere iletilir.

| Rol | Sınıf | Dosya |
| :--- | :--- | :--- |
| Component | `SmartComponent` | [components.py](../smart_home/components.py) |
| Composite | `DeviceGroup`, `House`, `Floor`, `Room` | [components.py](../smart_home/components.py) |
| Leaf | `SmartDevice`, `SmartLamp`, `SmartThermostat`, `SmartSensor`, `LegacyACAdapter` | [base_devices.py](../smart_home/base_devices.py), [adapters.py](../smart_home/adapters.py) |

![Composite Sınıf Diyagramı](diagrams/composite.png)

---

## 4. Adapter (Yapısal)

Sisteme sonradan dâhil edilen kızılötesi köprü tabanlı eski tip klima (`LegacyAirConditioner`), `SmartComponent` arayüzünden tamamen bağımsız metotlara (`power_up()`, `power_down()`, `set_celsius()`, `read_watts()`, `is_running()`) sahiptir. Nesne adaptörü (`Object Adapter`) olarak tasarlanan `LegacyACAdapter`, bu sınıfı kompozisyonla sararak `SmartThermostat` arayüzüne çevirir; böylece oda ağacı (`Composite`), sıcaklık/kapatma komutları (`Command`) ve güç hesabı eski tip klimayı doğal bir termostat gibi yönetir.

| Rol | Sınıf | Dosya |
| :--- | :--- | :--- |
| Target | `SmartThermostat` (`SmartComponent`) | [base_devices.py](../smart_home/base_devices.py), [components.py](../smart_home/components.py) |
| Adapter | `LegacyACAdapter` | [adapters.py](../smart_home/adapters.py) |
| Adaptee | `LegacyAirConditioner` | [adapters.py](../smart_home/adapters.py) |
| Client | `Room`, `SetTemperatureCommand`, `TurnOffCommand`, `CategoryPowerCommand` | [components.py](../smart_home/components.py), [commands.py](../smart_home/commands.py) |

![Adapter Sınıf Diyagramı](diagrams/adapter.png)

---

## 5. Command (Davranışsal)

Açma, kapama, parlaklık/sıcaklık ayarı ve güvenlik modu değişimi gibi işlemler `Command` nesnelerine dönüştürülmüştür. Bu sayede `ControlPanel` cihazların iç detayına bağımlı kalmadan `"Eve Geliş"` ve `"Gece Modu"` gibi çok adımlı `MacroCommand` senaryolarını çalıştırabilir, `undo` geçmişi tutabilir ve `CommandScheduler` ile komutları belirli simülasyon saatlerine zamanlayabilir.

| Rol | Sınıf | Dosya |
| :--- | :--- | :--- |
| Command | `Command` | [commands.py](../smart_home/commands.py) |
| ConcreteCommand | `TurnOnCommand`, `TurnOffCommand`, `CategoryPowerCommand`, `SetBrightnessCommand`, `SetTemperatureCommand`, `SetSecurityModeCommand`, `MacroCommand` | [commands.py](../smart_home/commands.py) |
| Invoker | `ControlPanel`, `CommandScheduler` | [commands.py](../smart_home/commands.py), [scheduler.py](../smart_home/scheduler.py) |
| Receiver | `SmartComponent`, `SmartLamp`, `SmartThermostat`, `SecuritySystem` | [components.py](../smart_home/components.py), [base_devices.py](../smart_home/base_devices.py), [security.py](../smart_home/security.py) |

![Command Sınıf Diyagramı](diagrams/command.png)

---

## 6. Observer (Davranışsal)

Hareket veya kapı sensörü tetiklendiğinde bundan bildirim servisi, güvenlik sistemi ve otomasyon kuralları aynı anda haberdar olur. Sensör sınıfları dinleyicileri doğrudan tanımaz; `attach`, `detach` ve `notify` metotları üzerinden olay (`SensorEvent`) yayınlar. Böylece sensör koduna dokunmadan yeni dinleyiciler veya otomasyon kuralları eklenebilir.

| Rol | Sınıf | Dosya |
| :--- | :--- | :--- |
| Subject | `SensorSubject` | [observer.py](../smart_home/observer.py) |
| ConcreteSubject | `SmartSensor` (ve alt sınıfları) | [base_devices.py](../smart_home/base_devices.py) |
| Observer | `SensorObserver` | [observer.py](../smart_home/observer.py) |
| ConcreteObserver | `NotificationService`, `SecuritySystem`, `AutomationEngine` | [observer.py](../smart_home/observer.py), [security.py](../smart_home/security.py), [automation.py](../smart_home/automation.py) |

![Observer Sınıf Diyagramı](diagrams/observer.png)

---

## 7. State (Davranışsal)

Güvenlik sistemi `Devre Dışı`, `Evde`, `Dışarıda` ve `Alarm` durumlarında aynı sensör olayına farklı tepki verir (ör. `Evde` modunda hareket normal sayılırken kapı açılması alarma geçer; `Alarm` modundayken doğru PIN girilmeden mod değiştirilemez). Her moda ait davranış ve geçiş kuralları ayrı durum sınıflarında toplanarak `SecuritySystem` içindeki dağınık koşul blokları önlenmiştir.

| Rol | Sınıf | Dosya |
| :--- | :--- | :--- |
| Context | `SecuritySystem` | [security.py](../smart_home/security.py) |
| State | `SecurityState` | [security.py](../smart_home/security.py) |
| ConcreteState | `DisarmedState`, `ArmedHomeState`, `ArmedAwayState`, `AlarmState` | [security.py](../smart_home/security.py) |

![State Sınıf Diyagramı](diagrams/state.png)

---

## 8. Kalıpların Birlikte Çalışması

- **Abstract Factory**, marka ailelerine göre cihazları üretir; uyumsuz üçüncü parti eski tip klima ise **Adapter** (`LegacyACAdapter`) aracılığıyla `SmartThermostat` arayüzüne dönüştürülerek aynı **Composite** (`House -> Floor -> Room -> Cihaz`) ağacına eklenir.
- Ağaçtaki sensörler tetiklendiğinde **Observer** yapısı üzerinden `NotificationService`, `AutomationEngine` ve `SecuritySystem` nesnelerine haber verir.
- `SecuritySystem` gelen olayı aktif **State** nesnesine iletir, varsayılan PIN doğrulamasını **Singleton** (`HomeSystemConfig`) üzerinden yapar ve gerekiyorsa `Alarm` durumuna geçer.
- `AutomationEngine`, `ControlPanel` ve `CommandScheduler` çalıştırdıkları **Command** / `MacroCommand` işlemlerini **Composite** ağacı ve `SecuritySystem` üzerinde uygularken tüm durum geçişlerini ve enerji eşik kontrollerini merkezi **Singleton** yapılandırma ve denetim günlüğünde toplar.
