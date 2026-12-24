"""Ortak arayüz yardımcı fonksiyonları ve iletişim kutuları."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.db import VARSAYILAN_KATEGORILER


def _tablo_hazirla(basliklar: list[str]) -> QTableWidget:
    tablo = QTableWidget(0, len(basliklar))
    tablo.setHorizontalHeaderLabels(basliklar)
    tablo.setAlternatingRowColors(True)
    tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    tablo.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
    tablo.verticalHeader().setVisible(False)
    tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    tablo.setSortingEnabled(True)
    return tablo


class _SiraliTabloItem(QTableWidgetItem):
    """Görünür metinden farklı bir anahtarla (örn. YYYY-MM) sıralama yapan tablo hücresi."""

    def __lt__(self, diger: QTableWidgetItem) -> bool:
        kendi = self.data(Qt.ItemDataRole.UserRole)
        obur = diger.data(Qt.ItemDataRole.UserRole)
        if kendi is not None and obur is not None:
            return str(kendi) < str(obur)
        return super().__lt__(diger)


def _tablo_doldur(tablo: QTableWidget, satirlar: list[list[Any]]) -> None:
    siralama = tablo.isSortingEnabled()
    tablo.setUpdatesEnabled(False)
    try:
        tablo.setSortingEnabled(False)
        tablo.setRowCount(len(satirlar))
        for r, satir in enumerate(satirlar):
            for c, deger in enumerate(satir):
                if isinstance(deger, tuple) and len(deger) == 2:
                    metin, anahtar = deger
                    item = _SiraliTabloItem(str(metin))
                    item.setData(Qt.ItemDataRole.UserRole, anahtar)
                else:
                    item = QTableWidgetItem()
                    if isinstance(deger, (int, float)):
                        item.setData(Qt.ItemDataRole.DisplayRole, deger)
                        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    else:
                        item.setText("" if deger is None else str(deger))
                tablo.setItem(r, c, item)
        tablo.setSortingEnabled(siralama)
    finally:
        tablo.setUpdatesEnabled(True)


class KaydirilabilirMesajPenceresi(QDialog):
    """Uzun dosya listelerinde ekran dışına taşmayan, kaydırılabilir bilgi/onay penceresi."""

    def __init__(
        self,
        parent: QWidget | None,
        baslik: str,
        ozet: str,
        detay_metin: str,
        onay_modu: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(baslik)
        self.setModal(True)

        # Ekran boyutuna göre güvenli genişlik ve yükseklik belirle
        ekran = self.screen().availableGeometry() if self.screen() else None
        genislik = min(820, int(ekran.width() * 0.7)) if ekran else 780
        yukseklik = min(560, int(ekran.height() * 0.75)) if ekran else 520
        self.setMinimumSize(540, 320)
        self.resize(genislik, yukseklik)

        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(18, 16, 18, 16)
        duzen.setSpacing(12)

        lbl_ozet = QLabel(ozet)
        lbl_ozet.setWordWrap(True)
        lbl_ozet.setStyleSheet("font-weight: 600; font-size: 13px;")
        duzen.addWidget(lbl_ozet)

        txt_detay = QPlainTextEdit()
        txt_detay.setReadOnly(True)
        txt_detay.setPlainText(detay_metin)
        txt_detay.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        duzen.addWidget(txt_detay, 1)

        butonlar = QDialogButtonBox()
        btn_kopyala = butonlar.addButton("Metni Kopyala", QDialogButtonBox.ButtonRole.ActionRole)
        btn_kopyala.clicked.connect(
            lambda: (
                QApplication.clipboard().setText(f"{ozet}\n\n{detay_metin}"),
                btn_kopyala.setText("Kopyalandı ✓"),
            )
        )

        if onay_modu:
            btn_evet = butonlar.addButton("Evet, Yine de Yükle", QDialogButtonBox.ButtonRole.YesRole)
            btn_hayir = butonlar.addButton("Hayır, Atla", QDialogButtonBox.ButtonRole.NoRole)
            btn_hayir.setDefault(True)
            btn_evet.clicked.connect(self.accept)
            btn_hayir.clicked.connect(self.reject)
        else:
            btn_ok = butonlar.addButton(QDialogButtonBox.StandardButton.Ok)
            btn_ok.setText("Tamam")
            btn_ok.setDefault(True)
            butonlar.accepted.connect(self.accept)
        duzen.addWidget(butonlar)


class DosyaSurukleAlani(QFrame):
    """Birden fazla .txt/.xlsx dosyasını sürükleyip bırakmayı destekleyen alan."""

    dosyalar_birakildi = Signal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("surukleAlan")
        self.setAcceptDrops(True)
        self.setMinimumHeight(112)

        duzen = QVBoxLayout(self)
        duzen.setAlignment(Qt.AlignmentFlag.AlignCenter)
        duzen.setSpacing(6)

        lbl_baslik = QLabel("Dosyaları Buraya Sürükleyip Bırakın")
        lbl_baslik.setObjectName("surukleBaslik")
        lbl_baslik.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_alt = QLabel(
            "Karışık .TXT / .xlsx dosyalarını tek seferde atabilirsiniz — tür ve dönem otomatik algılanır"
        )
        lbl_alt.setObjectName("surukleAlt")
        lbl_alt.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_sec = QPushButton("Çoklu Dosya Seç (.TXT / .xlsx)")
        self.btn_sec.setObjectName("birincilButon")

        duzen.addWidget(lbl_baslik)
        duzen.addWidget(lbl_alt)
        duzen.addWidget(self.btn_sec, alignment=Qt.AlignmentFlag.AlignCenter)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        yollar: list[str] = []
        for url in event.mimeData().urls():
            yerel = url.toLocalFile()
            if yerel and Path(yerel).suffix.lower() in (".txt", ".xlsx", ".xlsm"):
                yollar.append(yerel)
        if yollar:
            self.dosyalar_birakildi.emit(yollar)
        event.acceptProposedAction()


class EkipDuzenleDialog(QDialog):
    """Ekip ekleme ve düzenleme iletişim kutusu."""

    def __init__(self, parent: QWidget | None = None, ad: str = "", kategori: str = "Yazılım") -> None:
        super().__init__(parent)
        self.setWindowTitle("Ekip Bilgisi")
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.txt_ad = QLineEdit(ad)
        self.txt_ad.setPlaceholderText("Örn: YGDB012 veya AnaSistemlerSMS")
        self.cmb_kategori = QComboBox()
        self.cmb_kategori.setEditable(True)
        self.cmb_kategori.addItems(VARSAYILAN_KATEGORILER)
        self.cmb_kategori.setCurrentText(kategori or "Yazılım")

        form.addRow("Ekip Adı:", self.txt_ad)
        form.addRow("Kategori:", self.cmb_kategori)
        layout.addLayout(form)

        butonlar = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        butonlar.button(QDialogButtonBox.StandardButton.Save).setText("Kaydet")
        butonlar.button(QDialogButtonBox.StandardButton.Cancel).setText("İptal")
        butonlar.accepted.connect(self.accept)
        butonlar.rejected.connect(self.reject)
        layout.addWidget(butonlar)

    def degerler(self) -> tuple[str, str]:
        return self.txt_ad.text().strip(), self.cmb_kategori.currentText().strip() or "Yazılım"


class JclAtamaDialog(QDialog):
    """JCL -> Sorumlu Ekip eşleştirme iletişim kutusu."""

    def __init__(
        self,
        ekipler: list[dict[str, Any]],
        parent: QWidget | None = None,
        jcl_adi: str = "",
        ekip_id: int | None = None,
        aciklama: str = "",
        jcl_kilitli: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("JCL Ekip Eşleştirme")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.txt_jcl = QLineEdit(jcl_adi)
        self.txt_jcl.setPlaceholderText("Örn: PONTI185")
        self.txt_jcl.setReadOnly(jcl_kilitli)

        self.cmb_ekip = QComboBox()
        self.cmb_ekip.addItem("— Atanmamış —", None)
        secili_indeks = 0
        for idx, ekip in enumerate(ekipler, start=1):
            self.cmb_ekip.addItem(f"{ekip['ad']} ({ekip['kategori']})", ekip["id"])
            if ekip_id is not None and ekip["id"] == ekip_id:
                secili_indeks = idx
        self.cmb_ekip.setCurrentIndex(secili_indeks)

        self.txt_aciklama = QLineEdit(aciklama)
        self.txt_aciklama.setPlaceholderText("İsteğe bağlı açıklama")

        form.addRow("JCL Adı:", self.txt_jcl)
        form.addRow("Sorumlu Ekip:", self.cmb_ekip)
        form.addRow("Açıklama:", self.txt_aciklama)
        layout.addLayout(form)

        butonlar = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        butonlar.button(QDialogButtonBox.StandardButton.Save).setText("Kaydet")
        butonlar.button(QDialogButtonBox.StandardButton.Cancel).setText("İptal")
        butonlar.accepted.connect(self.accept)
        butonlar.rejected.connect(self.reject)
        layout.addWidget(butonlar)

    def degerler(self) -> tuple[str, int | None, str]:
        return (
            self.txt_jcl.text().strip().upper(),
            self.cmb_ekip.currentData(),
            self.txt_aciklama.text().strip(),
        )
