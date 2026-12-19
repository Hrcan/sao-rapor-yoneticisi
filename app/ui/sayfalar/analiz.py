"""Analiz (Kronik Hatalar, Darboğazlar, Dönem Karşılaştırma) sayfası."""

from __future__ import annotations


from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.exporters import donem_etiketi
from app.themes import koyu_tema_mi
from app.ui.bilesenler import (
    _tablo_doldur,
    _tablo_hazirla,
)
from app.ui.charts import GrafanaBarPanel


class AnalizSayfasiMixin:
    """Analiz (Kronik Hatalar, Darboğazlar, Dönem Karşılaştırma) sayfası."""

    def _analiz_olustur(self) -> QWidget:
        sayfa = QWidget()
        duzen = QVBoxLayout(sayfa)
        duzen.setContentsMargins(24, 20, 24, 20)
        duzen.setSpacing(12)

        baslik = QLabel("Analiz (COBIT DS13 / ITIL)")
        baslik.setObjectName("sayfaBaslik")
        duzen.addWidget(baslik)

        sekmeler = QTabWidget()

        # Sekme 1: Kronik / Tekrarlayan Hatalı İşler (Problem Management)
        sekme_kronik = QWidget()
        dk = QVBoxLayout(sekme_kronik)
        dk.setSpacing(10)
        lbl_k_aciklama = QLabel(
            "Birden fazla ayda tekrar tekrar hata veren işleri listeler — ITIL Problem Yönetimi (kök neden adayı)."
        )
        lbl_k_aciklama.setObjectName("bilgiMetin")
        dk.addWidget(lbl_k_aciklama)

        k_ust = QHBoxLayout()
        k_ust.addWidget(QLabel("Dönem Penceresi:"))
        self.cmb_kronik_pencere = QComboBox()
        self.cmb_kronik_pencere.addItem("Tüm Zamanlar", None)
        self.cmb_kronik_pencere.addItem("Son 3 Ay", 3)
        self.cmb_kronik_pencere.addItem("Son 6 Ay", 6)
        self.cmb_kronik_pencere.addItem("Son 9 Ay", 9)
        self.cmb_kronik_pencere.addItem("Son 12 Ay (1 Yıl)", 12)
        self.cmb_kronik_pencere.addItem("Son 24 Ay (2 Yıl)", 24)
        self.cmb_kronik_pencere.currentIndexChanged.connect(self._kronik_tablo_yenile)
        k_ust.addWidget(self.cmb_kronik_pencere)
        k_ust.addSpacing(12)
        k_ust.addWidget(QLabel("En Az Tekrar:"))
        self.cmb_kronik_min = QComboBox()
        self.cmb_kronik_min.setMinimumWidth(95)
        for ay_n in range(1, 25):
            self.cmb_kronik_min.addItem(f"{ay_n} Ay", ay_n)
        self.cmb_kronik_min.setCurrentIndex(1)  # Varsayılan: 2 Ay
        self.cmb_kronik_min.currentIndexChanged.connect(self._kronik_tablo_yenile)
        k_ust.addWidget(self.cmb_kronik_min)
        k_ust.addStretch()
        self.lbl_kronik_ozet = QLabel("")
        self.lbl_kronik_ozet.setObjectName("bilgiMetin")
        k_ust.addWidget(self.lbl_kronik_ozet)
        dk.addLayout(k_ust)

        self.pnl_kronik_grafik = GrafanaBarPanel("En Çok Hata Üreten Kronik İşler (İlk 8)")
        self.pnl_kronik_grafik.canvas.setMinimumHeight(180)
        dk.addWidget(self.pnl_kronik_grafik)

        self.tbl_kronik = _tablo_hazirla(
            [
                "JCL Adı",
                "Tekrar (Ay)",
                "Toplam Hata",
                "Aylık Ort.",
                "Son Dönem",
                "Son Hata Tarihi",
                "Sorumlu Ekip",
                "Kategori",
            ]
        )
        dk.addWidget(self.tbl_kronik, 1)
        sekmeler.addTab(sekme_kronik, "Kronik Hatalı İşler (Problem)")

        # Sekme 2: Çalışma Başına Ortalama Süre / Darboğazlar (Capacity Management)
        sekme_dar = QWidget()
        dd = QVBoxLayout(sekme_dar)
        dd.setSpacing(10)
        lbl_d_aciklama = QLabel(
            "Tek seferde en uzun süren darboğaz işleri (Toplam Süre ÷ Çalışma Sayısı) gösterir — ITIL Kapasite Yönetimi."
        )
        lbl_d_aciklama.setObjectName("bilgiMetin")
        dd.addWidget(lbl_d_aciklama)

        d_ust = QHBoxLayout()
        d_ust.addWidget(QLabel("Dönem:"))
        self.cmb_dar_donem = QComboBox()
        self.cmb_dar_donem.setMinimumWidth(150)
        self.cmb_dar_donem.currentIndexChanged.connect(self._darbogaz_tablo_yenile)
        d_ust.addWidget(self.cmb_dar_donem)
        d_ust.addSpacing(12)
        d_ust.addWidget(QLabel("Rapor Türü:"))
        self.cmb_dar_tur = QComboBox()
        self.cmb_dar_tur.addItem("Tüm Gün", "UZUN_TUM_GUN")
        self.cmb_dar_tur.addItem("Mesai Saatleri", "UZUN_GUNICI")
        self.cmb_dar_tur.currentIndexChanged.connect(self._darbogaz_tablo_yenile)
        d_ust.addWidget(self.cmb_dar_tur)
        d_ust.addStretch()
        self.lbl_dar_ozet = QLabel("")
        self.lbl_dar_ozet.setObjectName("bilgiMetin")
        d_ust.addWidget(self.lbl_dar_ozet)
        dd.addLayout(d_ust)

        self.pnl_dar_grafik = GrafanaBarPanel("Çalışma Başına En Uzun Süren İşler (İlk 8)")
        self.pnl_dar_grafik.canvas.setMinimumHeight(180)
        dd.addWidget(self.pnl_dar_grafik)

        self.tbl_darbogaz = _tablo_hazirla(
            [
                "JCL Adı",
                "Ort. Süre (dk/çalışma)",
                "Toplam Süre (dk)",
                "Çalışma Sayısı",
                "Sorumlu Ekip",
                "Kategori",
            ]
        )
        dd.addWidget(self.tbl_darbogaz, 1)
        sekmeler.addTab(sekme_dar, "Ortalama Süre / Darboğazlar (Kapasite)")

        # Sekme 3: Dönem Karşılaştırma (CSI Delta)
        sekme_delta = QWidget()
        dl = QVBoxLayout(sekme_delta)
        dl.setSpacing(10)
        lbl_l_aciklama = QLabel(
            "Seçili ayı bir önceki ayla kıyaslar: ilk kez hata verenler, iyileşenler ve hatası artan/azalanlar — ITIL Sürekli İyileştirme."
        )
        lbl_l_aciklama.setObjectName("bilgiMetin")
        dl.addWidget(lbl_l_aciklama)

        l_ust = QHBoxLayout()
        l_ust.addWidget(QLabel("Seçili Dönem:"))
        self.cmb_delta_donem = QComboBox()
        self.cmb_delta_donem.setMinimumWidth(150)
        self.cmb_delta_donem.currentIndexChanged.connect(self._delta_tablo_yenile)
        l_ust.addWidget(self.cmb_delta_donem)
        l_ust.addSpacing(12)
        l_ust.addWidget(QLabel("Durum:"))
        self.cmb_delta_durum = QComboBox()
        self.cmb_delta_durum.addItem("Tümü", None)
        self.cmb_delta_durum.addItem("Yeni Giren", "Yeni Giren")
        self.cmb_delta_durum.addItem("Artan", "Artan")
        self.cmb_delta_durum.addItem("İyileşen", "İyileşen")
        self.cmb_delta_durum.addItem("Azalan", "Azalan")
        self.cmb_delta_durum.addItem("Aynı", "Aynı")
        self.cmb_delta_durum.currentIndexChanged.connect(self._delta_tablo_yenile)
        l_ust.addWidget(self.cmb_delta_durum)
        l_ust.addSpacing(12)
        self.lbl_delta_ozet = QLabel("")
        self.lbl_delta_ozet.setObjectName("bilgiMetin")
        l_ust.addWidget(self.lbl_delta_ozet, 1)
        dl.addLayout(l_ust)

        self.pnl_delta_grafik = GrafanaBarPanel("Dönem Değişim Özeti (JCL Sayısı)")
        self.pnl_delta_grafik.canvas.setMinimumHeight(150)
        dl.addWidget(self.pnl_delta_grafik)

        self.tbl_delta = _tablo_hazirla(
            [
                "JCL Adı",
                "Durum",
                "Önceki Hata",
                "Yeni Hata",
                "Fark",
                "Sorumlu Ekip",
            ]
        )
        dl.addWidget(self.tbl_delta, 1)
        sekmeler.addTab(sekme_delta, "Dönem Karşılaştırma (Yeni / İyileşen)")

        duzen.addWidget(sekmeler, 1)
        return sayfa

    def _analiz_donemlerini_yukle(self) -> None:
        if not hasattr(self, "cmb_dar_donem"):
            return
        uzun_donemler = sorted(
            {
                str(d["donem"])
                for d in self._donem_onbellek
                if d["rapor_turu"] in ("UZUN_TUM_GUN", "UZUN_GUNICI")
            },
            reverse=True,
        )
        onceki_u = self.cmb_dar_donem.currentData()
        self.cmb_dar_donem.blockSignals(True)
        self.cmb_dar_donem.clear()
        self.cmb_dar_donem.addItem("Tüm Zamanlar", "SON_0")
        self.cmb_dar_donem.addItem("Son 3 Ay", "SON_3")
        self.cmb_dar_donem.addItem("Son 6 Ay", "SON_6")
        self.cmb_dar_donem.addItem("Son 9 Ay", "SON_9")
        self.cmb_dar_donem.addItem("Son 12 Ay (1 Yıl)", "SON_12")
        self.cmb_dar_donem.addItem("Son 24 Ay (2 Yıl)", "SON_24")
        for dm in uzun_donemler:
            self.cmb_dar_donem.addItem(donem_etiketi(dm), dm)
        idx_u = self.cmb_dar_donem.findData(onceki_u) if onceki_u else 0
        self.cmb_dar_donem.setCurrentIndex(idx_u if idx_u >= 0 else 0)
        self.cmb_dar_donem.blockSignals(False)

        hatali_donemler = sorted(
            {
                str(d["donem"])
                for d in self._donem_onbellek
                if d["rapor_turu"] == "HATALI_PROD"
            },
            reverse=True,
        )
        onceki_h = self.cmb_delta_donem.currentData()
        self.cmb_delta_donem.blockSignals(True)
        self.cmb_delta_donem.clear()
        for dm in hatali_donemler:
            self.cmb_delta_donem.addItem(donem_etiketi(dm), dm)
        idx_h = self.cmb_delta_donem.findData(onceki_h) if onceki_h else 0
        self.cmb_delta_donem.setCurrentIndex(idx_h if idx_h >= 0 else 0)
        self.cmb_delta_donem.blockSignals(False)

        self._kronik_tablo_yenile()
        self._darbogaz_tablo_yenile()
        self._delta_tablo_yenile()

    def _kronik_tablo_yenile(self) -> None:
        if not hasattr(self, "tbl_kronik"):
            return
        koyu = koyu_tema_mi(self._tema)
        son_ay = self.cmb_kronik_pencere.currentData()
        min_tekrar = int(self.cmb_kronik_min.currentData() or 2)
        satirlar = self.db.kronik_hatali_isler(son_ay=son_ay, min_tekrar=min_tekrar)
        _tablo_doldur(
            self.tbl_kronik,
            [
                [
                    r["jcl_adi"],
                    r["donem_sayisi"],
                    r["toplam_hata"],
                    r["ort_hata"],
                    (donem_etiketi(r["son_donem"]), r["son_donem"]),
                    r["son_hata_trh"],
                    r["ekip_adi"],
                    r["kategori"],
                ]
                for r in satirlar
            ],
        )
        # Varsayılan olarak en çok tekrar eden / en çok hata veren en üstte
        self.tbl_kronik.sortItems(1, Qt.SortOrder.DescendingOrder)
        if hasattr(self, "pnl_kronik_grafik"):
            sirali_grafik = sorted(satirlar, key=lambda r: float(r["toplam_hata"]), reverse=True)[:8]
            top8 = [(r["jcl_adi"], float(r["toplam_hata"])) for r in sirali_grafik]
            pencere_yazi = f"Son {son_ay} Ay" if son_ay else "Tüm Zamanlar"
            self.pnl_kronik_grafik.veri_ayarla(
                top8,
                f"{pencere_yazi} • En az {min_tekrar} ay tekrar • Toplam hata sayısına göre",
                birim="hata",
                renk_bas="#EF4444",
                renk_son="#F59E0B",
                koyu_tema=koyu,
            )
        self.lbl_kronik_ozet.setText(f"{len(satirlar)} kronik JCL tespit edildi")

    def _darbogaz_tablo_yenile(self) -> None:
        if not hasattr(self, "tbl_darbogaz"):
            return
        koyu = koyu_tema_mi(self._tema)
        secim = self.cmb_dar_donem.currentData()
        tur = self.cmb_dar_tur.currentData() or "UZUN_TUM_GUN"
        donem = None
        son_ay = None
        if isinstance(secim, str) and secim.startswith("SON_"):
            son_ay = int(secim.split("_")[1])
            etiket = self.cmb_dar_donem.currentText()
        else:
            donem = secim
            etiket = donem_etiketi(donem) if donem else "-"
        satirlar = self.db.ortalama_sure_darbogazlari(donem=donem, rapor_turu=tur, son_ay=son_ay)
        _tablo_doldur(
            self.tbl_darbogaz,
            [
                [
                    r["jcl_adi"],
                    r["ort_sure_dk"],
                    r["sure_dakika"],
                    r["calisma_sayisi"],
                    r["ekip_adi"],
                    r["kategori"],
                ]
                for r in satirlar
            ],
        )
        # Varsayılan olarak çalışma başına ortalama süresi en yüksek olan en üstte
        self.tbl_darbogaz.sortItems(1, Qt.SortOrder.DescendingOrder)
        if hasattr(self, "pnl_dar_grafik"):
            top8 = [(r["jcl_adi"], float(r["ort_sure_dk"])) for r in satirlar[:8]]
            self.pnl_dar_grafik.veri_ayarla(
                top8,
                f"{etiket} • Çalışma başına ortalama süre (dk)",
                birim="dk/çalışma",
                renk_bas="#2563EB",
                renk_son="#06B6D4",
                koyu_tema=koyu,
            )
        self.lbl_dar_ozet.setText(f"{etiket} • {len(satirlar)} JCL listelendi")

    def _delta_tablo_yenile(self) -> None:
        if not hasattr(self, "tbl_delta"):
            return
        koyu = koyu_tema_mi(self._tema)
        donem = self.cmb_delta_donem.currentData()
        if not donem:
            self.tbl_delta.setRowCount(0)
            self.lbl_delta_ozet.setText("Karşılaştırılacak hatalı işler dönemi yok")
            return
        sonuc = self.db.donem_karsilastirma(str(donem))
        if not sonuc["onceki_donem"]:
            self.tbl_delta.setRowCount(0)
            self.lbl_delta_ozet.setText("Karşılaştırma için önceki bir dönem gerekli")
            return
        ozet = sonuc["ozet"]
        self.lbl_delta_ozet.setText(
            f"{donem_etiketi(sonuc['onceki_donem'])} → {donem_etiketi(str(donem))}  •  "
            f"Yeni: {ozet.get('Yeni Giren', 0)}  |  İyileşen: {ozet.get('İyileşen', 0)}  |  "
            f"Artan: {ozet.get('Artan', 0)}  |  Azalan: {ozet.get('Azalan', 0)}"
        )
        if hasattr(self, "pnl_delta_grafik"):
            grafik_veri = [
                ("İyileşen", float(ozet.get("İyileşen", 0))),
                ("Yeni Giren", float(ozet.get("Yeni Giren", 0))),
                ("Artan", float(ozet.get("Artan", 0))),
                ("Azalan", float(ozet.get("Azalan", 0))),
                ("Aynı", float(ozet.get("Aynı", 0))),
            ]
            self.pnl_delta_grafik.veri_ayarla(
                grafik_veri,
                f"{donem_etiketi(sonuc['onceki_donem'])} → {donem_etiketi(str(donem))} değişim dağılımı",
                birim="JCL",
                renk_bas="#8B5CF6",
                renk_son="#10B981",
                koyu_tema=koyu,
            )

        durum_filtre = self.cmb_delta_durum.currentData() if hasattr(self, "cmb_delta_durum") else None
        satirlar = [
            r for r in sonuc["satirlar"] if not durum_filtre or r["durum"] == durum_filtre
        ]
        # Öncelik sırasını koru: Yeni Giren -> Artan -> Azalan -> İyileşen -> Aynı
        oncelik = {"Yeni Giren": 0, "Artan": 1, "Azalan": 2, "İyileşen": 3, "Aynı": 4}
        satirlar.sort(key=lambda r: (oncelik.get(r["durum"], 9), -abs(r["fark"]), r["jcl_adi"]))

        self.tbl_delta.setSortingEnabled(False)
        _tablo_doldur(
            self.tbl_delta,
            [
                [
                    r["jcl_adi"],
                    r["durum"],
                    r["onceki_hata"],
                    r["yeni_hata"],
                    r["fark"],
                    r["ekip_adi"],
                ]
                for r in satirlar
            ],
        )
        renkler = {
            "Yeni Giren": QColor("#EF4444"),
            "İyileşen": QColor("#10B981"),
            "Artan": QColor("#F97316"),
            "Azalan": QColor("#3B82F6"),
        }
        for i, r in enumerate(satirlar):
            hucre = self.tbl_delta.item(i, 1)
            renk = renkler.get(r["durum"])
            if hucre is not None and renk is not None:
                hucre.setForeground(renk)

    # ------------------------------------------------------------------
    # Ortak Yenileme & Yedekleme
    # ------------------------------------------------------------------
