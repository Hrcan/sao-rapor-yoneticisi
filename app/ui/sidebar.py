"""Seçenek 2: Gruplu menü + arama + sol vurgu çubuğu + canlı alt durum kartı (Grafana/Supabase tarzı)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


# (grup_basligi, [(sayfa_indeksi, kisa_ad, tam_ad), ...])
SIDEBAR_GRUPLARI: list[tuple[str, list[tuple[int, str, str]]]] = [
    (
        "GENEL",
        [
            (0, "Ana Sayfa", "Ana Sayfa (Yönetim Paneli)"),
            (1, "Genel Bakış", "Genel Bakış (Grafikler)"),
        ],
    ),
    (
        "OPERASYON",
        [
            (2, "Veri Yükleme", "Veri Yükleme"),
            (8, "CA-7 İş Akışları", "CA-7 İş Akışları"),
            (4, "Raporlar ve Excel", "Raporlar ve Excel Çıktı"),
        ],
    ),
    (
        "ENVANTER",
        [
            (3, "JCL && Ekipler", "JCL ve Ekipler"),
            (6, "Analiz (DS13 / ITIL)", "Analiz (DS13 / ITIL)"),
        ],
    ),
    (
        "SİSTEM",
        [
            (7, "Veritabanı Yönetimi", "Veritabanı Yönetimi"),
            (5, "İşlem Logları", "İşlem Logları"),
            (9, "Kullanım Kılavuzu", "Kullanım Kılavuzu"),
        ],
    ),
]


class _MenuSatirButon(QWidget):
    """Aktif sol vurgu çubuklu + canlı rozetli sidebar menü öğesi."""

    tiklandi = Signal(int)

    def __init__(self, indeks: int, kisa_ad: str, tam_ad: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.indeks = indeks
        self.arama_metni = f"{kisa_ad} {tam_ad}".lower().replace("&&", "ve")
        self._rozet_deger = 0

        duzen = QHBoxLayout(self)
        duzen.setContentsMargins(0, 0, 0, 0)
        duzen.setSpacing(0)

        self.btn = QPushButton(f"  {kisa_ad}")
        self.btn.setObjectName("yanMenuBtn")
        self.btn.setCheckable(True)
        self.btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn.setMinimumHeight(34)
        self.btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.btn.setToolTip(tam_ad)
        self.btn.clicked.connect(lambda: self.tiklandi.emit(self.indeks))
        duzen.addWidget(self.btn)

        self.lbl_rozet = QLabel("", self.btn)
        self.lbl_rozet.setObjectName("yanRozet")
        self.lbl_rozet.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_rozet.hide()

    def _rozet_konumla(self) -> None:
        if self._rozet_deger <= 0:
            self.lbl_rozet.hide()
            return
        yazi = "99+" if self._rozet_deger > 99 else str(self._rozet_deger)
        self.lbl_rozet.setText(yazi)
        gen = max(24, len(yazi) * 8 + 10)
        self.lbl_rozet.setGeometry(self.btn.width() - gen - 10, (self.btn.height() - 18) // 2, gen, 18)
        self.lbl_rozet.show()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._rozet_konumla()

    def aktif_ayarla(self, aktif: bool) -> None:
        self.btn.setChecked(aktif)
        self.btn.setProperty("aktif", "true" if aktif else "false")
        self.btn.style().unpolish(self.btn)
        self.btn.style().polish(self.btn)

    def rozet_ayarla(self, deger: int, uyari: bool = False) -> None:
        self._rozet_deger = max(0, int(deger))
        self.lbl_rozet.setProperty("uyari", "true" if uyari else "false")
        self.lbl_rozet.style().unpolish(self.lbl_rozet)
        self.lbl_rozet.style().polish(self.lbl_rozet)
        self._rozet_konumla()


class ModernSidebar(QFrame):
    """Seçenek 2: Sabit genişlikte gruplu, aramalı, canlı alt durum kartlı sidebar."""

    currentRowChanged = Signal(int)

    def __init__(self, baslik: str, alt_baslik: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("yanPanel")
        self.setFixedWidth(248)
        self._aktif_indeks = 0
        self._butonlar: dict[int, _MenuSatirButon] = {}
        self._gruplar: list[tuple[QLabel, list[_MenuSatirButon]]] = []

        self.duzen = QVBoxLayout(self)
        self.duzen.setContentsMargins(14, 16, 14, 14)
        self.duzen.setSpacing(4)

        self.lbl_baslik = QLabel(baslik)
        self.lbl_baslik.setObjectName("uygulamaBaslik")
        self.lbl_alt = QLabel(alt_baslik)
        self.lbl_alt.setObjectName("uygulamaAlt")
        self.duzen.addWidget(self.lbl_baslik)
        self.duzen.addWidget(self.lbl_alt)

        # Menü içi hızlı arama
        self.txt_ara = QLineEdit()
        self.txt_ara.setObjectName("yanArama")
        self.txt_ara.setPlaceholderText("Menüde ara...")
        self.txt_ara.setClearButtonEnabled(True)
        self.txt_ara.textChanged.connect(self._filtrele)
        self.duzen.addWidget(self.txt_ara)

        # Gruplu navigasyon öğeleri
        for grup_ad, ogeler in SIDEBAR_GRUPLARI:
            lbl_g = QLabel(grup_ad)
            lbl_g.setObjectName("yanGrupBaslik")
            self.duzen.addWidget(lbl_g)
            grup_satirlari: list[_MenuSatirButon] = []
            for indeks, kisa_ad, tam_ad in ogeler:
                satir = _MenuSatirButon(indeks, kisa_ad, tam_ad, self)
                satir.tiklandi.connect(self.setCurrentRow)
                self.duzen.addWidget(satir)
                self._butonlar[indeks] = satir
                grup_satirlari.append(satir)
            self._gruplar.append((lbl_g, grup_satirlari))

        self.duzen.addStretch(1)

        # Alt canlı sistem durum kartı (Supabase / Grafana tarzı)
        self.durum_kart = QFrame()
        self.durum_kart.setObjectName("yanDurumKart")
        dk_duzen = QVBoxLayout(self.durum_kart)
        dk_duzen.setContentsMargins(10, 8, 10, 8)
        dk_duzen.setSpacing(2)
        self.lbl_durum_ana = QLabel("● Ana DB: yükleniyor...")
        self.lbl_durum_ana.setObjectName("yanDurumMetin")
        self.lbl_durum_ca7 = QLabel("● CA-7 DB: yükleniyor...")
        self.lbl_durum_ca7.setObjectName("yanDurumMetin")
        self.lbl_durum_kullanici = QLabel("")
        self.lbl_durum_kullanici.setObjectName("yanDurumAlt")
        dk_duzen.addWidget(self.lbl_durum_ana)
        dk_duzen.addWidget(self.lbl_durum_ca7)
        dk_duzen.addWidget(self.lbl_durum_kullanici)
        self.duzen.addWidget(self.durum_kart)

        self.setCurrentRow(0)

    def _filtrele(self, metin: str) -> None:
        aranan = metin.strip().lower()
        for lbl_g, satirlar in self._gruplar:
            gorunen = 0
            for s in satirlar:
                eslesiyor = (not aranan) or (aranan in s.arama_metni)
                s.setVisible(eslesiyor)
                if eslesiyor:
                    gorunen += 1
            lbl_g.setVisible(gorunen > 0)

    def alt_widget_ekle(self, widget: QWidget) -> None:
        self.duzen.addWidget(widget)

    def setCurrentRow(self, indeks: int) -> None:
        if indeks not in self._butonlar:
            return
        degisti = self._aktif_indeks != indeks
        self._aktif_indeks = indeks
        for idx, satir in self._butonlar.items():
            satir.aktif_ayarla(idx == indeks)
        if degisti:
            self.currentRowChanged.emit(indeks)

    def currentRow(self) -> int:
        return self._aktif_indeks

    def rozet_guncelle(self, eslesmemis: int, anomali: int) -> None:
        if 3 in self._butonlar:
            self._butonlar[3].rozet_ayarla(eslesmemis, uyari=False)
        if 6 in self._butonlar:
            self._butonlar[6].rozet_ayarla(anomali, uyari=True)

    def durum_guncelle(self, ana_ozet: str, ca7_ozet: str, kullanici: str) -> None:
        self.lbl_durum_ana.setText(f"<span style='color:#10B981;'>●</span> {ana_ozet}")
        self.lbl_durum_ca7.setText(f"<span style='color:#38BDF8;'>●</span> {ca7_ozet}")
        self.lbl_durum_kullanici.setText(kullanici)
