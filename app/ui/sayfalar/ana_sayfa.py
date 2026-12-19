"""Admin Dashboard V30 tarzı Ana Sayfa (uygulama açılış merkezi)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app import __version__
from app.ca7.db import CA7Veritabani
from app.perf import kaynak_ozet_metni, kullanici_bilgisi
from app.ui.admin_bilesenler import MiniAlanTrendWidget, YarimGaugeWidget


def _boyut_okunur(bayt: int) -> str:
    if bayt >= 1024 * 1024:
        return f"{bayt / (1024 * 1024):.2f} MB"
    if bayt >= 1024:
        return f"{bayt / 1024:.1f} KB"
    return f"{bayt} B"


def _kisa_ay(donem: str) -> str:
    """'2026-11' -> '11/26' biçimine kısaltır."""
    parca = str(donem).strip().split("-")
    if len(parca) == 2 and len(parca[0]) == 4:
        return f"{parca[1]}/{parca[0][2:]}"
    return str(donem)[:7]


class AnaSayfaMixin:
    """Tüm operasyon verilerini Admin Dashboard V30 düzeninde sunan Ana Sayfa."""

    def _ana_sayfa_olustur(self) -> QWidget:
        if not hasattr(self, "ca7_db"):
            self.ca7_db = CA7Veritabani()

        sayfa = QWidget()
        ana = QVBoxLayout(sayfa)
        ana.setContentsMargins(22, 18, 22, 18)
        ana.setSpacing(12)

        # 1) Üst Karşılama Şeridi
        ust = QHBoxLayout()
        baslik_kutu = QVBoxLayout()
        baslik_kutu.setSpacing(2)
        baslik = QLabel("Yönetim Paneli")
        baslik.setObjectName("sayfaBaslik")
        self.lbl_admin_karsilama = QLabel("")
        self.lbl_admin_karsilama.setObjectName("bilgiMetin")
        baslik_kutu.addWidget(baslik)
        baslik_kutu.addWidget(self.lbl_admin_karsilama)
        ust.addLayout(baslik_kutu, 1)

        btn_yenile = QPushButton("Tüm Özeti Yenile")
        btn_yenile.setObjectName("birincilButon")
        btn_yenile.clicked.connect(self._ana_sayfa_yenile)
        ust.addWidget(btn_yenile)
        ana.addLayout(ust)

        # 2) İki sütunlu V30 düzeni: Sol (%68) + Sağ Sabit Panel (%32)
        govde = QHBoxLayout()
        govde.setSpacing(14)

        # --- SOL ANA SÜTUN ---
        sol = QVBoxLayout()
        sol.setSpacing(12)

        # 4 KPI Kartı (tek şerit)
        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(10)
        self._admin_kpi_degerler: dict[str, QLabel] = {}
        self._admin_kpi_altlar: dict[str, QLabel] = {}
        kpi_tanimlar = [
            ("donem", "Yüklü Dönem", "data/sao_rapor.db", 2),
            ("eslesmemis", "Eşleşmemiş JCL", "Atama bekleyen", 3),
            ("ca7", "CA-7 İş Sayısı", "data/sao_ca7.db", 8),
            ("anomali", "Anomali (%50+)", "Hata / Süre artışı", 6),
        ]
        for idx, (anahtar, etiket, alt_metin, hedef_sayfa) in enumerate(kpi_tanimlar):
            kart = QFrame()
            kart.setObjectName("istatistikKart")
            kart.setCursor(Qt.CursorShape.PointingHandCursor)
            kart.mousePressEvent = lambda _e, s=hedef_sayfa: self.menu.setCurrentRow(s)  # type: ignore[method-assign]
            k_duzen = QVBoxLayout(kart)
            k_duzen.setContentsMargins(14, 10, 14, 10)
            k_duzen.setSpacing(2)

            lbl_e = QLabel(etiket)
            lbl_e.setObjectName("kartEtiket")
            lbl_v = QLabel("0")
            lbl_v.setObjectName("kartDeger")
            lbl_a = QLabel(alt_metin)
            lbl_a.setObjectName("bilgiMetin")

            k_duzen.addWidget(lbl_e)
            k_duzen.addWidget(lbl_v)
            k_duzen.addWidget(lbl_a)
            kpi_grid.addWidget(kart, 0, idx)
            self._admin_kpi_degerler[anahtar] = lbl_v
            self._admin_kpi_altlar[anahtar] = lbl_a
        sol.addLayout(kpi_grid)

        # Gradient Alan / Çizgi Trend Grafiği
        trend_kutu = QGroupBox("Aylık Hata Trendi (Son 12 Dönem)")
        trend_duzen = QVBoxLayout(trend_kutu)
        trend_duzen.setContentsMargins(10, 8, 10, 8)
        self.w_admin_trend = MiniAlanTrendWidget(trend_kutu)
        trend_duzen.addWidget(self.w_admin_trend)
        sol.addWidget(trend_kutu)

        # Hızlı İşlemler (tek tık kısayollar — '&&' ile mnemonic kaçışı)
        hizli_kutu = QGroupBox("Hızlı İşlemler")
        hizli_grid = QGridLayout(hizli_kutu)
        hizli_grid.setSpacing(8)
        kisayollar = [
            ("Genel Bakış (Grafikler)", lambda: self.menu.setCurrentRow(1)),
            ("Rapor / Veri Yükle", lambda: self.menu.setCurrentRow(2)),
            ("JCL && Ekip Yönetimi", lambda: self.menu.setCurrentRow(3)),
            ("Excel && Trend Raporları", lambda: self.menu.setCurrentRow(4)),
            ("CA-7 İş Akışları", lambda: self.menu.setCurrentRow(8)),
            ("Veritabanı Yönetimi", lambda: self.menu.setCurrentRow(7)),
            ("Analiz (DS13 / ITIL)", lambda: self.menu.setCurrentRow(6)),
            ("Şimdi Yedek Al", self._yedek_al),
        ]
        for idx, (yazi, komut) in enumerate(kisayollar):
            btn = QPushButton(yazi)
            btn.setMinimumHeight(34)
            if idx == 0:
                btn.setObjectName("birincilButon")
            btn.clicked.connect(komut)
            hizli_grid.addWidget(btn, idx // 4, idx % 4)
        sol.addWidget(hizli_kutu)

        # Son İşlem Logları
        log_kutu = QGroupBox("Son İşlem Logları (Son 8 Kayıt)")
        log_duzen = QVBoxLayout(log_kutu)
        self.tbl_admin_log = QTableWidget(0, 4)
        self.tbl_admin_log.setHorizontalHeaderLabels(["Zaman", "Seviye", "İşlem", "Kaynak"])
        self.tbl_admin_log.setAlternatingRowColors(True)
        self.tbl_admin_log.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_admin_log.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_admin_log.verticalHeader().setVisible(False)
        self.tbl_admin_log.verticalHeader().setDefaultSectionSize(25)
        lh = self.tbl_admin_log.horizontalHeader()
        lh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        lh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        lh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        lh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        log_duzen.addWidget(self.tbl_admin_log, 1)
        sol.addWidget(log_kutu, 1)

        govde.addLayout(sol, 7)

        # --- SAĞ SABİT ÖZET PANELİ (V30 imza paneli) ---
        sag = QVBoxLayout()
        sag.setSpacing(12)

        # Yarım Daire Gauge: JCL Sahiplik Hedefi
        gauge_kutu = QGroupBox("JCL Sahiplik Hedefi")
        gauge_duzen = QVBoxLayout(gauge_kutu)
        gauge_duzen.setSpacing(6)
        self.w_admin_gauge = YarimGaugeWidget(gauge_kutu)
        gauge_duzen.addWidget(self.w_admin_gauge)

        self.lbl_admin_kategoriler = QLabel("")
        self.lbl_admin_kategoriler.setWordWrap(True)
        self.lbl_admin_kategoriler.setObjectName("bilgiMetin")
        gauge_duzen.addWidget(self.lbl_admin_kategoriler)

        btn_eslesmemis = QPushButton("Eşleşmemiş JCL'leri Yönet")
        btn_eslesmemis.setObjectName("birincilButon")
        btn_eslesmemis.clicked.connect(lambda: self.menu.setCurrentRow(3))
        gauge_duzen.addWidget(btn_eslesmemis)
        sag.addWidget(gauge_kutu)

        # Öne Çıkan Anomaliler (%50+)
        uyari_kutu = QGroupBox("Öne Çıkan Anomaliler (%50+ Artış)")
        uyari_duzen = QVBoxLayout(uyari_kutu)
        self.tbl_admin_anomali = QTableWidget(0, 4)
        self.tbl_admin_anomali.setHorizontalHeaderLabels(["Tür", "JCL Adı", "Değişim", "Artış %"])
        self.tbl_admin_anomali.setAlternatingRowColors(True)
        self.tbl_admin_anomali.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_admin_anomali.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_admin_anomali.verticalHeader().setVisible(False)
        self.tbl_admin_anomali.verticalHeader().setDefaultSectionSize(25)
        ah = self.tbl_admin_anomali.horizontalHeader()
        ah.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        ah.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        ah.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        ah.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        uyari_duzen.addWidget(self.tbl_admin_anomali, 1)
        sag.addWidget(uyari_kutu, 1)

        # Sistem Sağlığı & Depolama
        saglik_kutu = QGroupBox("Sistem Sağlığı && Depolama")
        saglik_duzen = QVBoxLayout(saglik_kutu)
        self.lbl_admin_saglik = QLabel("")
        self.lbl_admin_saglik.setWordWrap(True)
        self.lbl_admin_saglik.setObjectName("bilgiMetin")
        self.lbl_admin_saglik.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        saglik_duzen.addWidget(self.lbl_admin_saglik)
        sag.addWidget(saglik_kutu)

        govde.addLayout(sag, 3)
        ana.addLayout(govde, 1)
        return sayfa

    def _ana_sayfa_yenile(self) -> None:
        if not hasattr(self, "lbl_admin_karsilama"):
            return

        simdi = datetime.now().strftime("%d.%m.%Y %H:%M")
        self.lbl_admin_karsilama.setText(
            f"İyi günler, {kullanici_bilgisi()}  •  {simdi}  •  "
            f"Sürüm v{__version__}  •  Tema: {self._tema.upper()}"
        )

        # Ana DB ve CA-7 DB özetleri
        ozet = self.db.ozet_istatistikler()
        dash = self.db.dashboard_verileri()
        anomali = self.db.anomali_ozeti(esik_yuzde=50.0)
        cakisma_sayisi = len(self.db.cakismalari_listele())
        db_bilgi = self.db.veritabani_bilgisi()
        trend = self.db.trend_verileri()

        ca7_ozet: dict[str, Any] = {
            "is_sayisi": 0,
            "baglanti_sayisi": 0,
            "son_dosya": "-",
            "db_yolu": "",
        }
        ca7_boyut = 0
        try:
            ca7_ozet = self.ca7_db.ozet_istatistikler()
            if self.ca7_db.db_yolu.exists():
                ca7_boyut = self.ca7_db.db_yolu.stat().st_size
        except Exception:
            pass

        # 4 KPI
        self._admin_kpi_degerler["donem"].setText(str(ozet["donem_sayisi"]))
        self._admin_kpi_altlar["donem"].setText(f"{ozet['ekip_sayisi']} aktif ekip")
        self._admin_kpi_degerler["eslesmemis"].setText(str(ozet["eslesmemis_sayisi"]))
        self._admin_kpi_altlar["eslesmemis"].setText(
            f"Çakışma: {cakisma_sayisi} JCL" if cakisma_sayisi else "Çakışma yok"
        )
        self._admin_kpi_degerler["ca7"].setText(str(ca7_ozet["is_sayisi"]))
        self._admin_kpi_altlar["ca7"].setText(f"{ca7_ozet['baglanti_sayisi']} bağlantı")
        self._admin_kpi_degerler["anomali"].setText(str(anomali["toplam"]))
        self._admin_kpi_altlar["anomali"].setText(
            f"Hata: {len(anomali['hatali_artislari'])} · Süre: {len(anomali['sure_artislari'])}"
        )

        # Gauge: JCL Sahiplik Oranı
        oran = float(dash.get("eslesme_orani", 0.0))
        self.w_admin_gauge.guncelle(
            oran,
            f"{ozet['envanter_sayisi']} envanter · {ozet['eslesmemis_sayisi']} eşleşmemiş",
            self._tema,
        )
        kategoriler = dash.get("kategori_dagilim", [])
        kat_satirlari = [
            f"• <b>{k['etiket']}:</b> {k['deger']} JCL" for k in kategoriler[:5]
        ]
        self.lbl_admin_kategoriler.setText(
            "<br>".join(kat_satirlari) if kat_satirlari else "Kategori dağılımı henüz yok."
        )

        # Trend Alan Grafiği (son 12 dönem)
        h_trend = trend.get("hatali_trend", [])[-12:]
        noktalar = [(_kisa_ay(t["donem"]), float(t["deger"])) for t in h_trend]
        self.w_admin_trend.guncelle(noktalar, self._tema)

        # Yedek ve Sistem Sağlığı
        yedek_klasor = Path(self.db.db_yolu).parent.parent / "yedekler"
        yedek_dosyalar = (
            sorted(yedek_klasor.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
            if yedek_klasor.exists()
            else []
        )
        son_yedek = yedek_dosyalar[0].name if yedek_dosyalar else "Henüz yok"
        self.lbl_admin_saglik.setText(
            f"<b>Ana DB:</b> {_boyut_okunur(db_bilgi['boyut_bayt'])} · Şema v{db_bilgi['user_version']} · {db_bilgi['journal_mode'].upper()}<br>"
            f"<b>CA-7 DB:</b> {_boyut_okunur(ca7_boyut)} · {ca7_ozet['son_dosya'] or '-'}<br>"
            f"<b>Yedek:</b> {len(yedek_dosyalar)} dosya · Son: {son_yedek}<br>"
            f"<b>Kaynak:</b> {kaynak_ozet_metni()}"
        )

        # Son 8 log
        loglar = self.db.log_listele(limit=8)
        self.tbl_admin_log.setRowCount(len(loglar))
        renk_harita = {
            "HATA": QColor("#EF4444"),
            "UYARI": QColor("#F59E0B"),
            "BILGI": QColor("#10B981"),
        }
        for r, s in enumerate(loglar):
            for c, val in enumerate((s["zaman"], s["seviye"], s["islem"], s["kaynak"])):
                it = QTableWidgetItem("" if val is None else str(val))
                if c == 1:
                    renk = renk_harita.get(str(val).upper())
                    if renk:
                        it.setForeground(renk)
                    f = it.font()
                    f.setBold(True)
                    it.setFont(f)
                self.tbl_admin_log.setItem(r, c, it)

        # Öne çıkan anomaliler (ilk 8)
        satirlar_an: list[tuple[str, str, str, str]] = []
        for a in anomali["hatali_artislari"][:5]:
            satirlar_an.append(("Hata", a["jcl_adi"], f"{a['eski']} → {a['yeni']}", f"+%{a['artis_yuzde']}"))
        for a in anomali["sure_artislari"][:5]:
            satirlar_an.append(("Süre", a["jcl_adi"], f"{a['eski']} → {a['yeni']} dk", f"+%{a['artis_yuzde']}"))
        satirlar_an = satirlar_an[:8]
        self.tbl_admin_anomali.setRowCount(len(satirlar_an))
        for r, (tur, jcl, degisim, oran_yazi) in enumerate(satirlar_an):
            for c, val in enumerate((tur, jcl, degisim, oran_yazi)):
                it = QTableWidgetItem(val)
                if c == 3:
                    it.setForeground(QColor("#F59E0B"))
                    f = it.font()
                    f.setBold(True)
                    it.setFont(f)
                self.tbl_admin_anomali.setItem(r, c, it)
