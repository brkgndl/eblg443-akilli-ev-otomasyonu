# Test Dokümanı

Bu dokümanda projedeki otomatik testlerin kapsamı, nasıl çalıştırılacağı ve elde edilen sonuçlar yer almaktadır. Tüm testler Python standart kütüphanesindeki `unittest` modülü ile yazılmıştır.

---

## 1. Test Dosyaları ve Kapsam

| Test Dosyası | Test Edilen Kalıp / Kapsam | Test Sayısı | Özet |
| :--- | :--- | :---: | :--- |
| [test_abstract_factory.py](../tests/test_abstract_factory.py) | Abstract Factory | 5 | Soyut sınıfların örneklenememesi, Hue ve Xiaomi ürün ailelerinin marka/protokol tutarlılığı, marka bazlı özellikler ve istemci oda kurulumu |
| [test_singleton.py](../tests/test_singleton.py) | Singleton | 10 | Tekil örnek garantisi, 12 iş parçacıklı eşzamanlı erişim, paylaşımlı PIN/kWh/eşik güncelleme ve doğrulama, eşzamanlı denetim günlüğü ve alt sistem entegrasyonu |
| [test_composite.py](../tests/test_composite.py) | Composite | 6 | `Ev -> Kat -> Oda -> Cihaz` hiyerarşik açma/kapama, yalnızca lambaları kapatma, toplam watt hesabı, dinamik ekleme/çıkarma ve durum geri yükleme |
| [test_adapter.py](../tests/test_adapter.py) | Adapter | 9 | `LegacyAirConditioner` bağımsızlığı, `SmartThermostat` arayüz uyumu, derece yuvarlama/sınır doğrulama, `Room`, `CategoryPowerCommand` ve `Command`/`undo` entegrasyonu |
| [test_command.py](../tests/test_command.py) | Command | 6 | Tekil komutlar ve `undo`, oda kapatma geri alma, kategori/güvenlik komutu, `MacroCommand` ters sırada geri alma, geçmiş ve `CommandScheduler` |
| [test_observer.py](../tests/test_observer.py) | Observer | 4 | `attach`/`notify`/`detach`, kapalı sensörün olay üretmemesi, `NotificationService` ve `AutomationEngine` kural eşleşmesi |
| [test_state.py](../tests/test_state.py) | State | 6 | 4 güvenlik modu arasındaki geçişler, `Evde`/`Dışarıda` sensör tepkileri, `Alarm` modunda geçiş engeli ve PIN doğrulaması |
| [test_integration.py](../tests/test_integration.py) | Entegrasyon | 1 | Yedi tasarım kalıbının tek senaryo üzerinde (`create_demo_home`) uçtan uca birlikte çalışması |

**Toplam:** 47 test

---

## 2. Testleri Çalıştırma

Proje ana dizininden tüm testleri çalıştırmak için:

```bash
python3 -m unittest discover -s tests -v
```

Tek bir kalıbın testlerini çalıştırmak için (örnek):

```bash
python3 -m unittest tests/test_adapter.py -v
python3 -m unittest tests/test_singleton.py -v
```

Konsol simülasyonunu baştan sona otomatik akışla denemek için:

```bash
python3 main.py --demo
```

---

## 3. Son Doğrulama Sonucu

- **Ortam:** Python 3.13.0 (macOS)
- **Çalıştırılan Test:** 47
- **Başarılı:** 47
- **Başarısız / Hata:** 0
- **Sonuç:** `OK`
- **Demo Akışı (`python3 main.py --demo`):** Çıkış kodu `0` ile hatasız tamamlandı.
