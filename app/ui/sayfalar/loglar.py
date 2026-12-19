"""İşlem Logları sayfası ve filtreleme metotları."""

from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)



class LoglarSayfasiMixin:
    """İşlem Logları sayfası ve filtreleme metotları."""

    def _loglar_olustur(self) -> QWidget:
        sayfa = QWidget()
        duzen = QVBoxLayout(sayfa)
        duzen.setContentsMargins(24, 20, 24, 20)
        duzen.setSpacing(12)

        baslik = QLabel("İşlem Logları")
        baslik.setObjectName("sayfaBaslik")
        duzen.addWidget(baslik)

        filtre = QHBoxLayout()
        self.txt_log_ara = QLineEdit()
        self.txt_log_ara.setPlaceholderText("İşlem, detay veya dosya adı ara...")
        self.txt_log_ara.textChanged.connect(self._log_tablo_yenile)

        self.cmb_log_seviye = QComboBox()
        self.cmb_log_seviye.setMinimumWidth(120)
        self.cmb_log_seviye.addItems(["Tümü", "BILGI", "UYARI", "HATA"])
        self.cmb_log_seviye.currentIndexChanged.connect(self._log_tablo_yenile)

        btn_yenile = QPushButton("Yenile")
        btn_yenile.clicked.connect(self._log_tablo_yenile)

        btn_dosya_ac = QPushButton("Log Dosyasını Aç")
        btn_dosya_ac.setObjectName("birincilButon")
        btn_dosya_ac.clicked.connect(self._log_dosyasi_ac)

        filtre.addWidget(self.txt_log_ara, 1)
        filtre.addWidget(QLabel("Seviye:"))
        filtre.addWidget(self.cmb_log_seviye)
        filtre.addWidget(btn_yenile)
        filtre.addWidget(btn_dosya_ac)
        duzen.addLayout(filtre)

        self.lbl_log_bilgi = QLabel("")
        self.lbl_log_bilgi.setObjectName("bilgiMetin")
        duzen.addWidget(self.lbl_log_bilgi)

        splitter = QSplitter(Qt.Orientation.Vertical)
        self.tbl_loglar = QTableWidget(0, 5)
        self.tbl_loglar.setHorizontalHeaderLabels(["Tarih-Saat", "Seviye", "İşlem", "Kaynak", "Detay"])
        self.tbl_loglar.setAlternatingRowColors(True)
        self.tbl_loglar.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_loglar.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_loglar.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tbl_loglar.setWordWrap(False)
        self.tbl_loglar.verticalHeader().setVisible(False)
        self.tbl_loglar.verticalHeader().setDefaultSectionSize(28)
        hdr = self.tbl_loglar.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.tbl_loglar.setColumnWidth(0, 155)
        self.tbl_loglar.setColumnWidth(1, 80)
        self.tbl_loglar.setColumnWidth(2, 195)
        self.tbl_loglar.setColumnWidth(3, 210)
        self.tbl_loglar.itemSelectionChanged.connect(self._log_detay_goster)
        splitter.addWidget(self.tbl_loglar)

        detay_kutu = QGroupBox("Seçili Log Kaydı (Tam Metin)")
        detay_duzen = QVBoxLayout(detay_kutu)
        self.txt_log_detay = QPlainTextEdit()
        self.txt_log_detay.setReadOnly(True)
        self.txt_log_detay.setMinimumHeight(85)
        self.txt_log_detay.setPlaceholderText("Tam detayı görmek için yukarıdan bir satır seçin...")
        detay_duzen.addWidget(self.txt_log_detay)
        splitter.addWidget(detay_kutu)
        splitter.setSizes([460, 110])
        duzen.addWidget(splitter, 1)
        return sayfa

    def _log_tablo_yenile(self) -> None:
        if not hasattr(self, "tbl_loglar"):
            return
        arama = self.txt_log_ara.text()
        seviye = self.cmb_log_seviye.currentText()
        satirlar = self.db.log_listele(arama=arama, seviye=seviye, limit=500)
        self.tbl_loglar.setRowCount(len(satirlar))

        renk_harita = {
            "HATA": QColor("#EF4444"),
            "UYARI": QColor("#F59E0B"),
            "BILGI": QColor("#10B981"),
        }
        for r, s in enumerate(satirlar):
            degerler = [s["zaman"], s["seviye"], s["islem"], s["kaynak"], s["detay"]]
            for c, val in enumerate(degerler):
                it = QTableWidgetItem("" if val is None else str(val))
                if c == 1:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    f = it.font()
                    f.setBold(True)
                    it.setFont(f)
                    renk = renk_harita.get(str(val).upper())
                    if renk:
                        it.setForeground(renk)
                self.tbl_loglar.setItem(r, c, it)
        self.lbl_log_bilgi.setText(
            f"{len(satirlar)} log kaydı gösteriliyor  •  Dosya: {self.db.log_dosya_yolu()}"
        )

    def _log_detay_goster(self) -> None:
        satir = self.tbl_loglar.currentRow()
        if satir < 0:
            self.txt_log_detay.clear()
            return
        zaman = self.tbl_loglar.item(satir, 0).text()
        seviye = self.tbl_loglar.item(satir, 1).text()
        islem = self.tbl_loglar.item(satir, 2).text()
        kaynak = self.tbl_loglar.item(satir, 3).text()
        detay = self.tbl_loglar.item(satir, 4).text()
        self.txt_log_detay.setPlainText(
            f"Tarih-Saat : {zaman}\n"
            f"Seviye     : {seviye}\n"
            f"İşlem      : {islem}\n"
            f"Kaynak     : {kaynak or '-'}\n"
            f"Detay      : {detay or '-'}"
        )

    def _log_dosyasi_ac(self) -> None:
        yol = self.db.log_dosya_yolu()
        if not yol.exists():
            QMessageBox.information(self, "Bilgi", "Henüz log dosyası oluşmadı.")
            return
        try:
            os.startfile(str(yol))  # type: ignore[attr-defined]
        except Exception as hata:
            QMessageBox.warning(self, "Hata", f"Log dosyası açılamadı:\n{hata}")

    # ------------------------------------------------------------------
    # Sayfa 6: Analiz (COBIT DS13 / ITIL)
    # ------------------------------------------------------------------
