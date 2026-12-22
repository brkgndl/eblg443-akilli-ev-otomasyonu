# Kurulum ve Çalıştırma Kılavuzu

Bu doküman, Akıllı Ev Otomasyon Sistemi projesinin yerel ortama indirilmesi, çalıştırılması ve testlerinin yürütülmesi için gerekli adımları içerir.

---

## 1. Sistem Gereksinimleri

- **Python:** Python 3.10 veya üzeri (Python 3.13 ile geliştirilmiş ve doğrulanmıştır)
- **Dış Bağımlılıklar:** Yok (yalnızca Python standart kütüphanesi: `abc`, `collections.abc`, `datetime`, `enum`, `math`, `sys`, `threading`, `typing`, `unittest`)
- **İşletim Sistemi:** macOS, Linux veya Windows

Python sürümünüzü kontrol etmek için:

```bash
python3 --version
```

*(Windows sistemlerde komut `python --version` olabilir.)*

---

## 2. Kurulum Adımları

1. Projeyi GitHub üzerinden yerel bilgisayarınıza klonlayın ve proje klasörüne geçin:

```bash
git clone https://github.com/brkgndl/eblg443-akilli-ev-otomasyonu.git
cd eblg443-akilli-ev-otomasyonu
```

2. Ek bir `pip install` veya sanal ortam zorunluluğu yoktur; ancak isterseniz izole bir sanal ortam oluşturabilirsiniz:

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```

---

## 3. Uygulamayı Çalıştırma

Proje iki farklı çalıştırma modu sunar:

### A) Otomatik Demo Modu

Yedi tasarım kalıbının (`Abstract Factory`, `Singleton`, `Composite`, `Adapter`, `Command`, `Observer`, `State`) tamamını adım adım örnek senaryo üzerinden çalıştırıp çıktı verir:

```bash
python3 main.py --demo
```

### B) Etkileşimli Konsol Simülasyonu

Numaralı menü üzerinden evin durumunu incelemenize, odaları/lambaları kontrol etmenize, senaryo çalıştırıp geri almanıza (`undo`), sensör tetiklemenize, güvenlik modunu değiştirmenize ve simülasyon saatini ileri alarak zamanlanmış görevleri çalıştırmanıza imkân tanır:

```bash
python3 main.py
```

Menü seçenekleri:
1. Ev durumunu ve anlık güç tüketimini listeleme
2. Alan veya cihaz kontrol etme (tüm ev kapatma, salon lambaları, salon termostat sıcaklığı)
3. `Eve Geliş` ve `Gece Modu` makro senaryolarını çalıştırma
4. Son çalıştırılan komutu geri alma (`Undo`)
5. Hareket ve kapı sensörlerini tetikleme
6. Güvenlik modunu değiştirme (varsayılan PIN: `1234`, `HomeSystemConfig` üzerinden yönetilir)
7. Simülasyon saatini ileri alma (Zamanlayıcı)
8. Otomatik demoyu menüden tekrar çalıştırma

---

## 4. Testleri Çalıştırma

Standart `unittest` modülü ile tüm birim ve entegrasyon testlerini çalıştırmak için:

```bash
python3 -m unittest discover -s tests -v
```

Tek bir kalıbın test dosyasını çalıştırmak için örneğin:

```bash
python3 -m unittest tests/test_adapter.py -v
```

---

## 5. Sık Karşılaşılan Sorunlar

- **`ModuleNotFoundError: No module named 'smart_home'`:** Komutları projenin kök dizininde (yani `main.py` dosyasının bulunduğu klasörde) çalıştırdığınızdan emin olun.
- **`python3` komutu bulunamadı (Windows):** `python3` yerine `python` veya `py -3` komutunu kullanın.
- **Türkçe karakter görüntüleme sorunu (Windows konsolu):** PowerShell veya CMD üzerinde çalıştırırken UTF-8 kodlaması için `chcp 65001` veya `$env:PYTHONIOENCODING="utf-8"` ayarlayabilirsiniz.
