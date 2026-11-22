# Test Dokumani

Bu dokumanda projedeki otomatik testlerin kapsami, nasil calistirilacagi ve elde edilen sonuclar yer almaktadir. Tum testler Python standart kutuphanesindeki `unittest` modulu ile yazilmistir.

---

## 1. Test Dosyalari ve Kapsam

| Test Dosyasi | Test Edilen Kalip / Kapsam | Test Sayisi | Ozet |
| :--- | :--- | :---: | :--- |
| [test_abstract_factory.py](../tests/test_abstract_factory.py) | Abstract Factory | 5 | Soyut siniflarin orneklenememesi, Hue ve Xiaomi urun ailelerinin marka/protokol tutarliligi, marka bazli ozellikler ve istemci oda kurulumu |
| [test_composite.py](../tests/test_composite.py) | Composite | 6 | `Ev -> Kat -> Oda -> Cihaz` hiyerarsik acma/kapama, yalnizca lambalari kapatma, toplam watt hesabi, dinamik ekleme/cikarma ve durum geri yukleme |
| [test_command.py](../tests/test_command.py) | Command | 6 | Tekil komutlar ve `undo`, oda kapatma geri alma, kategori/guvenlik komutu, `MacroCommand` ters sirada geri alma, gecmis ve `CommandScheduler` |
| [test_observer.py](../tests/test_observer.py) | Observer | 4 | `attach`/`notify`/`detach`, kapali sensorun olay uretmemesi, `NotificationService` ve `AutomationEngine` kural eslesmesi |
| [test_state.py](../tests/test_state.py) | State | 6 | 4 guvenlik modu arasindaki gecisler, `Evde`/`Disarida` sensor tepkileri, `Alarm` modunda gecis engeli ve PIN dogrulamasi |
| [test_integration.py](../tests/test_integration.py) | Entegrasyon | 1 | Bes tasarim kalibinin tek senaryo uzerinde (`create_demo_home`) uctan uca birlikte calismasi |

**Toplam:** 28 test

---

## 2. Testleri Calistirma

Proje ana dizininden tum testleri calistirmak icin:

```bash
python3 -m unittest discover -s tests -v
```

Tek bir kalibin testlerini calistirmak icin (ornek):

```bash
python3 -m unittest tests/test_state.py -v
```

Konsol simulasyonunu bastan sona otomatik akisla denemek icin:

```bash
python3 main.py --demo
```

---

## 3. Son Dogrulama Sonucu

- **Ortam:** Python 3.13.0 (macOS)
- **Calistirilan Test:** 28
- **Basarili:** 28
- **Basarisiz / Hata:** 0
- **Sonuc:** `OK`
- **Demo Akisi (`python3 main.py --demo`):** Cikis kodu `0` ile hatasiz tamamlandi.
