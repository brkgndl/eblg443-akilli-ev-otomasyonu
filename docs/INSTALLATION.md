# Kurulum ve Calistirma Kilavuzu

Bu dokuman, Akilli Ev Otomasyon Sistemi projesinin yerel ortama indirilmesi, calistirilmasi ve testlerinin yurutulmesi icin gerekli adimlari icerir.

---

## 1. Sistem Gereksinimleri

- **Python:** Python 3.10 veya uzeri (Python 3.13 ile gelistirilmis ve dogrulanmistir)
- **Dis Bagimliliklar:** Yok (yalnizca Python standart kutuphanesi: `abc`, `datetime`, `enum`, `sys`, `unittest`)
- **Isletim Sistemi:** macOS, Linux veya Windows

Python surumunuzu kontrol etmek icin:

```bash
python3 --version
```

*(Windows sistemlerde komut `python --version` olabilir.)*

---

## 2. Kurulum Adimlari

1. Projeyi GitHub uzerinden yerel bilgisayariniza klonlayin ve proje klasorune gecin:

```bash
git clone https://github.com/brkgndl/eblg443-akilli-ev-otomasyonu.git
cd eblg443-akilli-ev-otomasyonu
```

2. Ek bir `pip install` veya sanal ortam zorunlulugu yoktur; ancak isterseniz izole bir sanal ortam olusturabilirsiniz:

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```

---

## 3. Uygulamayi Calistirma

Proje iki farkli calistirma modu sunar:

### A) Otomatik Demo Modu

Bes tasarim kalibinin (`Abstract Factory`, `Composite`, `Command`, `Observer`, `State`) tamamini adim adim ornek senaryo uzerinden calistirip cikti verir:

```bash
python3 main.py --demo
```

### B) Etkilesimli Konsol Simulasyonu

Numarali menu uzerinden evin durumunu incelemenize, odalari/lambalari kontrol etmenize, senaryo calistirip geri almaniza (`undo`), sensor tetiklemenize, guvenlik modunu degistirmenize ve saat bazli komut zamanlamaniza imkan tanir:

```bash
python3 main.py
```

Menu secenekleri:
1. Ev durumunu ve anlik guc tuketimini listeleme
2. Alan veya cihaz kontrol etme (tum ev kapatma, salon lambalari, salon termostat sicakligi)
3. `Eve Gelis` ve `Gece Modu` makro senaryolarini calistirma
4. Son calistirilan komutu geri alma (`Undo`)
5. Hareket ve kapi sensorlerini tetikleme
6. Guvenlik modunu degistirme (varsayilan PIN: `1234`)
7. Simulasyon saatini ileri alma (Zamanlayici)
8. Otomatik demoyu menuden tekrar calistirma

---

## 4. Testleri Calistirma

Standart `unittest` modulu ile tum birim ve entegrasyon testlerini calistirmak icin:

```bash
python3 -m unittest discover -s tests -v
```

Tek bir kalibin test dosyasini calistirmak icin ornegin:

```bash
python3 -m unittest tests/test_state.py -v
```

---

## 5. Sik Karsilasilan Sorunlar

- **`ModuleNotFoundError: No module named 'smart_home'`:** Komutlari projenin kok dizininde (yani `main.py` dosyasinin bulundugu klasorde) calistirdiginizdan emin olun.
- **`python3` komutu bulunamadi (Windows):** `python3` yerine `python` veya `py -3` komutunu kullanin.
- **Turkce karakter goruntuleme sorunu (Windows konsolu):** PowerShell veya CMD uzerinde calistirirken UTF-8 kodlamasi icin `chcp 65001` veya `$env:PYTHONIOENCODING="utf-8"` ayarlayabilirsiniz.
