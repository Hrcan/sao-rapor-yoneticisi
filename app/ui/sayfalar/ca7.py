"""CA-7 İş Akışları sayfası (ayrı SQLite veritabanı: data/sao_ca7.db)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, QTimer
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTableView,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.ca7.db import CA7Veritabani
from app.ca7.graf import beraber_calismaz_mi
from app.ca7.parser import ca7_dosya_ayristir, saat_bicimle
from app.ca7.sablon import ca7_akis_excel_olustur, ca7_akis_metni_uret
from app.ca7.sema import CA7AkisSemasiWidget


class _CA7IsTabloModeli(QAbstractTableModel):
    """10.000+ CA-7 işini donmadan göstermek için sanal tablo modeli."""

    _BASLIKLAR = ("Job Adı", "Tür", "Aktif", "Başlangıç", "Hedef", "Ön / Dev")

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._satirlar: list[dict[str, Any]] = []
        self._indeks: dict[str, int] = {}

    def veri_guncelle(self, satirlar: list[dict[str, Any]]) -> None:
        self.beginResetModel()
        self._satirlar = satirlar
        self._indeks = {str(s["job_adi"]).upper(): i for i, s in enumerate(satirlar)}
        self.endResetModel()

    def satir_bul(self, job_adi: str) -> int:
        return self._indeks.get(str(job_adi or "").strip().upper(), -1)

    def job_adi_getir(self, row: int) -> str:
        if 0 <= row < len(self._satirlar):
            return str(self._satirlar[row]["job_adi"])
        return ""

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._satirlar)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._BASLIKLAR)

    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            if 0 <= section < len(self._BASLIKLAR):
                return self._BASLIKLAR[section]
        return None

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        row = index.row()
        col = index.column()
        if row < 0 or row >= len(self._satirlar):
            return None
        if role == Qt.ItemDataRole.TextAlignmentRole:
            if col in (1, 2, 3, 4, 5):
                return int(Qt.AlignmentFlag.AlignCenter)
            return int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        s = self._satirlar[row]
        if col == 0:
            return s["job_adi"]
        if col == 1:
            return s["tur"]
        if col == 2:
            return "Evet" if s["aktif"] else "Hayır"
        if col == 3:
            return s["baslangic"] or "-"
        if col == 4:
            return s["bitis_hedef"] or "-"
        if col == 5:
            return f"{s['on_sart_sayisi']} / {s['devam_sayisi']}"
        return None


class CA7SayfasiMixin:
    """IBM CA-7 iş akışları, çalışma saatleri ve tam derinlikli bağımlılık ağacı sayfası."""

    def _ca7_olustur(self) -> QWidget:
        if not hasattr(self, "ca7_db"):
            self.ca7_db = CA7Veritabani()

        sayfa = QWidget()
        duzen = QVBoxLayout(sayfa)
        duzen.setContentsMargins(24, 20, 24, 20)
        duzen.setSpacing(12)

        ust = QHBoxLayout()
        baslik = QLabel("CA-7 İş Akışları")
        baslik.setObjectName("sayfaBaslik")
        ust.addWidget(baslik)
        ust.addStretch(1)

        btn_sabit = QPushButton("Sabit Dosya Seç")
        btn_sabit.clicked.connect(self._ca7_sabit_dosya_sec)

        btn_senkron = QPushButton("Senkronize Et")
        btn_senkron.setObjectName("birincilButon")
        btn_senkron.clicked.connect(self._ca7_senkronize_et)

        btn_yukle = QPushButton("Dosya Yükle (.txt)")
        btn_yukle.clicked.connect(self._ca7_dosya_yukle)

        btn_temizle = QPushButton("Veriyi Temizle")
        btn_temizle.clicked.connect(self._ca7_veriyi_temizle)

        btn_klasor = QPushButton("DB Klasörü")
        btn_klasor.clicked.connect(self._ca7_klasor_ac)

        btn_yenile = QPushButton("Yenile")
        btn_yenile.clicked.connect(self._ca7_sayfasi_yenile)

        ust.addWidget(btn_sabit)
        ust.addWidget(btn_senkron)
        ust.addWidget(btn_yukle)
        ust.addWidget(btn_temizle)
        ust.addWidget(btn_klasor)
        ust.addWidget(btn_yenile)
        duzen.addLayout(ust)

        self.lbl_ca7_ozet = QLabel("")
        self.lbl_ca7_ozet.setObjectName("bilgiMetin")
        self.lbl_ca7_ozet.setWordWrap(True)
        duzen.addWidget(self.lbl_ca7_ozet)

        ana_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Sol panel: İş listesi ve filtreler
        sol_kutu = QGroupBox("CA-7 İşleri")
        sol_duzen = QVBoxLayout(sol_kutu)

        self._ca7_ara_timer = QTimer(sayfa)
        self._ca7_ara_timer.setSingleShot(True)
        self._ca7_ara_timer.setInterval(220)
        self._ca7_ara_timer.timeout.connect(self._ca7_tablo_yenile)

        self.txt_ca7_ara = QLineEdit()
        self.txt_ca7_ara.setPlaceholderText("Job adı ara (ör. ORNEK01, APPBAT)...")
        self.txt_ca7_ara.textChanged.connect(lambda _t: self._ca7_ara_timer.start())
        sol_duzen.addWidget(self.txt_ca7_ara)

        filtre_satir = QHBoxLayout()
        self.chk_ca7_aktif = QCheckBox("Sadece Aktif")
        self.chk_ca7_aktif.stateChanged.connect(self._ca7_tablo_yenile)
        self.chk_ca7_bagli = QCheckBox("Sadece Bağımlı")
        self.chk_ca7_bagli.stateChanged.connect(self._ca7_tablo_yenile)
        self.chk_ca7_bc = QCheckBox("/ Göster")
        self.chk_ca7_bc.setToolTip("Beraber çalışmaz (/JCL - REF) kayıtlarını listede göster")
        self.chk_ca7_bc.stateChanged.connect(self._ca7_tablo_yenile)
        filtre_satir.addWidget(self.chk_ca7_aktif)
        filtre_satir.addWidget(self.chk_ca7_bagli)
        filtre_satir.addWidget(self.chk_ca7_bc)
        filtre_satir.addStretch(1)
        sol_duzen.addLayout(filtre_satir)

        self._ca7_tablo_modeli = _CA7IsTabloModeli(sayfa)
        self.tbl_ca7_isler = QTableView()
        self.tbl_ca7_isler.setModel(self._ca7_tablo_modeli)
        self.tbl_ca7_isler.setAlternatingRowColors(True)
        self.tbl_ca7_isler.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self.tbl_ca7_isler.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.tbl_ca7_isler.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.tbl_ca7_isler.verticalHeader().setVisible(False)
        self.tbl_ca7_isler.verticalHeader().setDefaultSectionSize(26)
        hdr = self.tbl_ca7_isler.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col_i, w in ((1, 48), (2, 48), (3, 72), (4, 66), (5, 70)):
            hdr.setSectionResizeMode(col_i, QHeaderView.ResizeMode.Fixed)
            self.tbl_ca7_isler.setColumnWidth(col_i, w)
        self.tbl_ca7_isler.selectionModel().currentRowChanged.connect(self._ca7_satir_degisti)
        self.tbl_ca7_isler.doubleClicked.connect(lambda _idx: self._ca7_is_secildi())
        sol_duzen.addWidget(self.tbl_ca7_isler, 1)
        ana_splitter.addWidget(sol_kutu)

        # Sağ panel: Seçili iş detayı + tam derinlikli ağaçlar
        sag_kutu = QWidget()
        sag_duzen = QVBoxLayout(sag_kutu)
        sag_duzen.setContentsMargins(0, 0, 0, 0)
        sag_duzen.setSpacing(8)

        secili_satir = QHBoxLayout()
        self.lbl_ca7_secili = QLabel("Detay ve bağımlılık ağacı görmek için soldan bir job seçin.")
        self.lbl_ca7_secili.setObjectName("bilgiMetin")
        self.lbl_ca7_secili.setWordWrap(True)
        secili_satir.addWidget(self.lbl_ca7_secili, 1)
        secili_satir.addWidget(QLabel("SCHID Filtre:"))
        self.cmb_ca7_schid = QComboBox()
        self.cmb_ca7_schid.setMinimumWidth(110)
        self.cmb_ca7_schid.addItem("Tümü", "")
        self.cmb_ca7_schid.currentIndexChanged.connect(self._ca7_schid_degisti)
        secili_satir.addWidget(self.cmb_ca7_schid)
        sag_duzen.addLayout(secili_satir)

        sekmeler = QTabWidget()

        # Sekme 1: Görsel Akış Şeması + Aynı Pencerede Zamanlama (SCHEDULES) Tablosu
        sema_sayfa = QSplitter(Qt.Orientation.Vertical)

        sema_ust_kutu = QWidget()
        sema_duzen = QVBoxLayout(sema_ust_kutu)
        sema_duzen.setContentsMargins(0, 0, 0, 0)
        sema_ust = QHBoxLayout()
        btn_sema_png = QPushButton("Şemayı PNG Kaydet")
        btn_sema_png.setObjectName("birincilButon")
        btn_sema_png.clicked.connect(self._ca7_sema_png_kaydet)
        sema_ust.addStretch(1)
        sema_ust.addWidget(btn_sema_png)
        sema_duzen.addLayout(sema_ust)
        self.w_ca7_sema = CA7AkisSemasiWidget(
            sema_ust_kutu, cift_tik_cb=self._ca7_baglanti_cift_tikla
        )
        sema_duzen.addWidget(self.w_ca7_sema, 1)
        sema_sayfa.addWidget(sema_ust_kutu)

        zam_alt_kutu = QGroupBox("Seçili İş — Zamanlama Tanımları (SCHEDULES)")
        zam_alt_duzen = QVBoxLayout(zam_alt_kutu)
        zam_alt_duzen.setContentsMargins(8, 8, 8, 8)
        self.tbl_ca7_zaman = QTableWidget(0, 8)
        self.tbl_ca7_zaman.setHorizontalHeaderLabels(
            ["SCHID", "Başlangıç (STARTM)", "Submit (SUBTM)", "Hedef (DOTM)", "LEADTM", "Tekrar", "Periyot", "Gün / Ay"]
        )
        self.tbl_ca7_zaman.setAlternatingRowColors(True)
        self.tbl_ca7_zaman.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_ca7_zaman.verticalHeader().setVisible(False)
        self.tbl_ca7_zaman.verticalHeader().setDefaultSectionSize(25)
        self.tbl_ca7_zaman.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_ca7_zaman.horizontalHeader().setStretchLastSection(True)
        self.tbl_ca7_zaman.setMinimumHeight(95)
        zam_alt_duzen.addWidget(self.tbl_ca7_zaman, 1)
        sema_sayfa.addWidget(zam_alt_kutu)
        sema_sayfa.setSizes([430, 150])
        sekmeler.addTab(sema_sayfa, "Akış Şeması (Görsel)")

        # Sekme 2: Tam Ağaç Listesi (alt alta, ferah ve kesilmeden)
        agac_sayfa = QSplitter(Qt.Orientation.Vertical)

        self._ca7_son_detay: dict[str, Any] | None = None

        on_kutu = QGroupBox("Ön Şart Ağacı (Sonuna Kadar)")
        on_duzen = QVBoxLayout(on_kutu)
        self.lbl_ca7_on_ozet = QLabel("")
        self.lbl_ca7_on_ozet.setObjectName("bilgiMetin")
        self.tree_ca7_on = QTreeWidget()
        self.tree_ca7_on.setAlternatingRowColors(True)
        self.tree_ca7_on.setHeaderLabels(["Seviye / Job Adı", "Çalışma Saatleri", "Tür / Durum"])
        self.tree_ca7_on.header().setStretchLastSection(True)
        self.tree_ca7_on.setColumnWidth(0, 290)
        self.tree_ca7_on.setColumnWidth(1, 210)
        self.tree_ca7_on.setColumnWidth(2, 130)
        self.tree_ca7_on.itemDoubleClicked.connect(self._ca7_agac_cift_tikla)
        on_duzen.addWidget(self.lbl_ca7_on_ozet)
        on_duzen.addWidget(self.tree_ca7_on, 1)

        dev_kutu = QGroupBox("Devamındaki İşler Ağacı (Sonuna Kadar)")
        dev_duzen = QVBoxLayout(dev_kutu)
        self.lbl_ca7_dev_ozet = QLabel("")
        self.lbl_ca7_dev_ozet.setObjectName("bilgiMetin")
        self.tree_ca7_dev = QTreeWidget()
        self.tree_ca7_dev.setAlternatingRowColors(True)
        self.tree_ca7_dev.setHeaderLabels(["Seviye / Job Adı", "Çalışma Saatleri", "Tür / Durum"])
        self.tree_ca7_dev.header().setStretchLastSection(True)
        self.tree_ca7_dev.setColumnWidth(0, 290)
        self.tree_ca7_dev.setColumnWidth(1, 210)
        self.tree_ca7_dev.setColumnWidth(2, 130)
        self.tree_ca7_dev.itemDoubleClicked.connect(self._ca7_agac_cift_tikla)
        dev_duzen.addWidget(self.lbl_ca7_dev_ozet)
        dev_duzen.addWidget(self.tree_ca7_dev, 1)

        agac_sayfa.addWidget(on_kutu)
        agac_sayfa.addWidget(dev_kutu)
        agac_sayfa.setSizes([240, 320])
        sekmeler.addTab(agac_sayfa, "Ağaç Listesi")

        # Sekme 3: CA-7 İş Künyesi (LJOB 12 sütun)
        zam_sayfa = QWidget()
        zam_duzen = QVBoxLayout(zam_sayfa)

        kunye_kutu = QGroupBox("CA-7 İş Künyesi (LJOB Başlık Satırı — 12 Sütun)")
        kunye_duzen = QVBoxLayout(kunye_kutu)
        self.tbl_ca7_kunye = QTableWidget(0, 3)
        self.tbl_ca7_kunye.setHorizontalHeaderLabels(["Alan", "Değer", "Açıklama"])
        self.tbl_ca7_kunye.setAlternatingRowColors(True)
        self.tbl_ca7_kunye.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_ca7_kunye.verticalHeader().setVisible(False)
        self.tbl_ca7_kunye.verticalHeader().setDefaultSectionSize(24)
        self.tbl_ca7_kunye.setColumnWidth(0, 170)
        self.tbl_ca7_kunye.setColumnWidth(1, 210)
        self.tbl_ca7_kunye.horizontalHeader().setStretchLastSection(True)
        kunye_duzen.addWidget(self.tbl_ca7_kunye, 1)
        zam_duzen.addWidget(kunye_kutu, 1)
        sekmeler.addTab(zam_sayfa, "İş Künyesi")

        # Sekme 3: Akış Şablonu (Metin / TXT / Excel)
        sablon_sayfa = QWidget()
        sablon_duzen = QVBoxLayout(sablon_sayfa)
        sablon_arac = QHBoxLayout()
        btn_sablon_kopyala = QPushButton("Şablonu Kopyala")
        btn_sablon_kopyala.clicked.connect(self._ca7_sablon_kopyala)
        btn_sablon_txt = QPushButton("Metin (.txt) Kaydet")
        btn_sablon_txt.clicked.connect(self._ca7_sablon_txt_kaydet)
        btn_sablon_xlsx = QPushButton("Excel (.xlsx) Şablon")
        btn_sablon_xlsx.setObjectName("birincilButon")
        btn_sablon_xlsx.clicked.connect(self._ca7_sablon_excel_kaydet)
        sablon_arac.addWidget(btn_sablon_kopyala)
        sablon_arac.addWidget(btn_sablon_txt)
        sablon_arac.addWidget(btn_sablon_xlsx)
        sablon_arac.addStretch(1)
        sablon_duzen.addLayout(sablon_arac)

        self.txt_ca7_sablon = QPlainTextEdit()
        self.txt_ca7_sablon.setReadOnly(True)
        self.txt_ca7_sablon.setFont(QFont("Consolas", 9))
        self.txt_ca7_sablon.setPlaceholderText(
            "Okunabilir akış şablonu görmek için soldan bir job seçin..."
        )
        sablon_duzen.addWidget(self.txt_ca7_sablon, 1)
        sekmeler.addTab(sablon_sayfa, "Akış Şablonu")

        # Sekme 5: Silinen Akışlar (önceki dosyada olup yeni dosyada olmayanlar)
        silinen_sayfa = QWidget()
        silinen_duzen = QVBoxLayout(silinen_sayfa)
        self.lbl_ca7_silinen_ozet = QLabel("Önceki yüklemede olup son senkronizasyonda kaybolan iş ve bağlantılar.")
        self.lbl_ca7_silinen_ozet.setObjectName("bilgiMetin")
        self.tbl_ca7_silinen = QTableWidget(0, 5)
        self.tbl_ca7_silinen.setHorizontalHeaderLabels(["Tarih", "Tür", "Job Adı", "Hedef / Detay", "Kaynak Dosya"])
        self.tbl_ca7_silinen.setAlternatingRowColors(True)
        self.tbl_ca7_silinen.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_ca7_silinen.verticalHeader().setVisible(False)
        self.tbl_ca7_silinen.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_ca7_silinen.horizontalHeader().setStretchLastSection(True)
        silinen_duzen.addWidget(self.lbl_ca7_silinen_ozet)
        silinen_duzen.addWidget(self.tbl_ca7_silinen, 1)
        sekmeler.addTab(silinen_sayfa, "Silinen Akışlar")

        self._ca7_sekmeler = sekmeler
        self._ca7_sema_guncel = False
        self._ca7_agac_guncel = False
        self._ca7_kunye_guncel = False
        self._ca7_sablon_guncel = False
        self._ca7_sekmeler.currentChanged.connect(self._ca7_sekme_degisti)

        sag_duzen.addWidget(sekmeler, 1)
        ana_splitter.addWidget(sag_kutu)
        ana_splitter.setSizes([380, 740])
        duzen.addWidget(ana_splitter, 1)
        return sayfa

    def _ca7_sayfasi_yenile(self) -> None:
        if not hasattr(self, "tbl_ca7_isler"):
            return
        ozet = self.ca7_db.ozet_istatistikler()
        sabit_yol = self.ca7_db.ayar_getir("sabit_dosya_yolu", "")
        sabit_bilgi = f"  •  Sabit dosya: {sabit_yol}" if sabit_yol else "  •  Sabit dosya: (seçilmedi)"
        son = f"  •  Son dosya: {ozet['son_dosya']} ({ozet['son_yukleme']})" if ozet["son_dosya"] else ""
        self.lbl_ca7_ozet.setText(
            f"Ayrı CA-7 DB: {ozet['db_yolu']}  •  "
            f"İş: {ozet['is_sayisi']}  •  "
            f"Zamanlama: {ozet['zamanlama_sayisi']}  •  "
            f"Bağlantı: {ozet['baglanti_sayisi']}  •  "
            f"Silinen: {ozet.get('silinen_sayisi', 0)}{son}{sabit_bilgi}"
        )
        self._ca7_tablo_yenile()
        self._ca7_silinen_yenile()

    def _ca7_tablo_yenile(self) -> None:
        if not hasattr(self, "tbl_ca7_isler"):
            return
        satirlar = self.ca7_db.is_listele(
            arama=self.txt_ca7_ara.text(),
            sadece_aktif=self.chk_ca7_aktif.isChecked(),
            sadece_bagli=self.chk_ca7_bagli.isChecked(),
            beraber_calismaz_goster=self.chk_ca7_bc.isChecked(),
        )
        sel_model = self.tbl_ca7_isler.selectionModel()
        if sel_model is not None:
            sel_model.blockSignals(True)
        self._ca7_tablo_modeli.veri_guncelle(satirlar)
        if sel_model is not None:
            sel_model.blockSignals(False)

    def _ca7_satir_degisti(self, current: QModelIndex, _previous: QModelIndex) -> None:
        if not current.isValid():
            return
        job = self._ca7_tablo_modeli.job_adi_getir(current.row())
        if job:
            self._ca7_detay_goster(job)

    def _ca7_is_secildi(self) -> None:
        idx = self.tbl_ca7_isler.currentIndex()
        if not idx.isValid():
            return
        job = self._ca7_tablo_modeli.job_adi_getir(idx.row())
        if job:
            self._ca7_detay_goster(job)

    def _ca7_baglanti_cift_tikla(self, job_adi: str) -> None:
        hedef = str(job_adi or "").strip().upper()
        if not hedef:
            return
        if beraber_calismaz_mi(hedef):
            asil_is = hedef.lstrip("/")
            if asil_is and self.ca7_db.is_var_mi(asil_is):
                self._ca7_detay_goster(asil_is)
                return
        self._ca7_detay_goster(hedef)

    def _ca7_agac_cift_tikla(self, item: QTreeWidgetItem) -> None:
        job_adi = item.data(0, Qt.ItemDataRole.UserRole)
        if job_adi:
            self._ca7_baglanti_cift_tikla(str(job_adi))

    def _ca7_silinen_yenile(self) -> None:
        if not hasattr(self, "tbl_ca7_silinen"):
            return
        satirlar = self.ca7_db.silinen_listele(limit=500)
        self.tbl_ca7_silinen.setRowCount(len(satirlar))
        for r, s in enumerate(satirlar):
            for c, val in enumerate(
                (s["silinme_tarihi"], s["kayit_tipi"], s["job_adi"], s["detay"], s["kaynak_dosya"])
            ):
                self.tbl_ca7_silinen.setItem(r, c, QTableWidgetItem(str(val or "")))
        self.lbl_ca7_silinen_ozet.setText(
            f"Toplam {len(satirlar)} silinen iş/bağlantı kaydı gösteriliyor."
        )

    def _ca7_schid_degisti(self) -> None:
        if self._ca7_son_detay:
            job_adi = self._ca7_son_detay["is"]["job_adi"]
            secili_schid = self.cmb_ca7_schid.currentData() or None
            self._ca7_detay_goster(job_adi, schid=secili_schid)

    def _ca7_sekme_degisti(self, indeks: int) -> None:
        """Görünmeyen ağır sekmeleri (Ağaç Listesi, Akış Şablonu, Künye) yalnızca açıldığında doldurur."""
        if not self._ca7_son_detay:
            return
        detay = self._ca7_son_detay
        if indeks == 0 and not self._ca7_sema_guncel:
            if hasattr(self, "w_ca7_sema"):
                self.w_ca7_sema.ciz(detay)
            self._ca7_sema_guncel = True
        elif indeks == 1 and not self._ca7_agac_guncel:
            self._ca7_agac_doldur(self.tree_ca7_on, self.lbl_ca7_on_ozet, detay["on_sart_agaci"])
            self._ca7_agac_doldur(self.tree_ca7_dev, self.lbl_ca7_dev_ozet, detay["devam_agaci"])
            self._ca7_agac_guncel = True
        elif indeks == 2 and not self._ca7_kunye_guncel:
            self._ca7_kunye_doldur(detay["is"])
            self._ca7_kunye_guncel = True
        elif indeks == 3 and not self._ca7_sablon_guncel:
            self._ca7_sablon_doldur_gerekirse()

    def _ca7_sablon_doldur_gerekirse(self) -> None:
        if self._ca7_son_detay and not self._ca7_sablon_guncel and hasattr(self, "txt_ca7_sablon"):
            self.txt_ca7_sablon.setPlainText(ca7_akis_metni_uret(self._ca7_son_detay))
            self._ca7_sablon_guncel = True

    def _ca7_kunye_doldur(self, is_b: dict[str, Any]) -> None:
        if not hasattr(self, "tbl_ca7_kunye"):
            return
        son_ham = is_b.get("son_calisma", "") or "-"
        son_trh = is_b.get("son_calisma_tarih", "") or "-"
        son_gosterim = f"{son_trh}  ({son_ham})" if son_ham != "-" and son_trh != son_ham else son_ham
        kunye_satirlari = [
            ("JOB", is_b["job_adi"], "İş (Job) adı"),
            ("JCL ID", is_b.get("jcl_id", "") or "-", "JCL kütüphane indeksi"),
            ("MEMBER", is_b.get("member", "") or "-", "JCL PDS üye adı"),
            ("SYSTEM", is_b.get("system", "") or "-", "Sistem / uygulama adı"),
            ("USER ID", is_b.get("user_id", "") or "-", "Kullanıcı kimliği"),
            ("MAIN ID", is_b.get("tur", "") or "-", "Çalışacağı ortam (ALL / XPJ / SY1)"),
            ("PROSE", is_b.get("prose", "") or "-", "Prose doküman numarası (*NONE* = yok)"),
            ("SCHED", "YES (Aktif)" if is_b.get("aktif", True) else "NO (Pasif)", "Otomatik çizelgeleniyor mu"),
            ("STEPS", str(is_b.get("step_sayisi", 0)), "JCL içindeki adım (STEP) sayısı"),
            ("DDS", str(is_b.get("dd_sayisi", 0)), "JCL içindeki DD (dosya tanım) sayısı"),
            ("RUNS", str(is_b.get("calisma_sayisi", 0)), "Toplam çalışma sayısı"),
            ("LAST-RUN", son_gosterim, "Son çalışma (Jülyen YYDDD/HHMM → tarih)"),
            ("CALENDAR", is_b.get("takvim", "") or "-", "Kullanılan CA-7 takvim adı"),
        ]
        self.tbl_ca7_kunye.setRowCount(len(kunye_satirlari))
        for r, (alan, deger, aciklama) in enumerate(kunye_satirlari):
            self.tbl_ca7_kunye.setItem(r, 0, QTableWidgetItem(alan))
            self.tbl_ca7_kunye.setItem(r, 1, QTableWidgetItem(deger))
            self.tbl_ca7_kunye.setItem(r, 2, QTableWidgetItem(aciklama))

    def _ca7_detay_goster(self, job_adi: str, schid: str | None = None) -> None:
        try:
            detay = self.ca7_db.is_detay(job_adi, schid=schid)
        except KeyError:
            return

        if hasattr(self, "cmb_ca7_schid"):
            self.cmb_ca7_schid.blockSignals(True)
            self.cmb_ca7_schid.clear()
            self.cmb_ca7_schid.addItem("Tümü", "")
            for s_id in detay.get("schidler", []):
                self.cmb_ca7_schid.addItem(f"SCHID={s_id}", s_id)
            idx_s = self.cmb_ca7_schid.findData(schid or "")
            self.cmb_ca7_schid.setCurrentIndex(idx_s if idx_s >= 0 else 0)
            self.cmb_ca7_schid.blockSignals(False)

        self._ca7_son_detay = detay
        self._ca7_sema_guncel = False
        self._ca7_agac_guncel = False
        self._ca7_kunye_guncel = False
        self._ca7_sablon_guncel = False
        is_b = detay["is"]

        # Sol iş listesinde yeni merkez işi O(1) indeksle seçili hale getir (sinyal döngüsü olmadan)
        if hasattr(self, "tbl_ca7_isler") and hasattr(self, "_ca7_tablo_modeli"):
            satir_no = self._ca7_tablo_modeli.satir_bul(str(is_b["job_adi"]))
            if satir_no >= 0:
                sel_model = self.tbl_ca7_isler.selectionModel()
                if sel_model is not None:
                    sel_model.blockSignals(True)
                idx_model = self._ca7_tablo_modeli.index(satir_no, 0)
                self.tbl_ca7_isler.selectRow(satir_no)
                self.tbl_ca7_isler.scrollTo(idx_model)
                if sel_model is not None:
                    sel_model.blockSignals(False)

        aktif_yazi = "Aktif" if is_b["aktif"] else "Pasif"
        self.lbl_ca7_secili.setText(
            f"Seçili İş: {is_b['job_adi']}  •  Tür: {is_b['tur'] or '-'}  •  "
            f"Durum: {aktif_yazi}  •  Saat Özeti: {is_b['zaman_ozeti']}  •  "
            f"Doğrudan Ön Şart: {len(detay['dogrudan_on_sartlar'])}  •  "
            f"Doğrudan Devam: {len(detay['dogrudan_devamlar'])}"
        )

        # Çalışma saatleri tablosu (her zaman hafif, doğrudan güncelle)
        zamanlar = detay["zamanlamalar"]
        self.tbl_ca7_zaman.setRowCount(len(zamanlar))
        for r, z in enumerate(zamanlar):
            tekrar = "-"
            if z.get("repeat_int"):
                tekrar = (
                    f"Her {saat_bicimle(z['repeat_int'])} "
                    f"(x{z.get('repeat_count', '')}, bitiş {saat_bicimle(z.get('repeat_stop', ''))})"
                )
            gun_ay = str(z.get("gunler", ""))
            if z.get("aylar"):
                gun_ay += f" | Ay: {z['aylar']}"
            if z.get("haftalar"):
                gun_ay += f" | Hafta: {z['haftalar']}"
            degerler = [
                str(z.get("schid", "")),
                saat_bicimle(z.get("startm", "")) or "-",
                saat_bicimle(z.get("subtm", "")) or "-",
                saat_bicimle(z.get("dotm", "")) or "-",
                saat_bicimle(z.get("leadtm", "")) or "-",
                tekrar,
                str(z.get("periyot_tipi", "") or "-"),
                gun_ay or "-",
            ]
            for c, val in enumerate(degerler):
                self.tbl_ca7_zaman.setItem(r, c, QTableWidgetItem(val))

        # Yalnızca aktif sekmeyi hemen çiz; diğer sekmeler açıldığında tembel yüklenir
        aktif_sekme = self._ca7_sekmeler.currentIndex() if hasattr(self, "_ca7_sekmeler") else 0
        self._ca7_sekme_degisti(aktif_sekme)

    def _ca7_agac_doldur(
        self,
        agac_widget: QTreeWidget,
        ozet_label: QLabel,
        agac_veri: dict[str, Any],
    ) -> None:
        agac_widget.setUpdatesEnabled(False)
        try:
            agac_widget.clear()

            def _ekle(ebeveyn: QTreeWidgetItem | None, dugum: dict[str, Any]) -> QTreeWidgetItem:
                ad = dugum["job_adi"]
                seviye = int(dugum.get("derinlik", 0))
                tur = str(dugum.get("tur", "") or "-")
                bc = bool(dugum.get("beraber_calismaz", beraber_calismaz_mi(ad)))
                if dugum.get("dongu"):
                    durum = f"{tur} / DÖNGÜ"
                elif bc:
                    durum = "Beraber Çalışmaz"
                elif tur == "REF":
                    durum = "Dış / REF"
                else:
                    durum = f"{tur} / {'Aktif' if dugum.get('aktif', True) else 'Pasif'}"

                ek_etiket = ""
                if dugum.get("dongu"):
                    ek_etiket = " [DÖNGÜ]"
                elif bc:
                    ek_etiket = " [BERABER ÇALIŞMAZ]"
                etiket = f"[S{seviye}] {ad}{ek_etiket}"
                saat = str(dugum.get("zaman_ozeti", "") or "-")
                if saat == "Zamanlama yok":
                    saat = "-"
                satir_item = QTreeWidgetItem([etiket, saat, durum])
                satir_item.setData(0, Qt.ItemDataRole.UserRole, ad)
                if bc:
                    asil_ad = ad.lstrip("/") or ad
                    aciklama = (
                        f"{ad} — Beraber Çalışmama (Mutual Exclusion) Kuralı\n"
                        f"'{asil_ad}' işiyle aynı anda çalışmamayı ifade eder; alt dalları açılmaz.\n"
                        "İlgili işe gitmek için çift tıklayın."
                    )
                    for col_i in range(3):
                        satir_item.setToolTip(col_i, aciklama)
                if seviye == 0:
                    f = satir_item.font(0)
                    f.setBold(True)
                    satir_item.setFont(0, f)
                if dugum.get("dongu"):
                    satir_item.setForeground(0, QColor("#DC2626"))
                    satir_item.setForeground(2, QColor("#DC2626"))
                elif bc:
                    satir_item.setForeground(0, QColor("#DB2777"))
                    satir_item.setForeground(2, QColor("#DB2777"))
                elif tur == "REF":
                    satir_item.setForeground(0, QColor("#6B7280"))
                    satir_item.setForeground(2, QColor("#6B7280"))
                elif tur == "XPJ":
                    satir_item.setForeground(2, QColor("#2563EB"))
                if ebeveyn is None:
                    agac_widget.addTopLevelItem(satir_item)
                else:
                    ebeveyn.addChild(satir_item)
                for cocuk in dugum.get("cocuklar", []):
                    _ekle(satir_item, cocuk)
                return satir_item

            _ekle(None, agac_veri["kok"])
            if int(agac_veri.get("toplam_bagli_is", 0)) > 300:
                agac_widget.expandToDepth(1)
            else:
                agac_widget.expandAll()
        finally:
            agac_widget.setUpdatesEnabled(True)

        bc_n = int(agac_veri.get("beraber_calismaz_sayisi", 0))
        bc_not = f" ({bc_n} beraber çalışmaz)" if bc_n > 0 else ""
        ek = "  •  ⚠ Döngü tespit edildi" if agac_veri.get("dongu_var") else ""
        if agac_veri.get("kesildi"):
            ek += "  •  ⚠ Güvenlik sınırında kesildi"
        ozet_label.setText(
            f"Toplam bağlı iş: {agac_veri['toplam_bagli_is']}{bc_not}  •  "
            f"Derinlik: {agac_veri['maks_derinlik']}{ek}"
        )

    def _ca7_dosya_yukle(self) -> None:
        baslangic = Path.cwd() / "ornek_veriler"
        if not baslangic.exists():
            baslangic = Path.cwd()
        dosya, _ = QFileDialog.getOpenFileName(
            self,
            "IBM CA-7 Çıktı Dosyası Seç",
            str(baslangic),
            "Metin Dosyaları (*.txt);;Tüm Dosyalar (*.*)",
        )
        if not dosya:
            return

        cevap = QMessageBox.question(
            self,
            "CA-7 Verisi Yükle",
            "Mevcut CA-7 veritabanı temizlenip seçilen dosya yüklensin mi?\n"
            "('Hayır' derseniz mevcut kayıtların üzerine birleştirilir.)",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No
            | QMessageBox.StandardButton.Cancel,
        )
        if cevap == QMessageBox.StandardButton.Cancel:
            return
        temizle = cevap == QMessageBox.StandardButton.Yes

        def _yukle() -> dict[str, int]:
            veri = ca7_dosya_ayristir(dosya)
            return self.ca7_db.veri_yukle(veri, temizle=temizle)

        def _tamam(sonuc: dict[str, int]) -> None:
            self.db.log_ekle(
                "CA-7 verisi yüklendi",
                f"İş: {sonuc['is_sayisi']}, Bağlantı: {sonuc['baglanti_sayisi']}",
                kaynak=Path(dosya).name,
            )
            self._ca7_sayfasi_yenile()
            QMessageBox.information(
                self,
                "CA-7 Yüklendi",
                f"Dosya: {Path(dosya).name}\n"
                f"İş sayısı: {sonuc['is_sayisi']}\n"
                f"Bağlantı sayısı: {sonuc['baglanti_sayisi']}\n"
                f"DB: {self.ca7_db.db_yolu}",
            )

        self._arka_planda_calistir(
            "CA-7 dosyası ayrıştırılıyor ve ayrı veritabanına kaydediliyor...",
            _yukle,
            _tamam,
            lambda m: QMessageBox.critical(self, "CA-7 Yükleme Hatası", m),
        )

    def _ca7_sema_png_kaydet(self) -> None:
        if not self._ca7_son_detay:
            QMessageBox.information(self, "Bilgi", "Lütfen önce soldan bir job seçin.")
            return
        job = self._ca7_son_detay["is"]["job_adi"].replace("/", "_")
        varsayilan = Path.cwd() / "cikti_raporlar" / f"CA7_Sema_{job}.png"
        dosya, _ = QFileDialog.getSaveFileName(
            self,
            "CA-7 Akış Şemasını PNG Olarak Kaydet",
            str(varsayilan),
            "PNG Görseli (*.png)",
        )
        if not dosya:
            return
        try:
            self.w_ca7_sema.png_kaydet(dosya)
            QMessageBox.information(self, "Kaydedildi", f"Görsel akış şeması kaydedildi:\n{dosya}")
        except Exception as hata:
            QMessageBox.critical(self, "PNG Kayıt Hatası", str(hata))

    def _ca7_sablon_kopyala(self) -> None:
        if not self._ca7_son_detay:
            QMessageBox.information(self, "Bilgi", "Lütfen önce soldan bir job seçin.")
            return
        self._ca7_sablon_doldur_gerekirse()
        pano = QApplication.clipboard()
        if pano is not None:
            pano.setText(self.txt_ca7_sablon.toPlainText())
        QMessageBox.information(self, "Kopyalandı", "CA-7 akış şablonu panoya kopyalandı.")

    def _ca7_sablon_txt_kaydet(self) -> None:
        if not self._ca7_son_detay:
            QMessageBox.information(self, "Bilgi", "Lütfen önce soldan bir job seçin.")
            return
        self._ca7_sablon_doldur_gerekirse()
        job = self._ca7_son_detay["is"]["job_adi"].replace("/", "_")
        varsayilan = Path.cwd() / "cikti_raporlar" / f"CA7_Akis_{job}.txt"
        dosya, _ = QFileDialog.getSaveFileName(
            self,
            "CA-7 Akış Şablonunu Metin Olarak Kaydet",
            str(varsayilan),
            "Metin Dosyası (*.txt)",
        )
        if not dosya:
            return
        try:
            Path(dosya).parent.mkdir(parents=True, exist_ok=True)
            Path(dosya).write_text(self.txt_ca7_sablon.toPlainText(), encoding="utf-8")
            QMessageBox.information(self, "Kaydedildi", f"Şablon kaydedildi:\n{dosya}")
        except Exception as hata:
            QMessageBox.critical(self, "Kayıt Hatası", str(hata))

    def _ca7_sablon_excel_kaydet(self) -> None:
        if not self._ca7_son_detay:
            QMessageBox.information(self, "Bilgi", "Lütfen önce soldan bir job seçin.")
            return
        detay = self._ca7_son_detay
        job = detay["is"]["job_adi"].replace("/", "_")
        varsayilan = Path.cwd() / "cikti_raporlar" / f"CA7_Akis_{job}.xlsx"
        dosya, _ = QFileDialog.getSaveFileName(
            self,
            "CA-7 Akış Şablonunu Excel Olarak Kaydet",
            str(varsayilan),
            "Excel Dosyası (*.xlsx)",
        )
        if not dosya:
            return
        self._arka_planda_calistir(
            "CA-7 Excel şablonu oluşturuluyor...",
            lambda: ca7_akis_excel_olustur(dosya, detay),
            lambda _sonuc: QMessageBox.information(self, "Kaydedildi", f"Excel şablonu kaydedildi:\n{dosya}"),
            lambda m: QMessageBox.critical(self, "Excel Hatası", m),
        )

    def _ca7_sabit_dosya_sec(self) -> None:
        baslangic = Path.cwd() / "ornek_veriler"
        if not baslangic.exists():
            baslangic = Path.cwd()
        dosya, _ = QFileDialog.getOpenFileName(
            self,
            "Sürekli Okunacak Sabit CA-7 Dosyasını Seç",
            str(baslangic),
            "Metin Dosyaları (*.txt);;Tüm Dosyalar (*.*)",
        )
        if not dosya:
            return
        self.ca7_db.ayar_kaydet("sabit_dosya_yolu", dosya)
        self.db.log_ekle("CA-7 sabit dosya yolu ayarlandı", dosya, kaynak=Path(dosya).name)
        self._ca7_sayfasi_yenile()
        QMessageBox.information(
            self,
            "Sabit Dosya Kaydedildi",
            f"Sabit CA-7 kaynağı ayarlandı:\n{dosya}\n\n"
            "Artık 'Senkronize Et' butonuna tıklayarak yalnızca değişiklikleri işleyebilirsiniz.",
        )

    def _ca7_senkronize_et(self) -> None:
        dosya = self.ca7_db.ayar_getir("sabit_dosya_yolu", "").strip()
        if not dosya:
            self._ca7_sabit_dosya_sec()
            dosya = self.ca7_db.ayar_getir("sabit_dosya_yolu", "").strip()
            if not dosya:
                return
        if not Path(dosya).exists():
            QMessageBox.warning(self, "Dosya Bulunamadı", f"Sabit CA-7 dosyası bulunamadı:\n{dosya}")
            return

        def _senkron() -> dict[str, int]:
            veri = ca7_dosya_ayristir(dosya)
            return self.ca7_db.senkronize_et(veri)

        def _tamam(sonuc: dict[str, int]) -> None:
            ozet = (
                f"Eklenen İş: {sonuc['eklenen_is']}\n"
                f"Güncellenen İş: {sonuc['guncellenen_is']}\n"
                f"Değişmeyen İş: {sonuc['degismeyen_is']}\n"
                f"Silinen (arşive taşınan) İş: {sonuc['silinen_is']}\n\n"
                f"Eklenen/Güncellenen Bağlantı: {sonuc['eklenen_bag']}\n"
                f"Değişmeyen Bağlantı: {sonuc['degismeyen_bag']}\n"
                f"Silinen (arşive taşınan) Bağlantı: {sonuc['silinen_bag']}"
            )
            self.db.log_ekle(
                "CA-7 senkronizasyon tamamlandı",
                ozet.replace("\n", " | "),
                kaynak=Path(dosya).name,
            )
            self._ca7_sayfasi_yenile()
            QMessageBox.information(self, "CA-7 Senkronizasyon Özeti", ozet)

        self._arka_planda_calistir(
            "Sabit CA-7 dosyası okunuyor ve farklar senkronize ediliyor...",
            _senkron,
            _tamam,
            lambda m: QMessageBox.critical(self, "Senkronizasyon Hatası", m),
        )

    def _ca7_veriyi_temizle(self) -> None:
        cevap = QMessageBox.question(
            self,
            "CA-7 Verisini Temizle",
            "data/sao_ca7.db içindeki TÜM işler, zamanlamalar, bağımlılıklar ve "
            "silinen akışlar silinecek.\nBu işlem ana rapor veritabanını etkilemez. Onaylıyor musunuz?",
        )
        if cevap != QMessageBox.StandardButton.Yes:
            return
        self.ca7_db.tumunu_temizle()
        self._ca7_son_detay = None
        if hasattr(self, "w_ca7_sema"):
            self.w_ca7_sema.temizle()
        if hasattr(self, "tbl_ca7_zaman"):
            self.tbl_ca7_zaman.setRowCount(0)
        if hasattr(self, "tbl_ca7_kunye"):
            self.tbl_ca7_kunye.setRowCount(0)
        self.db.log_ekle("CA-7 veritabanı temizlendi", str(self.ca7_db.db_yolu), seviye="UYARI")
        self._ca7_sayfasi_yenile()

    def _ca7_klasor_ac(self) -> None:
        klasor = Path(self.ca7_db.db_yolu).parent
        if not klasor.exists():
            QMessageBox.information(self, "Bilgi", "CA-7 veritabanı klasörü henüz oluşmadı.")
            return
        try:
            os.startfile(str(klasor))  # type: ignore[attr-defined]
        except Exception as hata:
            QMessageBox.warning(self, "Hata", f"Klasör açılamadı:\n{hata}")
