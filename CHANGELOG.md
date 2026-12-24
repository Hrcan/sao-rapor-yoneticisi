# Değişiklik Günlüğü (CHANGELOG)

## [v0.20.2] - 2026-12-24
### İyileştirildi / Düzeltildi
- **Açılış ve Veri Yükleme Donması Çözümü (`app/veritabani/`, `app/ui/main_window.py`, `app/ca7/db.py`):**
  - **İndekssiz `UPPER(...)` SQL JOIN'leri Kaldırıldı:** `hatali_rapor_getir`, `uzun_rapor_getir`, `eslesmemis_jcller` ve `dashboard_verileri` sorguları bellek içi `O(1)` envanter haritası ve küme farkına geçirildi.
  - **Tembel Sayfa Yenileme (Lazy Pages):** Açılışta ve veri yükleme sonrasında 10 sayfanın tamamı yerine yalnızca o an görünen sayfa yenilenir; diğer sayfalar menüden açıldığında yüklenir. Pencere açılış yenilemesi `QTimer.singleShot(0)` ile ertelenerek arayüzün anında görünmesi sağlandı.
  - **Toplu `executemany()` Dönüşümü:** `CA7Veritabani.veri_yukle` (45.000 tekil SQL → 3 toplu `executemany`) ve `envanter_toplu_aktar` toplu yazıma geçirildi.
  - **Tablo Çizim & Süre Ölçümü:** `_tablo_doldur` içine `setUpdatesEnabled(False)` eklendi; 500 ms üzeri sayfa yenilemeleri `Loglar` sekmesine milisaniye bazlı kaydedilir.

## [v0.20.1] - 2026-12-24
### İyileştirildi / Düzeltildi
- **CA-7 Büyük Veri Performansı — Not Responding Çözümü (`app/ca7/db.py`, `app/ca7/sema.py`, `app/ui/sayfalar/ca7.py`):**
  - **Sanal İş Tablosu (`QTableView` + `_CA7IsTabloModeli`) + 220 ms Arama Debounce:** 12.000+ işlik gerçek CA-7 dosyalarında her tuş vuruşunda donma sorunu giderildi; merkez iş seçimi `O(1)` indekse alındı.
  - **Bellek İçi CA-7 Graf Önbelleği:** Her iş tıklamasında tüm SQLite tablolarının baştan okunması kaldırıldı; yükleme/senkron/temizleme işlemlerinde otomatik sıfırlanır.
  - **Tembel Sekmeler (Lazy Tabs):** *Ağaç Listesi*, *İş Künyesi* ve *Akış Şablonu* yalnızca kullanıcı o sekmeye geçtiğinde doldurulur; 300+ düğümlü ağaçlarda ilk 2 seviye açılır.
  - **Akıllı Derinlik Penceresi (`Derinlik: Oto / ±2 / ±3 / ±5 / ±10 / Tümü`):** 80+ bağlı düğümlü dev akışlarda (ör. 2.500+ iş) şema varsayılan olarak `±3` seviye ile anında açılır; kullanıcı isterse derinliği artırabilir veya kartlara çift tıklayarak zincirde yürüyebilir.
  - **Yüksek Performanslı Şema Çizimi:** Kartlar tek `paint()` + `DeviceCoordinateCache` ile (`QPainterPath.subtracted` olmadan) çizilir; binlerce ok en fazla 6 birleşik `QPainterPath` katmanında toplanır; PNG çıktısında bellek taşmasını önleyen üst boyut sınırı eklendi.
- **CA-7 `/` Beraber Çalışmaz Filtreleri:** Sol iş listesinde `/` (`REF`) kayıtları varsayılan olarak gizlenir (`/` Göster kutucuğu ile açılabilir); şema üst çubuğuna da pembe `/` kartlarını tek tıkla gizleme/gösterme kutucuğu eklendi.

## [v0.20.0] - 2026-12-22
### Eklendi / İyileştirildi
- **CA-7 `/JCL` Beraber Çalışmaz Ayrımı (`app/ca7/`):** `/` önekli negatif bağımlılıkların normal ön şartlardan ayrılması, görsel şema ve şablonlarda ayrı gösterimi.
- **CA-7 İlk / Son İş Odaklama ve Çift Tıkla Merkez İş (`app/ca7/sema.py`, `app/ui/sayfalar/ca7.py`):** Akış şemasında ilk/son işe tek tıkla odaklanma ve herhangi bir iş kartına çift tıklayarak o işi merkez iş yapma.
- **Otomatik Windows `.exe` Derleme ve GitHub Release (`.github/workflows/release-windows.yml`):** Etiket (`v*`) push edildiğinde Windows runner üzerinde PyInstaller + Inno Setup 6 ile kurulum `.exe`, portable `.zip` ve `SHA256.txt` otomatik üretilip GitHub Releases sayfasına eklenir.
- **CI Test Düzeltmesi (`.github/workflows/test.yml`):** Ubuntu runner'da `PySide6.QtGui` için `libegl1` / `libgl1` / `libxkbcommon0` ve `QT_QPA_PLATFORM=offscreen` desteği eklendi.

## [v0.19.0] - 2026-12-19
### Eklendi
- **Uygulama Logosu (`assets/`):** Buz mavisi kalkan ve "SAO" monogramlı logo; pencere/görev çubuğu ikonu ve `.exe` ikonu olarak bağlandı (`logo.png`, `logo.ico`).
- **Windows `.exe` Paketleme (`SAO_Rapor_Yoneticisi.spec`, `build_exe.bat`):** PyInstaller `onedir`, konsolsuz paket; gereksiz Qt modülleri hariç tutuldu.
- **Türkçe Kurulum Sihirbazı (`kurulum.iss`, `kurulum_bilgi.txt`):** Uygulamanın içeriğini tanıtan karşılama ekranı, kurulum klasörü seçimi (varsayılan `%LOCALAPPDATA%\Programs`, yönetici yetkisi gerekmez), masaüstü kısayolu, kaldırıcı ve kaldırmada veri silme sorusu (varsayılan: koru).
- **Taşınabilir (Portable) Sürüm:** Kurulum gerektirmeyen `.zip`; `portable.txt` bulunduğunda veriler `.exe` klasöründe tutulur.
- **`kurulum/` Klasörü:** Kurulum `.exe`, portable `.zip` ve `SHA256.txt` dosyaları repoda bu klasörde yer alır.

### Değiştirildi
- **Veri Kökü (`app/veritabani/sabitler.py`):** Paketlenmiş sürümde `data/`, `yedekler/`, `logs/` ve `cikti_raporlar/` kurulu sürümde `%LOCALAPPDATA%\SAO_Rapor_Yoneticisi`, portable sürümde `.exe` klasörüne yazılır. Kaynaktan çalıştırma değişmedi.
## [v0.18.0] - 2026-12-19
### Eklendi
- **CA-7 Sabit Dosya & Delta Senkronizasyon (`app/ca7/db.py`, `app/ui/sayfalar/ca7.py`):**
  - `ca7_ayarlar` tablosuyla kalıcı **Sabit Dosya Seç** yolu ve **`Senkronize Et`** butonu (`QThread` arka planda).
  - İçerik imzası karşılaştırması: aynı iş/saat/bağlantı **değiştirilmez**, yeni/değişen kayıtlar **güncellenir**.
  - Önceki dosyada olup yeni dosyada olmayan iş ve bağlantılar silinmek yerine **`Silinen Akışlar`** tablosuna ve sekmesine (`ca7_silinen_akislar`) taşınır.
- **`Veriyi Temizle` Butonu:** Onay sonrası yalnızca `data/sao_ca7.db` içeriğini temizler.
- **Çoklu `SCHID` Filtresi:** Aynı işin farklı `SCHID` (`001`, `002`, `003`...) tanımlarında farklı ön şart/devam akışlarını ayrı ayrı görüntülemek için üstte **`SCHID Filtre`** açılır kutusu eklendi.
- **Broadcom CA-7 Çoklu-SCHID Örnek Verisi:** `ornek_veriler/ca7_coklu_schid_ornek.txt` (`PAYR100`, `ACCTCC01`, `WKLYPREP`, `WKLYAUDT`, `EOMPREP1`, `EOMCLOSE`).
- **Testler:** `test_senkronize_et_delta_ve_silinenler` ve `test_coklu_schid_farkli_akis` eklendi (**30/30 OK**).

## [v0.17.3] - 2026-12-19
### İyileştirildi
- **CA-7 Zamanlama Paneli Aynı Pencerede (`app/ui/sayfalar/ca7.py`):** Seçili işin **`SCHEDULES`** tablosu (`SCHID`, `STARTM`, `SUBTM`, `DOTM`, `LEADTM`, `Tekrar`, `Periyot`, `Gün / Ay`) doğrudan **`Akış Şeması (Görsel)`** sekmesinin altına (dikey `QSplitter` ile) alındı; sekme başlığındaki mnemonic hatası da temizlendi (**`İş Künyesi`**).

## [v0.17.2] - 2026-12-19
### Değiştirildi
- **Seçenek 2 Modern Sidebar (`app/ui/sidebar.py`, `app/themes.py`):** Seçenek 1 yerine Grafana / Supabase tarzı sabit `248px` sidebar'a geçildi:
  - Menü içi anlık arama kutusu (`Menüde ara...`)
  - 4 grup başlığı (*GENEL*, *OPERASYON*, *ENVANTER*, *SİSTEM*)
  - Aktif öğede solda parlak vurgu çubuğu (`border-left`) ve canlı rozetler (*Eşleşmemiş JCL*, *Anomali %50+*)
  - Alt kısımda canlı **Sistem Durum Kartı** (`Ana DB` boyutu/modu, `CA-7 DB` boyutu ve kullanıcı adı).

## [v0.17.1] - 2026-12-19
### Eklendi
- **Seçenek 1 Modern Sidebar (`app/ui/sidebar.py`):** Daraltılabilir (`244px ↔ 66px`) ikon raylı, 4 grup başlıklı (*GENEL*, *OPERASYON*, *ENVANTER*, *SİSTEM*) ve canlı rozetli (*Eşleşmemiş JCL*, *Anomali %50+*) yeni yan menü eklendi. Mevcut tüm `self.menu.setCurrentRow(...)` çağrılarıyla tam uyumlu.

## [v0.17.0] - 2026-12-19
### Eklendi / İyileştirildi
- **Admin Dashboard V30 Tasarımı (`app/ui/admin_bilesenler.py`, `app/ui/sayfalar/ana_sayfa.py`):** 2 sütunlu modern yönetim paneli düzeni:
  - **Sol ana sütun (%70):** 4 tıklanabilir KPI kartı, gradient dolgulu pürüzsüz **Aylık Hata Trendi** alan/çizgi grafiği (`MiniAlanTrendWidget`), 8 tek tık **Hızlı İşlem** ve **Son 8 İşlem Logu**.
  - **Sağ sabit özet paneli (%30):** **JCL Sahiplik Hedefi** yarım daire gradient göstergesi (`YarimGaugeWidget` + kategori kırılımı + hızlı aksiyon), **Öne Çıkan Anomaliler (%50+)** ve **Sistem Sağlığı & Depolama**.
- **Mnemonic Alt Çizgi Düzeltmesi:** `QGroupBox` / `QPushButton` başlıklarındaki `&` karakterleri `&&` olarak düzeltildi (`JCL & Ekip`, `Excel & Trend`, `Sistem Sağlığı & Depolama`).

## [v0.16.0] - 2026-12-19
### Eklendi
- **Admin Ana Sayfa (`app/ui/sayfalar/ana_sayfa.py`):** Uygulama açılış ekranı (1. sayfa / toplam 10 sayfa) olarak tam bir yönetim paneli eklendi:
  - Kullanıcı, tarih/saat, sürüm ve tema bilgili karşılama şeridi
  - **6 tıklanabilir KPI kartı:** Yüklü Dönem, JCL Envanteri (sahiplik oranı), Tanımlı Ekip, Eşleşmemiş JCL (çakışma sayısı), CA-7 İş Sayısı (`data/sao_ca7.db`), Anomali Uyarısı (`%50+` artış)
  - **8 Hızlı İşlem kısayolu** ve **Sistem Sağlığı & Depolama** özeti (Ana DB + CA-7 DB boyutu, yedek sayısı, CPU/RAM)
  - Alt bölümde **Son 8 İşlem Logu** (renkli seviye rozetleri) ve **Öne Çıkan Anomaliler** tablosu.
- **İndeks Güncellemesi:** `main_window.py` ve `genel_bakis.py` içindeki tüm menü kısayol indeksleri yeni sayfa sırasına göre güncellendi.

## [v0.15.0] - 2026-12-19
### Eklendi / Düzeltildi
- **Yeni Tema Paletleri (`app/themes.py`):** **Arctic Ice** (`#0B2A3D`, `#104E6F`, `#1E7EA0`, `#4DB6D6`, `#A9E4F7`, `#E6F8FF`) ve **Cyber Lime** (`#0B1405`, `#1F3D0D`, `#4A7C0E`, `#8FD728`, `#C7F45B`, `#EAFED6`) temaları eklendi. Sol menüdeki tema butonu **4'lü Tema Seçici (`QComboBox`)** ile değiştirildi.
- **Tüm Sayfa ve Grafiklerde Tam Tema Uyumu:** `koyu_tema_mi()` yardımcısıyla *Genel Bakış*, *Raporlar*, *Analiz* grafikleri (koyu temada siyah kalan JCL/değer yazıları düzeltildi), *Kullanım Kılavuzu* (4 temaya özel dinamik HTML/CSS) ve *CA-7 Görsel Akış Şeması* anlık güncellenir.
- **CA-7 Şemada Seçili İşe Odaklanma (`app/ca7/sema.py`):** Büyük zincirlerde (8+ kart) açılışta otomatik olarak **seçili işin kartına `%100` odaklanılır** (`Seçiliye Odaklan` butonu eklendi).
- **SQL Konsolu Kolaylıkları (`app/ui/sayfalar/veritabani.py`):** **Hızlı SQL Şablonu** açılır kutusu, **Seçili Tablo Şeması** butonu ve seçili tablonun **canlı sütun listesi** eklendi.

## [v0.14.3] - 2026-12-19
### Eklendi / İyileştirildi
- **Fare Tekerleği ile Yakınlaştır/Uzaklaştır (`app/ca7/sema.py`):** Görsel akış şemasında `_ZoomGraphicsView` ile imleç merkezli mouse wheel zoom eklendi; `−` / `+` butonları genişletildi.
- **Büyük Zincir Optimizasyonu (`app/ca7/graf.py`, `app/ca7/db.py`):** 248 iş / 117 seviye derinlikli zincirlerde üstel patlamayı önleyen `acilanlar` önbelleği ve `maks_derinlik=300` eklendi (`kesildi=False`).
- **CA-7 LJOB 12 Sütun Ayrıştırma & İş Künyesi (`app/ca7/parser.py`, `app/ca7/db.py`, `app/ui/sayfalar/ca7.py`):** Başlık satırındaki tüm alanlar (`JOB`, `JCL ID`, `MEMBER`, `SYSTEM`, `USER ID`, `MAIN ID`, `PROSE`, `SCHED`, `STEPS`, `DDS`, `RUNS`, `LAST-RUN` Jülyen → okunabilir tarih) ayrıştırılıp **`İş Künyesi & Saatler`** sekmesinde gösteriliyor.
- **Kullanım Kılavuzu Sayfası (`app/ui/sayfalar/kilavuz.py`):** Sol menüye 9. sayfa olarak eklendi (tüm sayfalar, DB yolları, CA-7 12 sütun açıklaması, şema kısayolları ve ayrıştırılan rapor alanları).
- **Büyük Test Verisi:** `ornek_veriler/ca7_buyuk_zincir_test.txt` (248 iş, 294 bağlantı, 117 seviye).
- **Testler:** `test_buyuk_zincir_kesilmeden_acilir` ve `test_ljob_12_sutun_ve_julyen_tarih` eklendi (**28/28 OK**).

## [v0.14.2] - 2026-12-19
### Eklendi / İyileştirildi
- **Görsel CA-7 Akış Şeması (`app/ca7/sema.py`):** PySide6 `QGraphicsView` ile soldan sağa (**Ön Şartlar → Seçili İş → Devamındaki İşler**) kart ve kavisli ok tabanlı akış şeması eklendi:
  - Her kartta Job Adı, Çalışma Saatleri ve renk kodlu Tür/Seviye/Durum rozeti (`Ön Şart` kehribar, `Seçili İş` mavi, `Devam` yeşil, `XPJ` mor, `Dış/REF` gri, `Döngü` kırmızı).
  - Zoom (`+`, `−`, `%100`, `Sığdır`), sürükleyerek gezinme, karta çift tıklayarak odaklanma ve **Şemayı PNG Kaydet**.
- **Daha Ferah Ağaç Listesi (`app/ui/sayfalar/ca7.py`):** Ön şart ve devam ağaçları yan yana sıkışık düzenden **alt alta** düzene alındı ve başlık/saat kesilmeleri giderildi.

## [v0.14.1] - 2026-12-19
### İyileştirildi / Eklendi
- **Daha Okunaklı CA-7 Ağaçları (`app/ui/sayfalar/ca7.py`):** Ön şart ve devamındaki işler ağaçları 3 sütunlu hale getirildi (`Seviye / Job Adı`, `Çalışma Saatleri`, `Tür / Durum`), kök düğüm kalın yapıldı ve `XPJ` (mavi), `REF` (gri), `DÖNGÜ` (kırmızı) renk kodları eklendi.
- **Akış Şablonu Dışa Aktarma (`app/ca7/sablon.py`):** Seçili job'un tam derinlikli ön şart + devam akışı ve çalışma saatleri için:
  - **`Akış Şablonu` sekmesi:** `├─ / └─` hiyerarşik `Consolas` metin şablonu + **Şablonu Kopyala**, **Metin (`.txt`) Kaydet** ve arka planda **Excel (`.xlsx`) Şablon** (4 sekmeli: *Özet*, *Ön Şart Ağacı*, *Devam Ağacı*, *Çalışma Saatleri*).
- **Testler:** `test_akis_sablon_metin_ve_excel` eklendi (**26/26 OK**).

## [v0.14.0] - 2026-12-19
### Eklendi
- **Faz 2 — IBM CA-7 İş Akışı Analizi (`app/ca7/`):** Ana rapor veritabanından tamamen izole **`data/sao_ca7.db`** veritabanı üzerinde çalışan yeni modül eklendi:
  - `app/ca7/parser.py`: Gerçek IBM CA-7 `LJOB` çıktısını (`SCHEDULES`, `REPEAT`, `WEEKLY/MONTHLY`, `REQUIREMENTS`, `SUCCESSOR JOBS`, `/` önekli dış job'lar ve `XPJ` işler) ayrıştırır.
  - `app/ca7/graf.py`: Döngü korumalı, **sonuna kadar açılan tam derinlikli** ön şart ve devamındaki işler ağacını oluşturur.
  - `app/ca7/db.py`: Thread-safe (`RLock`) + `WAL` destekli izole `CA7Veritabani` sınıfı (`ca7_yuklemeler`, `ca7_isler`, `ca7_zamanlamalar`, `ca7_bagimliliklar`).
- **Yeni Sayfa — CA-7 İş Akışları (`app/ui/sayfalar/ca7.py`):** Sol menüye 8. sayfa olarak eklendi:
  - `.txt` dosyalarını `QThread` ile arka planda `data/sao_ca7.db`'ye yükleme (temizle veya birleştir).
  - Arama, *Sadece Aktif*, *Sadece Bağımlı* filtreleri ve iş tablosunda başlangıç/hedef saat özeti.
  - Yan yana **Ön Şart Ağacı (Sonuna Kadar)** ve **Devamındaki İşler Ağacı (Sonuna Kadar)** (`expandAll`, her satırda çalışma saatleri, döngü uyarısı, çift tıklayınca odaklanma).
  - **Çalışma Saatleri** sekmesi (`SCHID`, `STARTM`, `SUBTM`, `DOTM`, `LEADTM`, `REPEAT`, `WEEKLY/MONTHLY`).
- **Örnek Test Verisi (`ornek_veriler/ca7_test_akisi.txt`):** Gerçek `hb-ng.txt` formatında 6 seviyeli zincir, paralel dallar, `/` önekli dış iş, `REPEAT`, `MONTHLY`, `XPJ` ve döngü testi içeren kapsamlı örnek veri.
- **Testler (`tests/test_ca7.py`):** 5 yeni CA-7 testi eklendi (**toplam 25/25 OK**).

## [v0.13.2] - 2026-12-19
### Düzeltildi
- **Kritik Yol Hatası (`app/veritabani/sabitler.py`):** Modülerleştirme sonrasında bir klasör derine inen `PROJE_KOKU` ifadesi `parent.parent` yerine `parent.parent.parent` olarak düzeltildi. Uygulamanın `app/data/sao_rapor.db` yerine asıl `data/sao_rapor.db` dosyasını açması garanti altına alındı ve regresyon testi eklendi.
- **Yanlış Konumlu Klasörler:** Hata sonucu oluşan `app/data/`, `app/yedekler/` ve `app/logs/` klasörleri kullanıcı onayıyla temizlendi.

### Eklendi
- **Veritabanı Yönetimi Sayfası (`app/ui/sayfalar/veritabani.py`):** Sol menüye 7. sayfa olarak tam yetkili DB yönetim ekranı eklendi:
  - Aktif DB tam yolu, dosya boyutu, SQLite/şema sürümü, `journal_mode`, **Klasörü Aç** ve **Yenile** butonları
  - Tüm tablolar ve satır sayıları özeti
  - Arama, satır limiti (`100 / 250 / 500 / 1000`), çift tıklayarak hücre düzenleme, **Satır Ekle** ve **Seçili Satırı Sil**
  - **Tam Yetkili SQL Konsolu** (`SELECT/PRAGMA/EXPLAIN/WITH` ve onay + otomatik yedek korumalı değişiklik sorguları)
- **Testler:** `test_proje_koku_ve_varsayilan_db_yolu` ve `test_veritabani_yonetimi_tam_yetkili` eklendi (**20/20 OK**).

## [v0.13.1] - 2026-12-19
### Düzeltildi / Sertleştirildi
- **Thread-Safe SQLite Erişimi (`app/db.py`):** `Veritabani` sınıfına `threading.RLock()` eklendi. Arka plan `QThread` işçilerinin aynı veritabanı nesnesi üzerinden eşzamanlı loglama ve yazma yaparken `database is locked` hatası üretmesi önlendi.
- **Genişletilmiş Birim Testleri (`tests/test_temel.py`):** Eşzamanlı 4 thread yazma testi, `dashboard_verileri` çoklu ay / dönem seçimi / olmayan dönem testleri, boş veritabanı `anomali_ozeti` testi ve çakışma çözmenin her iki dalı (`yeni_ekibi_uygula=True/False`) eklendi (**18/18 OK**).
- **PDF Doğrulaması:** `QTextDocument` + `QPrinter` ile headless ortamda gerçek PDF üretimi doğrulandı (`PDF_URETIM_OK`, 3.441 bayt).

## [v0.13.0] - 2026-12-19
### Değiştirildi
- **Modüler Veritabanı Mimarisi (`app/veritabani/`):** `app/db.py` (1.669 satır) geriye dönük tam uyumlu ince bir giriş noktasına (**161 satır**) indirildi ve sorumluluklarına göre 5 mixin/yardımcı modüle bölündü:
  - `sabitler.py` (56 satır) — sabitler, `simdi_str` ve SHA-256 özet hesabı
  - `envanter.py` (333 satır) — ekip, JCL envanteri, eşleşmemiş JCL, desen atama ve ekip çakışma işlemleri
  - `yukleme.py` (246 satır) — dönem kontrolü, `1e1` aynı veri tespiti, hatalı/uzun veri yükleme ve okuma
  - `analiz.py` (853 satır) — dashboard, trend, kronik hata, darboğaz, dönem karşılaştırma ve anomali özeti
  - `sistem.py` (142 satır) — ayarlar, işlem logları, özet istatistikler ve otomatik/manuel yedekleme
- **`dashboard_verileri()` Bölünmesi:** `app/veritabani/analiz.py` içindeki ~330 satırlık metot; `_dashboard_kategori_dagilimi`, `_dashboard_coklu_ay`, `_dashboard_donem_sec`, `_dashboard_tek_hatali` ve `_dashboard_tek_uzun` alt yardımcı metodlarına ayrıldı.
- **Kalan Arka Plan İşleri (`QThread`):**
  - Trend PDF dışa aktarma (`app/ui/sayfalar/raporlar.py`) — widget `grab()` ana thread'de alınıp HTML/PDF yazımı `_arka_planda_calistir` ile arka plana taşındı.
  - Toplu rapor DB kaydı (`app/ui/sayfalar/veri_yukleme.py` — `_kuyrugu_kaydet`) arka plana taşındı; işlem süresince kaydet butonu devre dışı bırakılıyor.
  - Envanter içe aktarma ve eşleşmemiş JCL toplu kaydetme (`app/ui/sayfalar/envanter.py`) arka plana taşındı.

## [v0.12.0] - 2026-12-19
### Eklendi
- **Anomali / Eşik Uyarı Kartı (Genel Bakış):** `app/db.py` içine `anomali_ozeti(esik_yuzde=50.0)` metodu eklendi. Önceki aya göre hata sayısı veya çalışma süresi `%50` ve üzeri artan işler *Genel Bakış* ekranında uyarı kartı olarak gösterilir ve tek tıkla *Analiz* sekmesine yönlendirir.
- **GitHub Actions CI (`.github/workflows/test.yml`):** Her `push` ve `pull_request` sonrasında Python 3.13 üzerinde `unittest` paketini otomatik çalıştıran iş akışı eklendi.
- **Genişletilmiş Birim Testleri:** `tests/test_temel.py` içine `anomali_ozeti`, `dashboard_verileri`, `trend_verileri`, `donem_karsilastirma`, `ortalama_sure_darbogazlari`, `birebir_ayni_var_mi` (SHA-256), gerçek `.xlsx` üretim ve geçersiz uzantı güvenlik testleri eklendi (14/14 OK).

### Değiştirildi
- **Arka Plan Dosya Analizi (`veri_yukleme.py`):** Çoklu dosya eklerken çalışan `rapor_dosyasi_analiz_et` döngüsü `IsParcacigi` (`QThread`) üzerine taşındı.
- **Import Temizliği:** `app/ui/sayfalar/*.py` modüllerindeki kullanılmayan import satırları AST taraması ile temizlendi.
- **Hata Yönetimi:** `main_window.py` (`closeEvent`) ve `perf.py` içindeki sessiz `except Exception: pass` blokları iyileştirildi (uyarı logu / spesifik hata türleri).

## [v0.11.0] - 2026-12-19
### Eklendi
- **Arka Plan İş Parçacığı (`app/ui/worker.py`):** Genel amaçlı `IsParcacigi(QThread)` sınıfı ve `AnaPencere._arka_planda_calistir()` yardımcısı eklendi. Envanter, Hatalı İşler, Uzun Süren İşler ve Trend Excel dışa aktarma işlemleri artık arayüzü dondurmadan arka planda çalışır.

### Değiştirildi
- **Sayfa Bazlı Modüler Mimari (`app/ui/sayfalar/`):** `app/ui/main_window.py` **2.879 satırdan 455 satıra** indirildi ve 6 temiz mixin modülüne bölündü:
  - `genel_bakis.py` (349 satır)
  - `veri_yukleme.py` (468 satır)
  - `envanter.py` (653 satır)
  - `raporlar.py` (667 satır)
  - `loglar.py` (200 satır)
  - `analiz.py` (436 satır)

## [v0.10.0] - 2026-12-19
### Eklendi
- **Yerel Git Deposu:** Proje için `git init` başlatıldı, `.gitignore` büyük/geçici dosyaları (`ornek_veriler/`, `*.xlsx`, `*.pdf`, `*.jpg`, `.env`) dışarıda bırakacak şekilde güncellendi ve `v0.9.1` temel etiketi oluşturuldu.
- **Birim Testleri (`tests/test_temel.py`):** Sıfır ek paket ile yerleşik `unittest` tabanlı test paketi eklendi (Excel formül enjeksiyonu koruması, dönem/tür algılama, DB şema/indeks/WAL, ekip desen atama, çakışma çözümü, kronik işler ve yedek rotasyonu — 10/10 OK).
- **Veritabanı İyileştirmeleri (`app/db.py`):**
  - `PRAGMA journal_mode = WAL`, `PRAGMA synchronous = NORMAL` ve `timeout=10.0` eklendi.
  - Birleşik ve yardımcı SQL indeksleri eklendi (`idx_hatali_donem_jcl`, `idx_uzun_donem_jcl`, `idx_donem_tur_donem`, `idx_cakisma_jcl`).
  - `PRAGMA user_version = 2` ile şema sürüm takibi başlatıldı.
  - `yedek_rotasyonu_uygula()` eklendi; `otomatik_yedek_al()` artık yalnızca `otomatik_*.db` dosyalarından en yeni 15 yedeği tutar (manuel yedeklere dokunmaz).
- **Kullanıcı Tercihi Hatırlama:** Pencere boyutu, tam ekran durumu ve `Excel Maks. JCL` limiti `ayarlar` tablosunda kalıcı olarak saklanıp açılışta geri yüklenir.
- **Tablo Sağ Tık Menüleri:** Tüm JCL tablolarına (`tbl_envanter`, `tbl_eslesmemis`, `tbl_cakismalar`, `tbl_rapor`, `tbl_kronik`, `tbl_darbogaz`, `tbl_delta`) *JCL Adını Kopyala*, *Seçili Satırı Kopyala* ve *Trend Analizinde Aç* aksiyonları eklendi.

### Değiştirildi
- **Modülerleştirme (`app/ui/bilesenler.py`):** Ortak tablo yardımcıları (`_tablo_hazirla`, `_SiraliTabloItem`, `_tablo_doldur`) ve diyalog/sürükle-bırak bileşenleri (`KaydirilabilirMesajPenceresi`, `DosyaSurukleAlani`, `EkipDuzenleDialog`, `JclAtamaDialog`) `app/ui/main_window.py` dosyasından ayrı modüle taşındı.

### Düzeltildi
- **Türkçe `İ` Dönem Algılama Hatası (`app/parsers.py`):** `_metin_sadelestir()` içinde `deger.lower().translate(ceviri)` sırası büyük noktalı `İ` karakterinde birleştirici nokta (`i\u0307`) ürettiği için `NİSAN` gibi ay adları algılanamıyordu. Sıra `deger.translate(ceviri).lower()` olarak düzeltildi.

## [v0.9.1] - 2026-12-19
### Eklendi
- **JCL Envanteri Filtreleri:** Arama kutusunun yanına seçilebilir **`Ekip:`** ve **`Kategori:`** açılır filtreleri eklendi.

### Değiştirildi
- **JCL Envanteri Sadeleştirme:** `Açıklama` sütunu tablodan kaldırıldı.
- **Genel Bakış:** `Yüklü Rapor Dönemleri` tablosu ana ekrandan kaldırıldı (Veri Yükleme ekranında mevcut).
- **Menü ve Başlık:** `"Çoklu Veri Yükleme"` sekmesi ve başlığı **`"Veri Yükleme"`** olarak güncellendi.

### Düzeltildi
- **Trend `Seçimi Temizle`:** Artık JCL/Ekip seçimiyle birlikte `Trend Aralığı` filtresini de `Tümü` olarak sıfırlar.

## [v0.9.0] - 2026-12-19
### Eklendi
- **Excel Maksimum JCL Limiti:** **Raporlar ve Excel Çıktı** sayfasına `Excel Maks. JCL:` seçicisi (`Hepsi`, `50`, `100`, `200`, `500`) eklendi; hem Hatalı İşler hem Uzun Süren İşler Excel çıktıları bu limite göre üretilir.
- **Birden Fazla Ekip (Çakışma) Tespiti ve Yönetimi:** `app/db.py` içine `jcl_ekip_cakismalari` tablosu ve tespit/çözüm metodları eklendi. Yükleme sırasında mevcut envanterden farklı bir ekip adı gelirse uyarı verilir ve kayıt **JCL ve Ekipler → Birden Fazla Ekip (Çakışmalar)** sekmesinde listelenir (`Mevcut Ekibi Koru` / `Yeni Ekibi Uygula`).

### Değiştirildi
- **Menü ve Başlık:** `"Envanter ve Ekipler"` sekmesi ve sayfa başlığı **`"JCL ve Ekipler"`** olarak güncellendi.
- **Çoklu Veri Yükleme → Yüklü Dönemler:** Başlığa toplam dönem sayısı eklendi, alan yüksekliği artırıldı (`splitter: [200, 340]`) ve `Rapor Türü` / `Kaynak Dosya` sütun genişlikleri kırpılmayacak şekilde ayarlandı.

## [v0.8.2] - 2026-12-19
### Eklendi
- **PDF & Excel Trend Grafikleri:** PDF çıktısına her iki trend panelinin PNG görselleri (base64 `<img>`) ve Excel çıktısına `openpyxl` `LineChart` (Hata Sayısı ve Çalışma Süresi) çizgi grafikleri eklendi.
- **Analiz Dönem Pencereleri:** *Kronik Hatalı İşler* ve *Ortalama Süre / Darboğazlar* sekmelerine `Tüm Zamanlar`, `Son 3/6/9/12/24 Ay` toplu dönem seçenekleri eklendi (`app/db.py` → `ortalama_sure_darbogazlari(..., son_ay=...)`).

### Düzeltildi
- **En Az Tekrar Seçici:** Tema QSS'i nedeniyle okları bozulan `QSpinBox` yerine net ve tek tıkla çalışan `QComboBox` (`1 Ay` – `24 Ay`) eklendi.
- **JCL / Ekip Trend Sekmesi Düzeni:** Çoklu seçim kutuları (`maximumHeight: 200`) sınırlandırılarak üstteki gereksiz boşluk kaldırıldı ve alt aylık tablo görünür hale getirildi.

## [v0.8.1] - 2026-12-19
### Eklendi
- **JCL / Ekip Trend Analizi Export:** Seçili trend analizini formüllü **Excel (`.xlsx`)** ve PySide6 yerleşik **`PDF`** olarak dışa aktarma butonları ile alt aylık özet tablosu eklendi.

### Düzeltildi
- **İşlem Logları Satır Yüksekliği:** `tbl_loglar` tablosunda bazı satırların aşırı genişlemesine neden olan `WordWrap` + `resizeRowsToContents()` kaldırıldı; sabit `28 px` satır yüksekliği uygulandı.
- **Kronik Hatalı İşler Filtresi ve Grafiği:** `En Az Tekrar (Ay, 1–24)` kutusu genişletildi ve üst grafik çubukları toplam hata sayısına göre büyükten küçüğe sıralandı.
- **Trend X Ekseni Çakışması:** `Kas 26Ara 26` gibi birbirine değen etiketler en az `48 px` boşluk kuralıyla ayrıldı; trend grafikleri dengeli yüksekliğe alındı.

## [v0.8.0] - 2026-12-19
### Eklendi
- **15 Dakikalık Uygulama Kaynak Logu (`QTimer`):** Uygulamanın kendi sürecine ait CPU, RAM ve I/O özeti yalnızca açılışta ve açık olduğu sürece her 15 dakikada bir kaydedilir.
- **Genel Bakış Çoklu Ay Seçimleri:** Hem `Dönem:` hem `Trend Aralığı:` açılır listelerine `Son 3 Ay`, `Son 6 Ay`, `Son 9 Ay`, `Son 12 Ay (1 Yıl)` ve `Son 24 Ay (2 Yıl)` seçenekleri eklendi.
- **Raporlar → JCL / Ekip Trend Analizi Sekmesi:** Arama kutulu, çoklu seçim destekli (`Ctrl`/`Shift`) JCL ve Ekip listeleri, `3-6-9-12-24 Ay / Tümü` aralığı ve yan yana hata / çalışma süresi trend grafikleri eklendi.

### Düzeltildi
- **Menü Geçiş Gecikmesi:** `_sayfa_degisti` içinde her sekme tıklamasında tüm veritabanı ve grafiklerin baştan yenilenmesine neden olan gereksiz `tum_verileri_yenile()` çağrısı kaldırıldı; menü geçişleri anlık hale getirildi.

## [v0.7.0] - 2026-12-19
### Eklendi
- **Kullanıcı & Kaynak Loglaması (`app/perf.py`):** Standart kütüphane ve Windows API ile uygulamayı açan kullanıcı (`kullanici@bilgisayar`), CPU süresi (`s`), RAM (`MB`) ve I/O okuma/yazma (`MB`) değerleri başlangıç loglarına ve Genel Bakış alt bilgi çubuğuna eklendi.
- **Genel Bakış Trend Tarih Filtresi:** Trend panellerinin üstüne `Trend Aralığı` (`Tümü`, `Son 6 Ay`, `Son 12 Ay`, `Özel Tarih`) ile `Başlangıç` / `Bitiş` dönem seçicileri eklendi.
- **Analiz (COBIT DS13 / ITIL) Grafikleri ve Filtreleri:** Her 3 alt sekmeye kısa Türkçe açıklama ve üst `GrafanaBarPanel` grafiği eklendi; Dönem Karşılaştırma sekmesine `Durum` filtresi eklendi.

### Düzeltildi
- **Sorgu Performansı (~120x Hızlanma):** `app/db.py` içinde `UPPER(...)` JOIN nedeniyle `jcl_envanter` tablosunun her satırda taranması engellendi (`_envanter_haritasi` sözlüğü): `kronik` `775.7ms → 6.5ms`, `darbogaz` `49.3ms → 1.6ms`, `delta` `77.0ms → 2.2ms`.
- **Trend X Ekseni Etiketleri:** `OCAK 20`, `MAYIS 2` şeklinde kesilen etiketler `Oca 25`, `May 25`, `Ara 26` biçimine düzeltildi.
- **Analiz Varsayılan Sıralaması:** *Kronik* (`Tekrar (Ay)` azalan), *Darboğazlar* (`Ort. Süre` azalan) ve *Dönem Karşılaştırma* (`Yeni Giren → Artan → Azalan → İyileşen → Aynı`) sıralamaları düzeltildi.

## [v0.6.0] - 2026-12-19
### Eklendi
- **Aylık Trend Grafikleri (`GrafanaLinePanel`):** `app/ui/charts.py` içine alan dolgulu, kesikli ortalama çizgili ve fare ipuçlu (hover tooltip) `Aylık Toplam Hata Trendi` ve `Aylık Toplam Çalışma Süresi Trendi` grafikleri eklendi.
- **Önceki Aya Göre Değişim (`%`) & Sahiplik Oranı (COBIT DS13):** Genel Bakış panel alt başlıklarına bir önceki döneme göre yüzdelik değişim (`▲/▼ %`) ve ekibi tanımlı JCL oranı (`Sahiplik: %XX.X`) eklendi.
- **Çubuk Grafik Hover İpuçları:** Yatay çubuk grafiklerde (`_BarCanvas`) fare üzerine gelindiğinde tam etiket, değer ve grafik içi pay (`%`) gösteriliyor.
- **Analiz (COBIT DS13 / ITIL) Sayfası:** Sol menüye 3 alt sekmeli yeni analiz ekranı eklendi:
  - *Kronik Hatalı İşler (Problem):* Dönem penceresi (`Tümü`, `Son 3/6/12 Ay`) ve en az tekrar filtresiyle tekrarlayan arıza adayları.
  - *Ortalama Süre / Darboğazlar (Kapasite):* `sure_dakika / calisma_sayisi` oranına göre en ağır çalışan JCL'ler.
  - *Dönem Karşılaştırma (Yeni / İyileşen):* Seçili dönemle önceki dönemin JCL bazlı fark analizi (`Yeni Giren`, `İyileşen`, `Artan`, `Azalan`, `Aynı`).

## [v0.5.3] - 2026-12-19
### Güvenlik ve Düzeltmeler
- **Excel Formül Enjeksiyonu Koruması:** `app/exporters.py` içinde `=`, `+`, `-`, `@`, sekme ve satır başı ile başlayan dış kaynaklı metin değerleri `_excel_guvenli_deger` ile etkisizleştirildi.
- **Dosya ve Veri Sınırı Kontrolleri:** `app/parsers.py` içine uzantı (`.txt`, `.xlsx`, `.csv`), sembolik bağlantı reddi, `25 MB` boyut sınırı, `100.000` satır sınırı ve sayısal aralık (`0..10.000.000`) doğrulaması eklendi.
- **SQLite Güvenlik Sertleştirmesi:** `app/db.py` bağlantılarında `PRAGMA trusted_schema = OFF` etkinleştirildi.
- **Sıralanmış Tabloda Güvenli Dönem Silme:** `_secili_donemi_sil` satır indeksi yerine seçili satırın `donem` (`UserRole`) ve `rapor_turu` bilgisiyle doğru kaydı bulacak şekilde düzeltildi.

## [v0.5.2] - 2026-12-19
### Eklendi
- **Genel Bakış Dönem Seçici:** Üst çubuğa eklenen `Dönem` açılır listesi ile yüklü tüm dönemler arasından seçim yapılarak grafik panelleri anında güncellenebilir.
- **Metni Kopyala Butonu:** `KaydirilabilirMesajPenceresi` pencerelerine özet ve detay metnini tek tıkla panoya kopyalayan `Metni Kopyala` butonu eklendi.

### Düzeltildi
- **Kronolojik Dönem Sıralaması:** **Yüklü Rapor Dönemleri** ve **Yüklü Dönemler** tabloları Türkçe ay adına göre alfabetik değil, `_SiraliTabloItem` ile `YYYY-MM` kronolojik anahtarına göre sıralanacak şekilde düzeltildi.

## [v0.5.1] - 2026-12-19
### Düzeltildi
- **Toplu Yükleme Tamamlandı** ve **1e1 Aynı Veri Uyarısı** pencereleri, çok sayıda dosya yüklendiğinde ekran dışına taşmayacak şekilde kaydırılabilir (`QPlainTextEdit`) ve ekran boyutuna göre sınırlandırılmış geniş `KaydirilabilirMesajPenceresi` (`QDialog`) bileşeniyle değiştirildi.

## [v0.5.0] - 2026-12-19
### Eklendi
- **1e1 Aynı Veri Tespiti:** Yüklenen dosyanın dönem+tür+tüm satırlarının kanonik SHA-256 özeti (`veri_ozeti`) veritabanındaki mevcut kayıtla **birebir eşitse** kuyrukta uyarı gösterilir ve yükleme sırasında onay sorulur; farklı tek bir değer bile varsa normal yükleme devam eder.
- **Otomatik Veritabanı Yedeği:** Toplu veri yükleme ve envanter içe aktarma işlemleri öncesinde `yedekler/` klasörüne otomatik zaman damgalı SQLite yedeği alınır ve loglanır.
- **24 Aylık Karmaşık Test Verisi:** `ornek_veriler/test_24_ay/` klasöründe 2025–2026 dönemlerine ait **72 dosya** (50–500 JCL, karışık `.TXT` ve `.xlsx`, tekrar eden JCL'ler ve `ORNEK*` desen grubu).

## [v0.4.1] - 2026-12-19
### Eklendi
- **Eşleşmemiş JCL'ler** desen kutusuna (`ORNEK*`, `APP*BAT` vb.) yazdıkça alttaki tabloyu joker karakter (`*`, `?`) desteğiyle **anlık filtreleme** ve eşleşme sayacı (`X / Y JCL eşleşti`).

### Düzeltildi
- **Desen ile Filtreleme ve Toplu Ekip Atama** paneli iki düzenli satıra bölünerek etiket/onay kutusu sıkışması ve metin kesilmesi giderildi.

## [v0.4.0] - 2026-12-19
### Eklendi
- **Desen ile Toplu Ekip Atama (`*`, `?`):** Eşleşmemiş JCL'ler sekmesinde `ORNEK*`, `APP*BAT` gibi joker karakterli kurallarla tek tıkla toplu ekip/kategori ataması yapılabilir (isteğe bağlı olarak mevcut atamaları da günceller).
- **İşlem Logları** ekranında seviye renk kodlaması (`BILGI`, `UYARI`, `HATA`) ve seçili log satırının **tam metin detay kutusu** eklendi.

### Düzeltildi
- Eşleşmemiş JCL'ler sekmesindeki ekip açılır listesinin (`QComboBox`) başındaki boş satır kaldırıldı.
- **Raporlar ve Excel Çıktı** sayfası iki düzenli satıra bölünerek çakışma/kesilme giderildi; sağdaki ekip özet tablosuna **TOPLAM** satırı eklendi.
- **İşlem Logları** tablosunda sütun genişlikleri yeniden ayarlandı ve `WordWrap` açıldı.
- Envanter dosyası yanlışlıkla **Çoklu Veri Yükleme** alanına atıldığında daha açıklayıcı yönlendirme mesajı eklendi.

## [v0.3.1] - 2026-12-19
### Düzeltildi
- Excel rapor yüklemelerinde (`HATALI_PROD`, `UZUN_GUNICI`, `UZUN_TUM_GUN`) dosyada `Sorumlu Ekip` sütunu varsa bu bilgi artık otomatik olarak okunuyor ve `ekipler` / `jcl_envanter` tablolarına kaydediliyor.

## [v0.3.0] - 2026-12-19
### Eklendi
- **Genel Bakış (Grafana tarzı Dashboard):** `app/ui/charts.py` ile 2x2 yatay çubuk grafik panelleri (*En Çok Hatalı Çalışan İşler*, *En Uzun Süren İşler*, *Ekip Bazlı Hatalı JCL Dağılımı*, *Envanter Kategori Dağılımı*). Açık ve koyu temaya tam uyumludur.
- **Test Excel dosyaları:** `ornek_veriler/SAO_*.jpg` görselleri okunarak `ornek_veriler/test_excelleri/` klasöründe 4 gerçek `.xlsx` dosyasına (176 tekil JCL-Ekip envanteri dahil) dönüştürüldü.

### Değiştirildi
- **Eşleşmemiş JCL'ler** sekmesi sadeleştirildi: *Geçtiği Raporlar* ve *Tekrar Sayısı* kaldırıldı; yerine satır içi düzenlenebilir + otomatik tamamlamalı **Sorumlu Ekip** (`QComboBox` + `QCompleter`) ve **Kategori** kutuları ile tek tıkla **Girilen Eşleştirmeleri Kaydet** eklendi.

## [v0.2.0] - 2026-12-19
### Eklendi
- **İşlem Logları** menüsü: yapılan tüm işlemler (yükleme, silme, ekip/JCL güncelleme, rapor üretimi, yedekleme, tema değişikliği ve hatalar) hem SQLite `islem_loglari` tablosuna hem `logs/sao_rapor.log` dosyasına kaydedilir; arayüzden aranabilir ve filtrelenebilir.
- **Akıllı çoklu dosya yükleme:** Sürükle-bırak alanı ve çoklu dosya seçimi; dosya adı ve içeriğe göre rapor türünü (`HATALI_PROD`, `UZUN_GUNICI`, `UZUN_TUM_GUN`) ve dönemi otomatik algılar.
- **Açık / Koyu tema** desteği (`app/themes.py`); kullanıcı tercihi veritabanında saklanır.

### Düzeltildi
- `QMessageBox` ve `QDialog` pencerelerinde Windows koyu mod ile yaşanan düşük kontrastlı yazı sorunu giderildi.
- `Raporlar ve Excel Çıktı` ekranındaki açılır listelerde (`ComboBox`) metin kesilmesi giderildi.
- `Genel Bakış`taki "Envanter & Ekip Yönetimi" butonundaki `&` kısayol alt çizgisi (`_Ekip`) düzeltildi.
- Tablo seçili satır kontrastı iyileştirildi.

## [v0.1.0] - 2026-12-19
### Eklendi
- Python 3.13, `PySide6`, `SQLite` ve `openpyxl` tabanlı **SAO Rapor ve Envanter Yöneticisi** ilk sürümü.
- DB2 `.TXT` ve `.xlsx` dosyalarından `Hatalı Biten İşler`, `Uzun Süren İşler (Mesai Saatleri)` ve `Uzun Süren İşler (Tüm Gün)` veri yükleme modülü.
- `Ekip` ve `JCL -> Sorumlu Ekip` envanter yönetimi (arama, ekleme, düzenleme, silme, `.xlsx`/`.txt` toplu içe ve dışa aktarma, eşleşmemiş JCL listesi).
- `SAO_*.jpg` şablonlarına uygun çok sekmeli, biçimlendirilmiş ve sağda ekip özet tablosu içeren `.xlsx` rapor üretimi.
- Tek tıkla SQLite veritabanı yedekleme.
