"""Genel Bakış sayfası bileşenleri ve yenileme metotları."""

from __future__ import annotations


from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.themes import koyu_tema_mi
from app.db import RAPOR_TURLERI
from app.exporters import donem_etiketi
from app.perf import kullanici_bilgisi
from app.ui.bilesenler import _tablo_hazirla
from app.ui.charts import GrafanaBarPanel, GrafanaLinePanel


class GenelBakisSayfasiMixin:
    """Genel Bakış sayfası bileşenleri ve yenileme metotları."""

    def _genel_bakis_olustur(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        sayfa = QWidget()
        duzen = QVBoxLayout(sayfa)
        duzen.setContentsMargins(24, 18, 24, 18)
        duzen.setSpacing(14)

        ust_bar = QHBoxLayout()
        baslik = QLabel("Genel Bakış")
        baslik.setObjectName("sayfaBaslik")
        ust_bar.addWidget(baslik)
        ust_bar.addStretch()

        ust_bar.addWidget(QLabel("Dönem:"))
        self.cmb_dash_donem = QComboBox()
        self.cmb_dash_donem.setMinimumWidth(160)
        self.cmb_dash_donem.currentIndexChanged.connect(self._dashboard_yenile)
        ust_bar.addWidget(self.cmb_dash_donem)
        ust_bar.addSpacing(8)

        btn_yukle = QPushButton("Toplu Dosya Yükle")
        btn_yukle.setObjectName("birincilButon")
        btn_yukle.clicked.connect(lambda: self.menu.setCurrentRow(2))
        btn_env = QPushButton("JCL ve Ekip Yönetimi")
        btn_env.clicked.connect(lambda: self.menu.setCurrentRow(3))
        btn_rapor = QPushButton("Raporlar / Excel")
        btn_rapor.clicked.connect(lambda: self.menu.setCurrentRow(4))
        ust_bar.addWidget(btn_yukle)
        ust_bar.addWidget(btn_env)
        ust_bar.addWidget(btn_rapor)
        duzen.addLayout(ust_bar)

        kart_izgara = QGridLayout()
        kart_izgara.setSpacing(12)
        self.lbl_kart_donem = self._kart_ekle(kart_izgara, 0, "Yüklü Rapor Dönemi")
        self.lbl_kart_ekip = self._kart_ekle(kart_izgara, 1, "Tanımlı Ekip")
        self.lbl_kart_envanter = self._kart_ekle(kart_izgara, 2, "Envanterdeki JCL")
        self.lbl_kart_eslesmemis = self._kart_ekle(kart_izgara, 3, "Eşleşmemiş JCL")
        duzen.addLayout(kart_izgara)

        # Anomali / Eşik Uyarı Kartı (önceki aya göre %50+ artış gösteren işler)
        self.frm_anomali = QFrame()
        self.frm_anomali.setStyleSheet(
            "QFrame { background-color: rgba(245, 158, 11, 0.14); "
            "border: 1px solid #f59e0b; border-radius: 8px; }"
        )
        anomali_duzen = QHBoxLayout(self.frm_anomali)
        anomali_duzen.setContentsMargins(14, 10, 14, 10)
        anomali_duzen.setSpacing(12)
        self.lbl_anomali = QLabel("")
        self.lbl_anomali.setWordWrap(True)
        self.lbl_anomali.setStyleSheet("border: none; background: transparent;")
        btn_anomali_git = QPushButton("Analizi Aç")
        btn_anomali_git.setStyleSheet("border: 1px solid #d97706; padding: 5px 12px;")
        btn_anomali_git.clicked.connect(lambda: self.menu.setCurrentRow(6))
        anomali_duzen.addWidget(self.lbl_anomali, 1)
        anomali_duzen.addWidget(btn_anomali_git)
        self.frm_anomali.setVisible(False)
        duzen.addWidget(self.frm_anomali)

        # 2x2 Grafana tarzı grafik panelleri
        grafik_izgara = QGridLayout()
        grafik_izgara.setSpacing(12)
        self.pnl_top_hatali = GrafanaBarPanel("En Çok Hatalı Çalışan İşler")
        self.pnl_top_uzun = GrafanaBarPanel("En Uzun Süren İşler")
        self.pnl_ekip_hatali = GrafanaBarPanel("Ekip Bazlı Hatalı JCL Dağılımı")
        self.pnl_kategori = GrafanaBarPanel("Envanter Kategori Dağılımı")
        grafik_izgara.addWidget(self.pnl_top_hatali, 0, 0)
        grafik_izgara.addWidget(self.pnl_top_uzun, 0, 1)
        grafik_izgara.addWidget(self.pnl_ekip_hatali, 1, 0)
        grafik_izgara.addWidget(self.pnl_kategori, 1, 1)
        duzen.addLayout(grafik_izgara)

        # Aylık trend panelleri (COBIT DS13 / ITIL Kapasite & Olay Yönetimi)
        trend_filtre = QHBoxLayout()
        trend_filtre.addWidget(QLabel("Trend Aralığı:"))
        self.cmb_trend_hizli = QComboBox()
        self.cmb_trend_hizli.addItem("Tümü", None)
        self.cmb_trend_hizli.addItem("Son 3 Ay", 3)
        self.cmb_trend_hizli.addItem("Son 6 Ay", 6)
        self.cmb_trend_hizli.addItem("Son 9 Ay", 9)
        self.cmb_trend_hizli.addItem("Son 12 Ay (1 Yıl)", 12)
        self.cmb_trend_hizli.addItem("Son 24 Ay (2 Yıl)", 24)
        self.cmb_trend_hizli.addItem("Özel Tarih", "ozel")
        self.cmb_trend_hizli.currentIndexChanged.connect(self._trend_hizli_degisti)
        trend_filtre.addWidget(self.cmb_trend_hizli)
        trend_filtre.addSpacing(10)
        trend_filtre.addWidget(QLabel("Başlangıç:"))
        self.cmb_trend_bas = QComboBox()
        self.cmb_trend_bas.setMinimumWidth(130)
        self.cmb_trend_bas.currentIndexChanged.connect(self._trend_tarih_degisti)
        trend_filtre.addWidget(self.cmb_trend_bas)
        trend_filtre.addWidget(QLabel("Bitiş:"))
        self.cmb_trend_bit = QComboBox()
        self.cmb_trend_bit.setMinimumWidth(130)
        self.cmb_trend_bit.currentIndexChanged.connect(self._trend_tarih_degisti)
        trend_filtre.addWidget(self.cmb_trend_bit)
        trend_filtre.addStretch()
        duzen.addLayout(trend_filtre)

        trend_izgara = QGridLayout()
        trend_izgara.setSpacing(12)
        self.pnl_trend_hata = GrafanaLinePanel("Aylık Toplam Hata Trendi")
        self.pnl_trend_sure = GrafanaLinePanel("Aylık Toplam Çalışma Süresi Trendi")
        trend_izgara.addWidget(self.pnl_trend_hata, 0, 0)
        trend_izgara.addWidget(self.pnl_trend_sure, 0, 1)
        duzen.addLayout(trend_izgara)

        self.tbl_ozet_donemler = _tablo_hazirla(
            ["Dönem", "Rapor Türü", "Kaynak Dosya", "Kayıt Sayısı", "Yüklenme Tarihi"]
        )
        # Yüklü Rapor Dönemleri artık yalnızca Veri Yükleme ekranında gösterilir.

        not_lbl = QLabel(
            f"Kullanıcı: {kullanici_bilgisi()}  •  Veritabanı: {self.db.db_yolu}  •  Log: {self.db.log_dosya_yolu()}"
        )
        not_lbl.setObjectName("bilgiMetin")
        duzen.addWidget(not_lbl)

        scroll.setWidget(sayfa)
        return scroll

    @staticmethod
    def _delta_yazi(yeni: float, eski: float, onceki_donem: str) -> str:
        if not onceki_donem or eski <= 0:
            return ""
        yuzde = ((yeni - eski) / eski) * 100.0
        ok = "▲" if yuzde > 0 else ("▼" if yuzde < 0 else "▬")
        isaret = "+" if yuzde > 0 else ""
        return f" • {ok} {isaret}%{yuzde:.1f} ({donem_etiketi(onceki_donem)})"

    def _dashboard_yenile(self) -> None:
        secili_veri = (
            self.cmb_dash_donem.currentData()
            if hasattr(self, "cmb_dash_donem")
            else None
        )
        secili_donem = None
        son_ay = None
        if isinstance(secili_veri, str) and secili_veri.startswith("SON_"):
            son_ay = int(secili_veri.split("_")[1])
        elif secili_veri:
            secili_donem = str(secili_veri)
        v = self.db.dashboard_verileri(secili_donem=secili_donem, son_ay=son_ay)
        koyu = koyu_tema_mi(self._tema)

        hata_delta = self._delta_yazi(
            v["toplam_hata"],
            v.get("onceki_toplam_hata", 0),
            v.get("onceki_hatali_donem", ""),
        )
        hatali_etiket = v["hatali_donem"] if v["hatali_donem"].startswith("Son ") else donem_etiketi(v["hatali_donem"])
        hatali_alt = (
            f"{hatali_etiket} • Toplam {v['toplam_hata']} hata{hata_delta}"
            if v["hatali_donem"]
            else "Henüz hatalı işler verisi yüklenmedi"
        )
        self.pnl_top_hatali.veri_ayarla(
            [(r["jcl_adi"], r["deger"]) for r in v["top_hatali"]],
            hatali_alt,
            birim="hata",
            renk_bas="#EF4444",
            renk_son="#F97316",
            koyu_tema=koyu,
        )

        tur_etiket = RAPOR_TURLERI.get(v["uzun_tur"], "").replace("Uzun Süren İşler ", "")
        sure_delta = self._delta_yazi(
            v["toplam_sure_saat"],
            v.get("onceki_toplam_sure_saat", 0.0),
            v.get("onceki_uzun_donem", ""),
        )
        uzun_etiket = v["uzun_donem"] if v["uzun_donem"].startswith("Son ") else donem_etiketi(v["uzun_donem"])
        uzun_alt = (
            f"{uzun_etiket} {tur_etiket} • Toplam {v['toplam_sure_saat']} saat{sure_delta}"
            if v["uzun_donem"]
            else "Henüz uzun süren işler verisi yüklenmedi"
        )
        self.pnl_top_uzun.veri_ayarla(
            [(r["jcl_adi"], r["deger"]) for r in v["top_uzun"]],
            uzun_alt,
            birim="dk",
            renk_bas="#2563EB",
            renk_son="#06B6D4",
            koyu_tema=koyu,
        )

        ekip_alt = (
            f"{hatali_etiket} • İlk 8 ekip • Sahiplik: %{v.get('eslesme_orani', 0.0):.1f}"
            if v["hatali_donem"]
            else "Henüz hatalı işler verisi yüklenmedi"
        )
        self.pnl_ekip_hatali.veri_ayarla(
            [(r["etiket"], r["deger"]) for r in v["ekip_hatali"]],
            ekip_alt,
            birim="JCL",
            renk_bas="#8B5CF6",
            renk_son="#EC4899",
            koyu_tema=koyu,
        )

        self.pnl_kategori.veri_ayarla(
            [(r["etiket"], r["deger"]) for r in v["kategori_dagilim"]],
            "Tanımlı JCL envanteri",
            birim="JCL",
            renk_bas="#10B981",
            renk_son="#34D399",
            koyu_tema=koyu,
        )

        self._trend_panellerini_yenile()
        self._anomali_kartini_yenile()

    def _anomali_kartini_yenile(self) -> None:
        if not hasattr(self, "frm_anomali"):
            return
        anom = self.db.anomali_ozeti(esik_yuzde=50.0)
        if anom["toplam"] == 0:
            self.frm_anomali.setVisible(False)
            return
        parcalar: list[str] = []
        if anom["hatali_artislari"]:
            ilk = ", ".join(
                f"{k['jcl_adi']} (+%{k['artis_yuzde']:.0f}: {k['eski']}→{k['yeni']})"
                for k in anom["hatali_artislari"][:3]
            )
            parcalar.append(
                f"Hata artışı ({len(anom['hatali_artislari'])} iş, {anom['hatali_onceki']} → {anom['hatali_donem']}): {ilk}"
            )
        if anom["sure_artislari"]:
            ilk = ", ".join(
                f"{k['jcl_adi']} (+%{k['artis_yuzde']:.0f}: {k['eski']}→{k['yeni']} dk)"
                for k in anom["sure_artislari"][:3]
            )
            parcalar.append(
                f"Süre artışı ({len(anom['sure_artislari'])} iş, {anom['uzun_onceki']} → {anom['uzun_donem']}): {ilk}"
            )
        self.lbl_anomali.setText(
            f"<b>⚠ Anomali Uyarısı (%50+ Artış):</b>  " + "  •  ".join(parcalar)
        )
        self.frm_anomali.setVisible(True)

    def _trend_hizli_degisti(self) -> None:
        if not hasattr(self, "cmb_trend_hizli"):
            return
        secim = self.cmb_trend_hizli.currentData()
        if secim == "ozel":
            self._trend_panellerini_yenile()
            return
        tekil = sorted({str(d["donem"]) for d in self._donem_onbellek})
        if not tekil:
            self._trend_panellerini_yenile()
            return
        self.cmb_trend_bas.blockSignals(True)
        self.cmb_trend_bit.blockSignals(True)
        if secim is None:
            bas_donem = tekil[0]
            bit_donem = tekil[-1]
        else:
            bas_donem = tekil[max(0, len(tekil) - int(secim))]
            bit_donem = tekil[-1]
        idx_bas = self.cmb_trend_bas.findData(bas_donem)
        idx_bit = self.cmb_trend_bit.findData(bit_donem)
        if idx_bas >= 0:
            self.cmb_trend_bas.setCurrentIndex(idx_bas)
        if idx_bit >= 0:
            self.cmb_trend_bit.setCurrentIndex(idx_bit)
        self.cmb_trend_bas.blockSignals(False)
        self.cmb_trend_bit.blockSignals(False)
        self._trend_panellerini_yenile()

    def _trend_tarih_degisti(self) -> None:
        if hasattr(self, "cmb_trend_hizli"):
            ozel_idx = self.cmb_trend_hizli.findData("ozel")
            if ozel_idx >= 0 and self.cmb_trend_hizli.currentIndex() != ozel_idx:
                self.cmb_trend_hizli.blockSignals(True)
                self.cmb_trend_hizli.setCurrentIndex(ozel_idx)
                self.cmb_trend_hizli.blockSignals(False)
        self._trend_panellerini_yenile()

    def _trend_panellerini_yenile(self) -> None:
        if not (hasattr(self, "pnl_trend_hata") and hasattr(self, "pnl_trend_sure")):
            return
        koyu = koyu_tema_mi(self._tema)
        bas = self.cmb_trend_bas.currentData() if hasattr(self, "cmb_trend_bas") else None
        bit = self.cmb_trend_bit.currentData() if hasattr(self, "cmb_trend_bit") else None
        if bas and bit and str(bas) > str(bit):
            bas, bit = bit, bas
        t = self.db.trend_verileri(baslangic_donem=bas, bitis_donem=bit)
        h_seri = [(donem_etiketi(r["donem"]), float(r["deger"])) for r in t["hatali_trend"]]
        u_seri = [(donem_etiketi(r["donem"]), float(r["deger"])) for r in t["uzun_trend"]]
        h_ort = round(sum(x[1] for x in h_seri) / len(h_seri), 1) if h_seri else 0.0
        u_ort = round(sum(x[1] for x in u_seri) / len(u_seri), 1) if u_seri else 0.0
        aralik_not = (
            f"{donem_etiketi(str(bas))} – {donem_etiketi(str(bit))} • "
            if bas and bit
            else ""
        )
        self.pnl_trend_hata.veri_ayarla(
            h_seri,
            f"{aralik_not}{len(h_seri)} dönem • Aylık ort. {h_ort} hata • Kesikli çizgi: ortalama",
            birim="hata",
            renk="#F97316",
            koyu_tema=koyu,
        )
        self.pnl_trend_sure.veri_ayarla(
            u_seri,
            f"{aralik_not}{len(u_seri)} dönem • Aylık ort. {u_ort} saat • Kesikli çizgi: ortalama",
            birim="saat",
            renk="#06B6D4",
            koyu_tema=koyu,
        )

    def _kart_ekle(self, izgara: QGridLayout, sutun: int, etiket: str) -> QLabel:
        kart = QFrame()
        kart.setObjectName("istatistikKart")
        d = QVBoxLayout(kart)
        d.setContentsMargins(16, 14, 16, 14)
        lbl_deger = QLabel("0")
        lbl_deger.setObjectName("kartDeger")
        lbl_etiket = QLabel(etiket)
        lbl_etiket.setObjectName("kartEtiket")
        d.addWidget(lbl_deger)
        d.addWidget(lbl_etiket)
        izgara.addWidget(kart, 0, sutun)
        return lbl_deger

    # ------------------------------------------------------------------
    # Sayfa 2: Akıllı Çoklu Veri Yükleme
    # ------------------------------------------------------------------
