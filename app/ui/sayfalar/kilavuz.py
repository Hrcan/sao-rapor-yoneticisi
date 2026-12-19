"""Uygulama içi Kullanım Kılavuzu ve Veri Ayrıştırma Rehberi sayfası."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QTextBrowser, QVBoxLayout, QWidget


_KILAVUZ_GOVDE = """

<h1>SAO Rapor ve Envanter Yöneticisi — Kullanım Kılavuzu</h1>
<p>Bu rehber uygulama sayfalarını, veritabanı yapısını ve <b>hangi dosyalardan hangi verilerin ayrıştırıldığını (parse edildiğini)</b> özetler.</p>

<h2>1. Sayfalar ve Temel Kullanım</h2>
<table>
  <tr><th>Sayfa</th><th>Ne İşe Yarar?</th></tr>
  <tr><td><b>Genel Bakış</b></td><td>4 KPI kartı, dönem seçici, <b>Anomali Uyarı Kartı</b> (%50+ artış) ve 2×2 etkileşimli grafikler.</td></tr>
  <tr><td><b>Veri Yükleme</b></td><td>Çoklu <code>.TXT</code> / <code>.xlsx</code> raporlarını sürükle-bırak ile yükler; dönem/tür otomatik algılanır, SHA-256 tekrar kontrolü ve otomatik DB yedeği alır.</td></tr>
  <tr><td><b>JCL ve Ekipler</b></td><td>JCL–ekip envanteri, ekip yönetimi, <code>* / ?</code> joker karakterli eşleşmemiş JCL atama ve ekip çakışma çözümü.</td></tr>
  <tr><td><b>Raporlar ve Excel Çıktı</b></td><td>Çok sekmeli formüllü <code>.xlsx</code> raporlar, JCL/Ekip trend analizi, grafikli Excel ve PDF çıktısı.</td></tr>
  <tr><td><b>İşlem Logları</b></td><td>Tüm uygulama işlemlerini, uyarı/hataları ve periyodik kaynak kullanımını gösterir.</td></tr>
  <tr><td><b>Analiz (DS13 / ITIL)</b></td><td>Kronik hatalı işler, ortalama süre darboğazları ve dönem karşılaştırma (Yeni / İyileşen).</td></tr>
  <tr><td><b>Veritabanı Yönetimi</b></td><td>Ana SQLite veritabanının tam yolu, boyut, şema sürümü, tablo düzenleme ve <b>tam yetkili SQL Konsolu</b>.</td></tr>
  <tr><td><b>CA-7 İş Akışları</b></td><td>Ayrı <code>data/sao_ca7.db</code> veritabanında IBM CA-7 işlerini, çalışma saatlerini ve tam derinlikli ön şart / devam ağacını görselleştirir.</td></tr>
</table>

<h2>2. Veritabanları ve Dosya Konumları</h2>
<ul>
  <li><b>Ana Rapor Veritabanı:</b> <code>data/sao_rapor.db</code> (Hatalı işler, uzun süren işler, ekipler, envanter, ayarlar, loglar)</li>
  <li><b>CA-7 İş Akışı Veritabanı:</b> <code>data/sao_ca7.db</code> (Ana DB'den tamamen izole — CA-7 işleri, zamanlamalar ve bağımlılıklar)</li>
  <li><b>Otomatik Yedekler:</b> <code>yedekler/otomatik_*.db</code> (En yeni 15 otomatik yedek saklanır)</li>
  <li><b>Log Dosyası:</b> <code>logs/sao_rapor.log</code></li>
</ul>

<h2>3. IBM CA-7 (LJOB) Çıktısında Neleri Parse Ediyoruz?</h2>
<p><code>CA-7 İş Akışları → CA-7 Dosyası Yükle (.txt)</code> üzerinden yüklenen IBM/Broadcom CA-7 çıktısından şu bloklar ayrıştırılır:</p>

<h3>3.1. İş Başlık Satırı (12 Sütun)</h3>
<p>Örnek: <code>ORNEKJOB 000 ORNEKJOB ORNEKJOB 000 ALL  *NONE*  YES   008 043 2329  23318/1405</code></p>
<table>
  <tr><th>Sütun</th><th>Örnek</th><th>Anlamı</th></tr>
  <tr><td><code>JOB</code></td><td><code>ORNEKJOB</code></td><td>İş (Job) adı</td></tr>
  <tr><td><code>JCL ID</code></td><td><code>000</code></td><td>JCL kütüphane indeksi (JCLLIB ID)</td></tr>
  <tr><td><code>MEMBER</code></td><td><code>ORNEKJOB</code></td><td>JCL üye adı (PDS member)</td></tr>
  <tr><td><code>SYSTEM</code></td><td><code>ORNEKJOB</code></td><td>Sistem / uygulama adı</td></tr>
  <tr><td><code>USER ID</code></td><td><code>000</code></td><td>Kullanıcı kimliği</td></tr>
  <tr><td><code>MAIN ID</code></td><td><code>ALL</code> / <code>XPJ</code></td><td>Çalışacağı ortam (<code>ALL</code> = mainframe, <code>XPJ</code> = cross-platform)</td></tr>
  <tr><td><code>PROSE</code></td><td><code>*NONE*</code></td><td>Prose doküman numarası</td></tr>
  <tr><td><code>SCHED</code></td><td><code>YES</code> / <code>NO</code></td><td>Otomatik çizelgeleniyor mu (Aktif / Pasif)</td></tr>
  <tr><td><code>STEPS</code></td><td><code>008</code></td><td>JCL içindeki adım (STEP) sayısı</td></tr>
  <tr><td><code>DDS</code></td><td><code>043</code></td><td>JCL içindeki DD (dosya tanım) sayısı</td></tr>
  <tr><td><code>RUNS</code></td><td><code>2329</code></td><td>Toplam çalışma sayısı</td></tr>
  <tr><td><code>LAST-RUN</code></td><td><code>23318/1405</code></td><td>Son çalışma (Jülyen <code>YYDDD/HHMM</code> → ör. <code>2023-11-14 14:05</code>)</td></tr>
</table>

<h3>3.2. Zamanlama Bloğu (<code>SCHEDULES</code>)</h3>
<ul>
  <li><code>CALENDAR</code>: Kullanılan CA-7 takvim adı (ör. <code>SCAL23PE</code>)</li>
  <li><code>ID</code> / <code>ROLL</code> / <code>INDEX</code>: Çizelge ID ve takvim kaydırma bilgisi</li>
  <li><code>STARTM</code>: Başlama saati · <code>SUBTM</code>: Submit saati · <code>DOTM</code>: Hedef bitiş saati · <code>LEADTM</code>: Öncül bekleme/hazırlık süresi</li>
  <li><code>REPEAT</code>: Tekrar aralığı (<code>INTOUVAL</code>), tekrar adedi (<code>COUNT</code>) ve bitiş saati (<code>STOP</code>)</li>
  <li><code>WEEKLY</code> / <code>MONTHLY</code>: Günler (<code>DAY=</code>), haftalar (<code>WEEK=</code>) ve aylar (<code>MONTH=</code>)</li>
</ul>

<h3>3.3. Bağımlılık Blokları</h3>
<ul>
  <li><code>REQUIREMENTS</code>: Seçili işin <b>ön şartları</b> (<code>JOB=...</code>, <code>SCHID=...</code>, <code>LEADTM=...</code>)</li>
  <li><code>SUCCESSOR JOBS</code>: Seçili işin <b>devamındaki işler</b> (<code>JOB=...</code>, <code>SCHID=...</code>)</li>
  <li><code>/</code> önekli dış işler (ör. <code>/EXTSWIFT</code>, <code>/OUMEMA102</code>) otomatik olarak <code>DIŞ / REF</code> düğümü olarak ağaca eklenir.</li>
</ul>

<h2>4. CA-7 Görsel Akış Şeması Kısayolları</h2>
<div class="kutu">
  <ul>
    <li><b>Fare tekerleği (Scroll):</b> İmleç merkezli yakınlaştır / uzaklaştır</li>
    <li><b>Sol tık + Sürükle:</b> Şema üzerinde serbestçe gezin (pan)</li>
    <li><b>Karta çift tıkla:</b> Seçilen job'u merkeze alıp onun ön şart / devam ağacını açar</li>
    <li><b>Sığdır / %100 / + / −:</b> Tek tıkla görünümü ortalar veya ölçekler</li>
    <li><b>Dışa Aktarım:</b> <code>Şemayı PNG Kaydet</code>, <code>Akış Şablonu → Şablonu Kopyala</code>, <code>.txt Kaydet</code> ve 4 sekmeli <code>Excel (.xlsx) Şablon</code></li>
  </ul>
</div>
<div class="uyari">
  <b>Renk Kodları:</b>
  <span style="color:#D97706;"><b>■ Ön Şart</b></span> ·
  <span style="color:#2563EB;"><b>■ Seçili İş</b></span> ·
  <span style="color:#059669;"><b>■ Devam İşi</b></span> ·
  <span style="color:#7C3AED;"><b>■ XPJ</b></span> ·
  <span style="color:#6B7280;"><b>■ Dış / REF</b></span> ·
  <span style="color:#DC2626;"><b>■ Döngü (Cycle)</b></span>
</div>

<h2>5. Hatalı ve Uzun Süren İş Raporlarında Ayrıştırılan Alanlar</h2>
<ul>
  <li><b>Hatalı Biten İşler (<code>HATALI_PROD</code>):</b> <code>JCL Adı</code>, <code>Hata Sayısı</code>, <code>Son Hata Tarihi</code>, <code>Yıllık Hata Sayısı</code>, varsa <code>Ekip / Kategori</code></li>
  <li><b>Uzun Süren İşler (<code>UZUN_GUNICI</code> / <code>UZUN_TUM_GUN</code>):</b> <code>JCL Adı</code>, <code>Çalışma Sayısı</code>, <code>Toplam Süre (Dakika)</code>, varsa <code>Ekip / Kategori</code></li>
  <li><b>Envanter İçe Aktarım:</b> <code>JCL Adı</code>, <code>Ekip Adı</code>, <code>Kategori</code>, <code>Açıklama</code></li>
</ul>
"""


def _kilavuz_css(tema: str) -> str:
    palet = {
        "acik": ("#1F2937", "#FFFFFF", "#1D4ED8", "#DBEAFE", "#0F172A", "#334155", "#1F2937", "#FFFFFF", "#E5E7EB", "#F8FAFC", "#EFF6FF", "#1E40AF", "#F0FDF4", "#16A34A", "#FFFBEB", "#D97706"),
        "koyu": ("#E2E8F0", "#0F172A", "#60A5FA", "#334155", "#F8FAFC", "#CBD5E1", "#1E293B", "#F8FAFC", "#334155", "#162033", "#1E293B", "#93C5FD", "#052E16", "#22C55E", "#451A03", "#F59E0B"),
        "arctic": ("#E6F8FF", "#0B2A3D", "#A9E4F7", "#1E7EA0", "#E6F8FF", "#A9E4F7", "#104E6F", "#E6F8FF", "#1E7EA0", "#0F3A54", "#104E6F", "#A9E4F7", "#0C3B4E", "#4DB6D6", "#102E3F", "#4DB6D6"),
        "lime": ("#EAFED6", "#132508", "#C7F45B", "#4A7C0E", "#EAFED6", "#C7F45B", "#1F3D0D", "#EAFED6", "#4A7C0E", "#1A330B", "#1F3D0D", "#C7F45B", "#1B330C", "#8FD728", "#22360A", "#C7F45B"),
    }
    (yazi, arka, h1, h1_sinir, h2, h3, th_bg, th_fg, td_sinir, tr_alt, code_bg, code_fg, kutu_bg, kutu_sinir, uyari_bg, uyari_sinir) = palet.get(tema, palet["acik"])
    return f"""
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; line-height: 1.5; color: {yazi}; background-color: {arka}; }}
  h1 {{ color: {h1}; border-bottom: 2px solid {h1_sinir}; padding-bottom: 6px; }}
  h2 {{ color: {h2}; margin-top: 20px; }}
  h3 {{ color: {h3}; margin-top: 14px; }}
  table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
  th {{ background-color: {th_bg}; color: {th_fg}; padding: 7px 10px; text-align: left; }}
  td {{ border: 1px solid {td_sinir}; padding: 6px 10px; background-color: {arka}; color: {yazi}; }}
  tr:nth-child(even) td {{ background-color: {tr_alt}; }}
  code {{ background-color: {code_bg}; color: {code_fg}; padding: 1px 5px; border-radius: 3px; font-family: Consolas, monospace; }}
  .kutu {{ background-color: {kutu_bg}; border-left: 4px solid {kutu_sinir}; padding: 10px 14px; margin: 10px 0; color: {yazi}; }}
  .uyari {{ background-color: {uyari_bg}; border-left: 4px solid {uyari_sinir}; padding: 10px 14px; margin: 10px 0; color: {yazi}; }}
</style>
"""


class KilavuzSayfasiMixin:
    """Uygulama içi Kullanım Kılavuzu ve ayrıştırma rehberi sayfası."""

    def _kilavuz_olustur(self) -> QWidget:
        sayfa = QWidget()
        duzen = QVBoxLayout(sayfa)
        duzen.setContentsMargins(24, 20, 24, 20)
        duzen.setSpacing(10)

        baslik = QLabel("Kullanım Kılavuzu")
        baslik.setObjectName("sayfaBaslik")
        duzen.addWidget(baslik)

        self.txt_kilavuz = QTextBrowser()
        self.txt_kilavuz.setOpenExternalLinks(True)
        self._kilavuz_tema_yenile(getattr(self, "_tema", "acik"))
        duzen.addWidget(self.txt_kilavuz, 1)
        return sayfa

    def _kilavuz_tema_yenile(self, tema: str) -> None:
        if not hasattr(self, "txt_kilavuz"):
            return
        self.txt_kilavuz.setHtml(_kilavuz_css(tema) + _KILAVUZ_GOVDE)
