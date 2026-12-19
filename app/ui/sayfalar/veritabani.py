"""Veritabanı görüntüleme ve tam yetkili yönetim sayfası."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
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


class _SatirEklePenceresi(QDialog):
    """Seçili tabloya yeni satır eklemek için dinamik form penceresi."""

    def __init__(self, parent: QWidget, tablo_adi: str, sutunlar: list[str]) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Yeni Satır Ekle — {tablo_adi}")
        self.setMinimumWidth(420)
        self._alanlar: dict[str, QLineEdit] = {}

        duzen = QVBoxLayout(self)
        form = QFormLayout()
        for sutun in sutunlar:
            girdi = QLineEdit()
            if sutun.lower() == "id":
                girdi.setPlaceholderText("(otomatik için boş bırakın)")
            else:
                girdi.setPlaceholderText("NULL için boş bırakabilirsiniz")
            self._alanlar[sutun] = girdi
            form.addRow(sutun + ":", girdi)
        duzen.addLayout(form)

        butonlar = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        butonlar.accepted.connect(self.accept)
        butonlar.rejected.connect(self.reject)
        duzen.addWidget(butonlar)

    def degerler(self) -> dict[str, Any]:
        sonuc: dict[str, Any] = {}
        for sutun, girdi in self._alanlar.items():
            metin = girdi.text()
            if metin != "":
                sonuc[sutun] = metin
        return sonuc


def _boyut_metni(bayt: int) -> str:
    if bayt >= 1024 * 1024:
        return f"{bayt / (1024 * 1024):.2f} MB"
    if bayt >= 1024:
        return f"{bayt / 1024:.1f} KB"
    return f"{bayt} B"


class VeritabaniSayfasiMixin:
    """Aktif SQLite veritabanını inceleme, düzenleme ve SQL çalıştırma sayfası."""

    def _veritabani_olustur(self) -> QWidget:
        sayfa = QWidget()
        duzen = QVBoxLayout(sayfa)
        duzen.setContentsMargins(24, 20, 24, 20)
        duzen.setSpacing(12)

        ust = QHBoxLayout()
        baslik = QLabel("Veritabanı Yönetimi")
        baslik.setObjectName("sayfaBaslik")
        ust.addWidget(baslik)
        ust.addStretch(1)

        btn_klasor = QPushButton("Klasörü Aç")
        btn_klasor.clicked.connect(self._db_klasor_ac)
        btn_yenile = QPushButton("Yenile")
        btn_yenile.setObjectName("birincilButon")
        btn_yenile.clicked.connect(self._db_sayfasi_yenile)
        ust.addWidget(btn_klasor)
        ust.addWidget(btn_yenile)
        duzen.addLayout(ust)

        self.lbl_db_bilgi = QLabel("")
        self.lbl_db_bilgi.setObjectName("bilgiMetin")
        self.lbl_db_bilgi.setWordWrap(True)
        self.lbl_db_bilgi.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        duzen.addWidget(self.lbl_db_bilgi)

        self._db_aktif_tablo = ""
        self._db_aktif_sutunlar: list[str] = []
        self._db_yukleniyor = False
        self._db_sql_modu = False

        ana_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Sol panel: Tablo listesi ve satır sayıları
        sol_kutu = QGroupBox("Tablolar")
        sol_duzen = QVBoxLayout(sol_kutu)
        self.tbl_db_tablolar = QTableWidget(0, 2)
        self.tbl_db_tablolar.setHorizontalHeaderLabels(["Tablo", "Kayıt"])
        self.tbl_db_tablolar.setAlternatingRowColors(True)
        self.tbl_db_tablolar.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_db_tablolar.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_db_tablolar.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tbl_db_tablolar.verticalHeader().setVisible(False)
        self.tbl_db_tablolar.verticalHeader().setDefaultSectionSize(28)
        sol_hdr = self.tbl_db_tablolar.horizontalHeader()
        sol_hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        sol_hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.tbl_db_tablolar.setColumnWidth(1, 70)
        self.tbl_db_tablolar.itemSelectionChanged.connect(self._db_tablo_secildi)
        sol_duzen.addWidget(self.tbl_db_tablolar)
        ana_splitter.addWidget(sol_kutu)

        # Sağ panel: Veri görüntüleme/düzenleme + SQL konsolu
        sag_splitter = QSplitter(Qt.Orientation.Vertical)

        veri_kutu = QGroupBox("Tablo Verisi (Hücreye çift tıklayarak düzenleyebilirsiniz)")
        veri_duzen = QVBoxLayout(veri_kutu)

        arac = QHBoxLayout()
        self.txt_db_ara = QLineEdit()
        self.txt_db_ara.setPlaceholderText("Tablo içinde ara...")
        self.txt_db_ara.textChanged.connect(self._db_tablo_verisi_yukle)

        self.cmb_db_limit = QComboBox()
        for lim in ("100", "250", "500", "1000"):
            self.cmb_db_limit.addItem(lim, int(lim))
        self.cmb_db_limit.setCurrentIndex(1)
        self.cmb_db_limit.currentIndexChanged.connect(self._db_tablo_verisi_yukle)

        self.btn_db_satir_ekle = QPushButton("Satır Ekle")
        self.btn_db_satir_ekle.clicked.connect(self._db_satir_ekle)

        self.btn_db_satir_sil = QPushButton("Seçili Satırı Sil")
        self.btn_db_satir_sil.clicked.connect(self._db_satir_sil)

        arac.addWidget(self.txt_db_ara, 1)
        arac.addWidget(QLabel("Limit:"))
        arac.addWidget(self.cmb_db_limit)
        arac.addWidget(self.btn_db_satir_ekle)
        arac.addWidget(self.btn_db_satir_sil)
        veri_duzen.addLayout(arac)

        self.lbl_db_tablo_ozet = QLabel("")
        self.lbl_db_tablo_ozet.setObjectName("bilgiMetin")
        veri_duzen.addWidget(self.lbl_db_tablo_ozet)

        self.tbl_db_veri = QTableWidget(0, 0)
        self.tbl_db_veri.setAlternatingRowColors(True)
        self.tbl_db_veri.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_db_veri.verticalHeader().setVisible(False)
        self.tbl_db_veri.verticalHeader().setDefaultSectionSize(26)
        self.tbl_db_veri.itemChanged.connect(self._db_hucre_degisti)
        veri_duzen.addWidget(self.tbl_db_veri, 1)
        sag_splitter.addWidget(veri_kutu)

        sql_kutu = QGroupBox("SQL Konsolu (Tam Yetkili)")
        sql_duzen = QVBoxLayout(sql_kutu)

        sql_yardim = QHBoxLayout()
        self.cmb_db_sablon = QComboBox()
        self.cmb_db_sablon.addItem("Hızlı SQL Şablonu Seç...", "")
        self.cmb_db_sablon.addItem(
            "Tüm Tabloları Listele",
            "SELECT name, type FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;",
        )
        self.cmb_db_sablon.addItem(
            "Son 20 Rapor Dönemi",
            "SELECT id, donem, rapor_turu, kayit_sayisi, kaynak_dosya FROM rapor_donemleri ORDER BY donem DESC LIMIT 20;",
        )
        self.cmb_db_sablon.addItem(
            "En Çok Hata Veren 20 İş",
            "SELECT jcl_adi, SUM(hata_sayi) AS toplam_hata FROM hatali_isler GROUP BY jcl_adi ORDER BY toplam_hata DESC LIMIT 20;",
        )
        self.cmb_db_sablon.addItem(
            "En Uzun Süren 20 İş",
            "SELECT jcl_adi, SUM(sure_dakika) AS toplam_dk FROM uzun_isler GROUP BY jcl_adi ORDER BY toplam_dk DESC LIMIT 20;",
        )
        self.cmb_db_sablon.addItem(
            "Ekipler ve JCL Sayıları",
            "SELECT e.ad AS ekip, e.kategori, COUNT(j.id) AS jcl_sayisi FROM ekipler e LEFT JOIN jcl_envanter j ON j.ekip_id = e.id GROUP BY e.id ORDER BY jcl_sayisi DESC;",
        )
        self.cmb_db_sablon.addItem(
            "Son 30 İşlem Logu",
            "SELECT zaman, seviye, islem, kaynak, detay FROM islem_loglari ORDER BY id DESC LIMIT 30;",
        )
        self.cmb_db_sablon.currentIndexChanged.connect(self._db_sablon_uygula)

        btn_sema = QPushButton("Seçili Tablo Şeması")
        btn_sema.clicked.connect(self._db_sema_goster)

        self.lbl_db_sutunlar = QLabel("Sütunlar: -")
        self.lbl_db_sutunlar.setObjectName("bilgiMetin")
        self.lbl_db_sutunlar.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        sql_yardim.addWidget(self.cmb_db_sablon)
        sql_yardim.addWidget(btn_sema)
        sql_yardim.addWidget(self.lbl_db_sutunlar, 1)
        sql_duzen.addLayout(sql_yardim)

        self.txt_db_sql = QPlainTextEdit()
        self.txt_db_sql.setPlaceholderText(
            "Örnek: SELECT * FROM rapor_donemleri ORDER BY donem DESC LIMIT 20;"
        )
        self.txt_db_sql.setMinimumHeight(85)
        sql_duzen.addWidget(self.txt_db_sql)

        sql_alt = QHBoxLayout()
        self.lbl_db_sql_durum = QLabel("Hazır. Değişiklik yapan sorgular öncesinde otomatik yedek alınır.")
        self.lbl_db_sql_durum.setObjectName("bilgiMetin")
        btn_sql_calistir = QPushButton("SQL Çalıştır")
        btn_sql_calistir.setObjectName("birincilButon")
        btn_sql_calistir.clicked.connect(self._db_sql_calistir)
        sql_alt.addWidget(self.lbl_db_sql_durum, 1)
        sql_alt.addWidget(btn_sql_calistir)
        sql_duzen.addLayout(sql_alt)
        sag_splitter.addWidget(sql_kutu)
        sag_splitter.setSizes([420, 150])

        ana_splitter.addWidget(sag_splitter)
        ana_splitter.setSizes([240, 820])
        duzen.addWidget(ana_splitter, 1)
        return sayfa

    def _db_sayfasi_yenile(self) -> None:
        if not hasattr(self, "tbl_db_tablolar"):
            return
        bilgi = self.db.veritabani_bilgisi()
        self.lbl_db_bilgi.setText(
            f"Aktif Dosya: {bilgi['yol']}  •  "
            f"Boyut: {_boyut_metni(bilgi['boyut_bayt'])}  •  "
            f"SQLite: {bilgi['sqlite_version']}  •  "
            f"Şema: v{bilgi['user_version']}  •  "
            f"Mod: {bilgi['journal_mode'].upper()}"
        )

        onceki = self._db_aktif_tablo
        tablolar = bilgi["tablolar"]
        self.tbl_db_tablolar.blockSignals(True)
        self.tbl_db_tablolar.setRowCount(len(tablolar))
        secilecek_satir = 0
        for r, t in enumerate(tablolar):
            it_ad = QTableWidgetItem(t["ad"])
            it_sayi = QTableWidgetItem(str(t["satir_sayisi"]))
            it_sayi.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.tbl_db_tablolar.setItem(r, 0, it_ad)
            self.tbl_db_tablolar.setItem(r, 1, it_sayi)
            if t["ad"] == onceki:
                secilecek_satir = r
        self.tbl_db_tablolar.blockSignals(False)

        if tablolar:
            self.tbl_db_tablolar.selectRow(secilecek_satir)
            self._db_aktif_tablo = tablolar[secilecek_satir]["ad"]
            self._db_tablo_verisi_yukle()
        else:
            self._db_aktif_tablo = ""
            self.tbl_db_veri.setRowCount(0)
            self.tbl_db_veri.setColumnCount(0)

    def _db_tablo_secildi(self) -> None:
        satir = self.tbl_db_tablolar.currentRow()
        if satir < 0:
            return
        it = self.tbl_db_tablolar.item(satir, 0)
        if not it:
            return
        self._db_aktif_tablo = it.text()
        self._db_tablo_verisi_yukle()

    def _db_tablo_verisi_yukle(self) -> None:
        if not self._db_aktif_tablo or not hasattr(self, "tbl_db_veri"):
            return
        self._db_yukleniyor = True
        self._db_sql_modu = False
        self.tbl_db_veri.blockSignals(True)
        try:
            limit = int(self.cmb_db_limit.currentData() or 250)
            arama = self.txt_db_ara.text()
            veri = self.db.tablo_onizleme(self._db_aktif_tablo, limit=limit, arama=arama)
            sutunlar = veri["sutunlar"]
            satirlar = veri["satirlar"]
            self._db_aktif_sutunlar = list(sutunlar)

            self.tbl_db_veri.setColumnCount(len(sutunlar))
            self.tbl_db_veri.setHorizontalHeaderLabels(sutunlar)
            self.tbl_db_veri.setRowCount(len(satirlar))
            for r, s in enumerate(satirlar):
                rowid = int(s["_rowid_"])
                for c, col in enumerate(sutunlar):
                    deger = s.get(col)
                    it = QTableWidgetItem("" if deger is None else str(deger))
                    if c == 0:
                        it.setData(Qt.ItemDataRole.UserRole, rowid)
                    self.tbl_db_veri.setItem(r, c, it)
            self.tbl_db_veri.resizeColumnsToContents()
            self.lbl_db_tablo_ozet.setText(
                f"Tablo: {self._db_aktif_tablo}  •  "
                f"Gösterilen: {len(satirlar)} / {veri['toplam']} kayıt"
            )
            if hasattr(self, "lbl_db_sutunlar"):
                self.lbl_db_sutunlar.setText(f"Sütunlar: {', '.join(sutunlar)}")
            self.btn_db_satir_ekle.setEnabled(True)
            self.btn_db_satir_sil.setEnabled(True)
        except Exception as hata:
            self.lbl_db_tablo_ozet.setText(f"Hata: {hata}")
        finally:
            self.tbl_db_veri.blockSignals(False)
            self._db_yukleniyor = False

    def _db_hucre_degisti(self, item: QTableWidgetItem) -> None:
        if self._db_yukleniyor or self._db_sql_modu or not self._db_aktif_tablo:
            return
        satir = item.row()
        sutun_idx = item.column()
        ilk_hucre = self.tbl_db_veri.item(satir, 0)
        if not ilk_hucre:
            return
        rowid = ilk_hucre.data(Qt.ItemDataRole.UserRole)
        if rowid is None or sutun_idx >= len(self._db_aktif_sutunlar):
            return
        sutun_adi = self._db_aktif_sutunlar[sutun_idx]
        yeni_deger = item.text()
        try:
            self.db.tablo_hucre_guncelle(self._db_aktif_tablo, int(rowid), sutun_adi, yeni_deger)
            self.db.log_ekle(
                "DB hücre güncellendi",
                f"{self._db_aktif_tablo}[rowid={rowid}].{sutun_adi} = {yeni_deger}",
                seviye="UYARI",
            )
            self.lbl_db_sql_durum.setText(
                f"Güncellendi: {self._db_aktif_tablo}[rowid={rowid}].{sutun_adi}"
            )
        except Exception as hata:
            QMessageBox.critical(self, "Güncelleme Hatası", str(hata))
            self._db_tablo_verisi_yukle()

    def _db_satir_ekle(self) -> None:
        if not self._db_aktif_tablo or not self._db_aktif_sutunlar:
            return
        pencere = _SatirEklePenceresi(self, self._db_aktif_tablo, self._db_aktif_sutunlar)
        if pencere.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.db.otomatik_yedek_al("db_satir_ekle")
            yeni_rowid = self.db.tablo_satir_ekle(self._db_aktif_tablo, pencere.degerler())
            self.db.log_ekle(
                "DB satır eklendi",
                f"{self._db_aktif_tablo}[rowid={yeni_rowid}]",
                seviye="UYARI",
            )
            self._db_sayfasi_yenile()
            self.tum_verileri_yenile()
        except Exception as hata:
            QMessageBox.critical(self, "Satır Ekleme Hatası", str(hata))

    def _db_satir_sil(self) -> None:
        if self._db_sql_modu or not self._db_aktif_tablo:
            return
        satir = self.tbl_db_veri.currentRow()
        if satir < 0:
            QMessageBox.warning(self, "Uyarı", "Lütfen silmek istediğiniz satırı seçin.")
            return
        ilk_hucre = self.tbl_db_veri.item(satir, 0)
        rowid = ilk_hucre.data(Qt.ItemDataRole.UserRole) if ilk_hucre else None
        if rowid is None:
            return
        cevap = QMessageBox.question(
            self,
            "Satır Sil",
            f"{self._db_aktif_tablo} tablosundan rowid={rowid} kaydı silinecek.\n"
            "İşlem öncesi otomatik yedek alınacaktır. Devam edilsin mi?",
        )
        if cevap != QMessageBox.StandardButton.Yes:
            return
        try:
            self.db.otomatik_yedek_al("db_satir_sil")
            self.db.tablo_satir_sil(self._db_aktif_tablo, int(rowid))
            self.db.log_ekle(
                "DB satır silindi",
                f"{self._db_aktif_tablo}[rowid={rowid}]",
                seviye="UYARI",
            )
            self._db_sayfasi_yenile()
            self.tum_verileri_yenile()
        except Exception as hata:
            QMessageBox.critical(self, "Silme Hatası", str(hata))

    def _db_sablon_uygula(self, _index: int) -> None:
        sorgu = self.cmb_db_sablon.currentData()
        if sorgu:
            self.txt_db_sql.setPlainText(str(sorgu))

    def _db_sema_goster(self) -> None:
        if not self._db_aktif_tablo:
            QMessageBox.information(self, "Bilgi", "Lütfen önce soldan bir tablo seçin.")
            return
        self.txt_db_sql.setPlainText(f'PRAGMA table_info("{self._db_aktif_tablo}");')
        self._db_sql_calistir()

    def _db_sql_calistir(self) -> None:
        sorgu = self.txt_db_sql.toPlainText().strip()
        if not sorgu:
            QMessageBox.information(self, "Bilgi", "Lütfen bir SQL sorgusu yazın.")
            return
        ilk_kelime = sorgu.split(None, 1)[0].upper()
        okuma_mi = ilk_kelime in {"SELECT", "PRAGMA", "EXPLAIN", "WITH"}
        if not okuma_mi:
            cevap = QMessageBox.question(
                self,
                "SQL Değişiklik Onayı",
                "Bu sorgu veritabanında değişiklik yapabilir.\n"
                "Çalıştırmadan önce otomatik yedek alınacaktır. Onaylıyor musunuz?",
            )
            if cevap != QMessageBox.StandardButton.Yes:
                return
            try:
                self.db.otomatik_yedek_al("sql_komut")
            except Exception as hata:
                QMessageBox.warning(self, "Yedek Uyarısı", f"Otomatik yedek alınamadı:\n{hata}")

        try:
            sonuc = self.db.sql_calistir(sorgu)
            if sonuc["tip"] == "sorgu":
                self._db_sql_modu = True
                self.tbl_db_veri.blockSignals(True)
                sutunlar = sonuc["sutunlar"]
                satirlar = sonuc["satirlar"]
                self.tbl_db_veri.setColumnCount(len(sutunlar))
                self.tbl_db_veri.setHorizontalHeaderLabels(sutunlar)
                self.tbl_db_veri.setRowCount(len(satirlar))
                for r, s in enumerate(satirlar):
                    for c, val in enumerate(s):
                        self.tbl_db_veri.setItem(r, c, QTableWidgetItem("" if val is None else str(val)))
                self.tbl_db_veri.resizeColumnsToContents()
                self.tbl_db_veri.blockSignals(False)
                self.btn_db_satir_ekle.setEnabled(False)
                self.btn_db_satir_sil.setEnabled(False)
                self.lbl_db_tablo_ozet.setText(f"SQL Sonucu  •  {sonuc['etkilenen']} satır")
                self.lbl_db_sql_durum.setText(f"Sorgu tamamlandı: {sonuc['etkilenen']} satır döndü.")
            else:
                self.db.log_ekle("SQL komutu çalıştırıldı", sorgu[:500], seviye="UYARI")
                self.lbl_db_sql_durum.setText(
                    f"Komut tamamlandı: etkilenen satır = {sonuc['etkilenen']}"
                )
                self._db_sayfasi_yenile()
                self.tum_verileri_yenile()
        except Exception as hata:
            self.lbl_db_sql_durum.setText(f"SQL Hatası: {hata}")
            QMessageBox.critical(self, "SQL Hatası", str(hata))

    def _db_klasor_ac(self) -> None:
        klasor = Path(self.db.db_yolu).parent
        if not klasor.exists():
            QMessageBox.information(self, "Bilgi", "Veritabanı klasörü henüz oluşmadı.")
            return
        try:
            os.startfile(str(klasor))  # type: ignore[attr-defined]
        except Exception as hata:
            QMessageBox.warning(self, "Hata", f"Klasör açılamadı:\n{hata}")
