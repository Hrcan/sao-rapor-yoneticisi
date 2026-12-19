# SAO Rapor ve Envanter Yöneticisi

Ana sistemler ve yazılım operasyon ekipleri için geliştirilmiş; **hatalı biten işler**, **uzun süren işler**, **JCL–ekip envanteri**, **trend analizleri** ve **COBIT DS13 / ITIL uyumlu operasyon raporları** sunan masaüstü uygulamasıdır.

> **Sürüm:** `v0.19.0` · **Teknoloji:** Python 3.13 + PySide6 + SQLite + openpyxl · **CI:** GitHub Actions (`unittest` 30/30 OK)

---

## Öne Çıkan Özellikler

### Ana Sayfa (Admin Dashboard V30)
- **Sol ana sütun:** 4 tıklanabilir KPI kartı, gradient dolgulu pürüzsüz **Aylık Hata Trendi** alan grafiği, 8 tek tık **Hızlı İşlem** ve **Son 8 İşlem Logu**
- **Sağ sabit özet paneli:** **JCL Sahiplik Hedefi** yarım daire gauge göstergesi + kategori kırılımı, **Öne Çıkan Anomaliler (`%50+`)** ve **Sistem Sağlığı & Depolama** (Ana DB, CA-7 DB, yedek sayısı, CPU/RAM)

### Genel Bakış
- 4 KPI kartı ve dönem seçici (*En Güncel*, *Son 3/6/9/12/24 Ay* + tekil aylar)
- **Anomali / Eşik Uyarı Kartı:** Önceki aya göre hata sayısı veya çalışma süresi `%50` ve üzeri artan işleri öne çıkarır ve tek tıkla *Analiz* sekmesine yönlendirir
- 2×2 Grafana tarzı `QPainter` grafik paneli (hover tooltip, önceki aya göre `%` değişim, COBIT DS13 sahiplik oranı)
- Esnek tarih/trend aralığı ve 2 aylık alan/çizgi trend grafiği

### Veri Yükleme
- Sürükle-bırak ve çoklu `.TXT` / `.xlsx` yükleme
- Dosya adı ve içerikten otomatik rapor türü ve dönem algılama (Türkçe karakter uyumlu)
- SHA-256 tabanlı birebir aynı dosya kontrolü
- Yükleme öncesi otomatik SQLite yedeği (`yedekler/`) ve en yeni 15 otomatik yedek için rotasyon
- Kaydırılabilir özet/uyarı penceresi (*Metni Kopyala* destekli)

### JCL ve Ekipler
- **JCL Envanteri:** Arama, `Ekip:` ve `Kategori:` açılır filtreleri
- **Ekipler:** Kategori bazlı ekip yönetimi
- **Eşleşmemiş JCL'ler:** `*` ve `?` joker karakterli anlık filtre ve toplu ekip atama
- **Birden Fazla Ekip (Çakışmalar):** Yükleme sırasında farklı ekip çakışmalarını tespit eder (`jcl_ekip_cakismalari`) ve *Mevcut Ekibi Koru* / *Yeni Ekibi Uygula* seçenekleri sunar
- Tüm JCL tablolarında sağ tık menüsü: *JCL Adını Kopyala*, *Seçili Satırı Kopyala*, *Trend Analizinde Aç*

### Raporlar ve Excel / PDF Çıktı
- **Excel Maks. JCL limiti:** `Hepsi`, `50`, `100`, `200`, `500` (kullanıcı tercihi kalıcı olarak hatırlanır)
- Çok sekmeli, formüllü `.xlsx` rapor üretimi (`QThread` ile arka planda, arayüz donmadan)
- **JCL / Ekip Trend Analizi:** Çoklu seçim, aylık özet tablosu, grafikli Excel (`openpyxl LineChart`) ve grafikli PDF (gömülü PNG) çıktısı

### Analiz (COBIT DS13 / ITIL)
- **Kronik Hatalı İşler (Problem Yönetimi):** Dönem penceresi, *En Az Tekrar (1–24 Ay)* filtresi ve sıralı İlk 8 grafiği
- **Ortalama Süre / Darboğazlar (Kapasite Yönetimi):** Dönem penceresi, tekil aylar ve rapor türü filtreleri
- **Dönem Karşılaştırma (Yeni / İyileşen):** Durum filtresi ve değişim dağılım grafiği

### Veritabanı Yönetimi (Tam Yetkili)
- Aktif SQLite dosyasının tam yolu, boyutu, şema sürümü, `journal_mode` ve **Klasörü Aç** kısayolu
- Tüm tablolar ve anlık satır sayıları özeti
- Arama, satır limiti (`100 / 250 / 500 / 1000`), çift tıklayarak hücre düzenleme, **Satır Ekle** ve **Seçili Satırı Sil**
- **SQL Konsolu:** Hızlı SQL şablonları, canlı sütun listesi, **Seçili Tablo Şeması** butonu; `SELECT` sonuçlarını tabloda görüntüleme ve değişiklik sorgularında onay + otomatik yedek alma

### CA-7 İş Akışları (Faz 2 — Ayrı DB: `data/sao_ca7.db`)
- IBM CA-7 `LJOB` çıktılarından (`.txt`) işleri, çalışma saatlerini (`STARTM`, `SUBTM`, `DOTM`, `LEADTM`, `REPEAT`, `WEEKLY/MONTHLY`) ve ön şart / devam bağlantılarını ayrıştırır
- Ana rapor veritabanından izole `data/sao_ca7.db` (`WAL` + `RLock`) üzerinde saklar
- **Sabit Dosya & Delta Senkronizasyon:** Kalıcı dosya yolundan tek tık `Senkronize Et` — aynı kayıtları korur, değişenleri günceller, kaybolan iş/bağlantıları **`Silinen Akışlar`** sekmesine taşır
- **Çoklu `SCHID` Filtresi & `Veriyi Temizle`:** Her `SCHID` (`001`, `002`, `003`...) için farklı iş akışını ayrı inceleme ve tek tık onaylı DB sıfırlama
- **Görsel Akış Şeması (`app/ca7/sema.py`):** Soldan sağa kart ve kavisli oklarla **Ön Şartlar → Seçili İş → Devamındaki İşler** akışı, **fare tekerleği ile zoom**, pan, çift tık odaklanma ve **PNG kaydetme**
- **CA-7 İş Künyesi (LJOB 12 sütun):** `JCL ID`, `MEMBER`, `SYSTEM`, `USER ID`, `MAIN ID`, `PROSE`, `SCHED`, `STEPS`, `DDS`, `RUNS` ve Jülyen `LAST-RUN` → tarih dönüşümü
- **Kullanım Kılavuzu Sayfası (`app/ui/sayfalar/kilavuz.py`):** Uygulama içinden tüm sayfalar, DB yolları ve ayrıştırılan alanlar rehberi
- Seçili job için **döngü korumalı, sonuna kadar açılan tam derinlikli Ön Şart ve Devamındaki İşler ağaçlarını** seviye etiketi (`[S0]`, `[S1]`...), renk kodlu tür/durum ve çalışma saatleriyle gösterir
- **Akış Şablonu Dışa Aktarma:** `├─ / └─` okunaklı metin şablonunu kopyalama, `.txt` kaydetme ve 4 sekmeli `.xlsx` şablonu üretme (`app/ca7/sablon.py`)

### Güvenlik, Performans ve Loglama
- **4 Tema Paleti:** *Açık*, *Koyu*, *Arctic Ice* ve *Cyber Lime* — tüm grafikler, CA-7 şeması ve Kullanım Kılavuzu ile tam uyumlu
- Excel formül enjeksiyonu koruması (`=`, `+`, `-`, `@` önekleri etkisizleştirilir)
- Dosya uzantısı, symlink, 25 MB boyut, 100 bin satır ve sayısal sınır kontrolleri
- SQLite `trusted_schema = OFF`, `journal_mode = WAL`, `synchronous = NORMAL`, birleşik indeksler ve `threading.RLock()` ile thread-safe erişim
- Dosya analizi, toplu DB kaydı, envanter içe aktarma, eşleşmemiş JCL kaydı, Excel ve Trend PDF çıktıları `QThread` ile arka planda (arayüz donmadan) çalışır
- Pencere boyutu, tam ekran durumu, tema ve Excel limiti `ayarlar` tablosunda saklanır
- Uygulama açılışında ve her 15 dakikada bir kendi CPU/RAM/I/O ve kullanıcı bilgisini loglama
- GitHub Actions CI (`.github/workflows/test.yml`): her `push` ve `pull_request` sonrası otomatik `unittest` doğrulaması

---

## Kurulum Dosyaları (Windows)

[`kurulum/`](kurulum/) klasöründe hazır paketler bulunur (SHA-256 özetleri `kurulum/SHA256.txt` içindedir):

- **`SAO_Rapor_Yoneticisi_Kurulum_v0.19.0.exe`** — Türkçe kurulum sihirbazı: uygulamanın içeriğini tanıtır, kurulum klasörünü sorar (varsayılan `%LOCALAPPDATA%\Programs`, yönetici yetkisi gerekmez). Veriler `%LOCALAPPDATA%\SAO_Rapor_Yoneticisi` altında saklanır ve güncellemede korunur.
- **`SAO_Rapor_Yoneticisi_Portable_v0.19.0.zip`** — Kurulum gerektirmez; zip'i açıp `SAO_Rapor_Yoneticisi.exe` dosyasını çalıştırın. Veriler uygulama klasöründe tutulur.

Kendiniz derlemek için: `build_exe.bat` (PyInstaller ve Inno Setup 6 gerekir).

> Dosyalar imzasız olduğundan Windows SmartScreen "tanınmayan yayıncı" uyarısı gösterebilir.

---

## Kurulum ve Çalıştırma

### Gereksinimler
- Python **3.11+** (önerilen: **3.13**)
- Paketler (`requirements.txt`):
  - `PySide6>=6.8`
  - `openpyxl>=3.1`

### Kurulum
```bash
git clone https://github.com/Hrcan/sao-rapor-yoneticisi.git
cd sao-rapor-yoneticisi
pip install -r requirements.txt
```

### Başlatma
Windows'ta doğrudan:
```bat
baslat.bat
```
veya terminalden:
```bash
python -m app.main
```

### Testleri Çalıştırma
Sıfır ek paket ile yerleşik `unittest` paketini çalıştırabilirsiniz:
```bash
python -m unittest discover -s tests -v
```

---

## Proje Yapısı

```text
app/
├── __init__.py            # Uygulama sürümü (SemVer)
├── main.py                # Giriş noktası
├── db.py                  # Thread-safe (RLock) SQLite çekirdek sınıfı ve giriş noktası
├── veritabani/            # Modüler veritabanı katmanı (mixin yapısı)
│   ├── sabitler.py        # Sabitler, zaman damgası ve SHA-256 özet hesabı
│   ├── envanter.py        # Ekip, JCL envanteri, desen atama ve çakışma yönetimi
│   ├── yukleme.py         # Dönem kontrolü, 1e1 veri tespiti, rapor yükleme/okuma
│   ├── analiz.py          # Dashboard, trend, kronik hata, darboğaz ve anomali analizi
│   └── sistem.py          # Ayarlar, loglar, istatistik ve otomatik/manuel yedekleme
├── ca7/                   # IBM CA-7 iş akışı analizi (ayrı data/sao_ca7.db)
│   ├── parser.py          # CA-7 LJOB çıktısı (.txt) ayrıştırıcı
│   ├── graf.py            # Döngü korumalı tam derinlikli bağımlılık ağacı motoru
│   ├── sema.py            # QGraphicsView görsel akış şeması (zoom, pan, PNG kayıt)
│   ├── sablon.py          # Metin (.txt) ve 4 sekmeli Excel (.xlsx) akış şablonu üreticisi
│   └── db.py              # İzole CA-7 SQLite veritabanı katmanı
├── parsers.py             # .TXT ve .xlsx ayrıştırıcılar ve dönem/tür algılama
├── exporters.py           # Excel (.xlsx) rapor ve grafik üreticileri
├── perf.py                # Süreç bazlı CPU/RAM/I/O ve kullanıcı bilgisi loglama
├── themes.py              # 4 tema (Açık / Koyu / Arctic Ice / Cyber Lime) QSS stilleri
└── ui/
    ├── main_window.py     # Ana pencere, navigasyon, tema, sağ tık ve QThread yönetimi
    ├── bilesenler.py      # Ortak tablo yardımcıları ve iletişim kutuları
    ├── admin_bilesenler.py # Admin Dashboard V30 özel QPainter bileşenleri (Gauge, Alan Trend)
    ├── sidebar.py         # Gruplu, aramalı, canlı rozetli ve durum kartlı modern sidebar
    ├── charts.py          # Grafana tarzı QPainter grafik bileşenleri
    ├── worker.py          # Genel amaçlı QThread arka plan çalıştırıcısı
    └── sayfalar/
        ├── ana_sayfa.py
        ├── genel_bakis.py
        ├── veri_yukleme.py
        ├── envanter.py
        ├── raporlar.py
        ├── loglar.py
        ├── analiz.py
        ├── veritabani.py
        ├── ca7.py
        └── kilavuz.py
tests/
├── test_temel.py          # Birim testleri (unittest)
└── test_ca7.py            # CA-7 ayrıştırıcı, DB ve ağaç testleri
assets/                    # Uygulama logosu (logo.png, logo.ico)
kurulum/                   # Hazır Windows kurulum (.exe), portable (.zip) ve SHA256.txt
build_exe.bat              # Windows .exe ve kurulum derleme betiği
kurulum.iss                # Inno Setup kurulum betiği
kurulum_bilgi.txt          # Kurulum sihirbazı karşılama metni
SAO_Rapor_Yoneticisi.spec  # PyInstaller paket tanımı
LICENSE                    # MIT Lisansı
```

---

## Değişiklik Günlüğü

Sürüm geçmişi ve detaylı değişiklikler için [CHANGELOG.md](CHANGELOG.md) dosyasına bakabilirsiniz.

## Notlar

- `data/*.db`, `yedekler/`, `logs/`, `cikti_raporlar/`, `ornek_veriler/` ve rapor çıktı dosyaları (`.xlsx`, `.pdf`, `.jpg`) `.gitignore` ile sürüm kontrolü dışında tutulur.

