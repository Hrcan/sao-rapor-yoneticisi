"""SAO Rapor ve Envanter Yöneticisi ana pencere arayüzü (PySide6)."""

from __future__ import annotations

import base64
import fnmatch
import os
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import QBuffer, QIODevice, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QCloseEvent, QColor, QDragEnterEvent, QDropEvent, QTextDocument
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QCompleter,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app import __version__
from app.db import RAPOR_TURLERI, VARSAYILAN_KATEGORILER, Veritabani
from app.exporters import (
    donem_etiketi,
    envanter_excel_olustur,
    hatali_rapor_excel_olustur,
    trend_rapor_excel_olustur,
    uzun_rapor_excel_olustur,
)
from app.parsers import envanter_dosyasi_ayristir, rapor_dosyasi_analiz_et, rapor_dosyasi_ayristir
from app.perf import kaynak_ozet_metni, kullanici_bilgisi
from app.themes import TEMALAR, tema_qss_getir
from app.ui.sidebar import ModernSidebar
from app.ui.bilesenler import (
    DosyaSurukleAlani,
    EkipDuzenleDialog,
    JclAtamaDialog,
    KaydirilabilirMesajPenceresi,
    _tablo_doldur,
    _tablo_hazirla,
)
from app.ui.charts import GrafanaBarPanel, GrafanaLinePanel
from app.ui.worker import IsParcacigi
from app.ui.sayfalar.ana_sayfa import AnaSayfaMixin
from app.ui.sayfalar.analiz import AnalizSayfasiMixin
from app.ui.sayfalar.ca7 import CA7SayfasiMixin
from app.ui.sayfalar.envanter import EnvanterSayfasiMixin
from app.ui.sayfalar.genel_bakis import GenelBakisSayfasiMixin
from app.ui.sayfalar.kilavuz import KilavuzSayfasiMixin
from app.ui.sayfalar.loglar import LoglarSayfasiMixin
from app.ui.sayfalar.raporlar import RaporlarSayfasiMixin
from app.ui.sayfalar.veri_yukleme import VeriYuklemeSayfasiMixin
from app.ui.sayfalar.veritabani import VeritabaniSayfasiMixin


class AnaPencere(
    AnaSayfaMixin,
    GenelBakisSayfasiMixin,
    VeriYuklemeSayfasiMixin,
    EnvanterSayfasiMixin,
    RaporlarSayfasiMixin,
    LoglarSayfasiMixin,
    AnalizSayfasiMixin,
    VeritabaniSayfasiMixin,
    CA7SayfasiMixin,
    KilavuzSayfasiMixin,
    QMainWindow,
):
    """SAO Rapor ve Envanter Yöneticisi ana penceresi."""

    def __init__(self, db: Veritabani) -> None:
        super().__init__()
        self.db = db
        self._yukleme_kuyrugu: list[dict[str, Any]] = []
        self._envanter_onbellek: list[dict[str, Any]] = []
        self._ekip_onbellek: list[dict[str, Any]] = []
        self._donem_onbellek: list[dict[str, Any]] = []
        self._eslesmemis_onbellek: list[dict[str, Any]] = []
        self._tema = self.db.ayar_getir("tema", "acik")

        self.setWindowTitle(f"SAO Rapor ve Envanter Yöneticisi  v{__version__}")
        # Kayıtlı pencere boyutunu ve ekran durumunu geri yükle
        genislik = int(self.db.ayar_getir("pencere_genislik", "1280") or 1280)
        yukseklik = int(self.db.ayar_getir("pencere_yukseklik", "780") or 780)
        self.resize(max(1040, genislik), max(660, yukseklik))
        self.setMinimumSize(1040, 660)
        if self.db.ayar_getir("pencere_tam_ekran", "0") == "1":
            self.showMaximized()

        self._aktif_isler: list[IsParcacigi] = []
        self._kirli_sayfalar: set[int] = set()
        self._arayuz_kur()
        self._sag_tik_menulerini_bagla()
        self._tema_uygula(self._tema, logla=False)
        self.db.log_ekle(
            "Uygulama başlatıldı",
            f"Sürüm v{__version__} | Tema: {self._tema} | {kaynak_ozet_metni()}",
            kaynak=kullanici_bilgisi(),
        )
        # Uygulama açık olduğu sürece 15 dakikada bir kendi CPU/RAM/I/O bilgisini logla
        self._kaynak_timer = QTimer(self)
        self._kaynak_timer.setInterval(15 * 60 * 1000)
        self._kaynak_timer.timeout.connect(self._periyodik_kaynak_logla)
        self._kaynak_timer.start()
        QTimer.singleShot(0, self.tum_verileri_yenile)

    def _periyodik_kaynak_logla(self) -> None:
        self.db.log_ekle(
            "Uygulama kaynak durumu (15 dk)",
            kaynak_ozet_metni(),
            kaynak=kullanici_bilgisi(),
        )

    def _arka_planda_calistir(
        self,
        baslik: str,
        fn,
        basarili_cb,
        hata_cb=None,
    ) -> IsParcacigi:
        """Uzun süren işi QThread üzerinde çalıştırarak arayüz donmasını önler."""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        if self.statusBar():
            self.statusBar().showMessage(baslik)
        isci = IsParcacigi(fn, parent=self)
        self._aktif_isler.append(isci)

        def _temizle() -> None:
            QApplication.restoreOverrideCursor()
            if self.statusBar():
                self.statusBar().clearMessage()
            if isci in self._aktif_isler:
                self._aktif_isler.remove(isci)
            isci.deleteLater()

        def _tamam(sonuc) -> None:
            _temizle()
            basarili_cb(sonuc)

        def _hata(mesaj: str) -> None:
            _temizle()
            if hata_cb:
                hata_cb(mesaj)
            else:
                QMessageBox.critical(self, "İşlem Hatası", mesaj)

        isci.tamamlandi.connect(_tamam)
        isci.hata_olustu.connect(_hata)
        isci.start()
        return isci

    def closeEvent(self, event: QCloseEvent) -> None:
        """Pencere kapanırken kullanıcı tercihlerini veritabanına kaydeder."""
        try:
            self.db.ayar_kaydet("pencere_tam_ekran", "1" if self.isMaximized() else "0")
            if not self.isMaximized():
                self.db.ayar_kaydet("pencere_genislik", str(self.width()))
                self.db.ayar_kaydet("pencere_yukseklik", str(self.height()))
        except Exception as hata:
            self.db.log_ekle(
                "Pencere tercihi kaydedilemedi",
                str(hata),
                seviye="UYARI",
            )
        super().closeEvent(event)

    def _sag_tik_menulerini_bagla(self) -> None:
        """JCL içeren tüm tablolara ortak sağ tık aksiyon menüsü bağlar."""
        hedefler = (
            getattr(self, "tbl_envanter", None),
            getattr(self, "tbl_eslesmemis", None),
            getattr(self, "tbl_cakismalar", None),
            getattr(self, "tbl_rapor", None),
            getattr(self, "tbl_kronik", None),
            getattr(self, "tbl_darbogaz", None),
            getattr(self, "tbl_delta", None),
        )
        for tablo in hedefler:
            if tablo is None:
                continue
            tablo.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            tablo.customContextMenuRequested.connect(
                lambda pos, t=tablo: self._jcl_sag_tik_goster(t, pos)
            )

    def _jcl_sag_tik_goster(self, tablo: QTableWidget, pos) -> None:
        satir = tablo.rowAt(pos.y())
        if satir < 0:
            return
        jcl_hucre = tablo.item(satir, 0)
        jcl_adi = jcl_hucre.text().strip() if jcl_hucre else ""
        if not jcl_adi:
            return

        menu = QMenu(tablo)
        aks_jcl_kopyala = QAction(f"JCL Adını Kopyala ({jcl_adi})", menu)
        aks_jcl_kopyala.triggered.connect(
            lambda: QApplication.clipboard().setText(jcl_adi)
        )
        menu.addAction(aks_jcl_kopyala)

        aks_satir_kopyala = QAction("Seçili Satırı Kopyala", menu)

        def _satir_kopyala() -> None:
            parcalar = [
                (tablo.item(satir, s).text() if tablo.item(satir, s) else "")
                for s in range(tablo.columnCount())
            ]
            QApplication.clipboard().setText("\t".join(parcalar))

        aks_satir_kopyala.triggered.connect(_satir_kopyala)
        menu.addAction(aks_satir_kopyala)

        menu.addSeparator()
        aks_trend = QAction("Trend Analizinde Aç", menu)
        aks_trend.triggered.connect(lambda: self._jcl_trendde_ac(jcl_adi))
        menu.addAction(aks_trend)

        menu.exec(tablo.viewport().mapToGlobal(pos))

    def _jcl_trendde_ac(self, jcl_adi: str) -> None:
        """Seçili JCL'i Raporlar → JCL / Ekip Trend Analizi sekmesinde açar."""
        self.menu.setCurrentRow(4)
        if hasattr(self, "rapor_sekmeler"):
            self.rapor_sekmeler.setCurrentIndex(1)
        if hasattr(self, "edt_tr_jcl_ara"):
            self.edt_tr_jcl_ara.clear()
        if hasattr(self, "lst_tr_ekip"):
            self.lst_tr_ekip.clearSelection()
        if hasattr(self, "lst_tr_jcl"):
            self.lst_tr_jcl.clearSelection()
            for i in range(self.lst_tr_jcl.count()):
                oge = self.lst_tr_jcl.item(i)
                if oge and oge.text().strip().upper() == jcl_adi.upper():
                    oge.setSelected(True)
                    self.lst_tr_jcl.scrollToItem(oge)
                    break
        self._rapor_trend_yenile()

    def _arayuz_kur(self) -> None:
        merkez = QWidget()
        self.setCentralWidget(merkez)
        ana_duzen = QHBoxLayout(merkez)
        ana_duzen.setContentsMargins(0, 0, 0, 0)
        ana_duzen.setSpacing(0)

        # Sol navigasyon paneli (Seçenek 1: Daraltılabilir ikon rayı + gruplu menü)
        self.menu = ModernSidebar("SAO Rapor\nYöneticisi", f"Faz 2  •  v{__version__}")

        self.cmb_tema = QComboBox()
        self.cmb_tema.setToolTip("Uygulama temasını seçin")
        for kod, etiket in TEMALAR:
            self.cmb_tema.addItem(f"Tema: {etiket}", kod)
        idx_t = self.cmb_tema.findData(self._tema)
        self.cmb_tema.setCurrentIndex(idx_t if idx_t >= 0 else 0)
        self.cmb_tema.currentIndexChanged.connect(self._tema_secildi)
        self.menu.alt_widget_ekle(self.cmb_tema)

        btn_yedek = QPushButton("Veritabanı Yedekle")
        btn_yedek.setObjectName("yanButon")
        btn_yedek.clicked.connect(self._yedek_al)
        self.menu.alt_widget_ekle(btn_yedek)

        # Sağ sayfa alanı
        self.sayfalar = QStackedWidget()
        self.sayfalar.addWidget(self._ana_sayfa_olustur())
        self.sayfalar.addWidget(self._genel_bakis_olustur())
        self.sayfalar.addWidget(self._veri_yukleme_olustur())
        self.sayfalar.addWidget(self._envanter_olustur())
        self.sayfalar.addWidget(self._raporlar_olustur())
        self.sayfalar.addWidget(self._loglar_olustur())
        self.sayfalar.addWidget(self._analiz_olustur())
        self.sayfalar.addWidget(self._veritabani_olustur())
        self.sayfalar.addWidget(self._ca7_olustur())
        self.sayfalar.addWidget(self._kilavuz_olustur())

        self.menu.currentRowChanged.connect(self._sayfa_degisti)

        ana_duzen.addWidget(self.menu)
        ana_duzen.addWidget(self.sayfalar, 1)

    def _tema_uygula(self, tema: str, logla: bool = True) -> None:
        gecerli = {kod for kod, _ in TEMALAR}
        self._tema = tema if tema in gecerli else "acik"
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(tema_qss_getir(self._tema))
        if hasattr(self, "cmb_tema"):
            self.cmb_tema.blockSignals(True)
            idx_t = self.cmb_tema.findData(self._tema)
            self.cmb_tema.setCurrentIndex(idx_t if idx_t >= 0 else 0)
            self.cmb_tema.blockSignals(False)
        self.db.ayar_kaydet("tema", self._tema)
        if logla:
            self.db.log_ekle("Tema değiştirildi", f"Yeni tema: {self._tema}")
            self._kirli_sayfalar.update({0, 1, 4, 5, 6})
            if hasattr(self, "_kilavuz_tema_yenile"):
                self._kilavuz_tema_yenile(self._tema)
            if hasattr(self, "w_ca7_sema"):
                self.w_ca7_sema.tema_ayarla(self._tema)
            self._sayfa_kirli_ise_yenile(self.sayfalar.currentIndex())
        else:
            if hasattr(self, "_kilavuz_tema_yenile"):
                self._kilavuz_tema_yenile(self._tema)
            if hasattr(self, "w_ca7_sema"):
                self.w_ca7_sema.tema_ayarla(self._tema)

    def _tema_secildi(self) -> None:
        secilen = self.cmb_tema.currentData()
        if secilen:
            self._tema_uygula(str(secilen))

    def _sayfa_degisti(self, indeks: int) -> None:
        self.sayfalar.setCurrentIndex(indeks)
        if indeks in (0, 7, 8):
            self._kirli_sayfalar.add(indeks)
        self._sayfa_kirli_ise_yenile(indeks)

    def _sayfa_kirli_ise_yenile(self, indeks: int) -> None:
        """Yalnızca kullanıcı o sayfayı açtığında ilgili sayfanın verilerini yükler."""
        if indeks not in self._kirli_sayfalar:
            return
        self._kirli_sayfalar.discard(indeks)
        basla = time.perf_counter()
        if indeks == 0:
            self._ana_sayfa_yenile()
        elif indeks == 1:
            self._genel_bakis_donemleri_doldur()
            self._dashboard_yenile()
        elif indeks == 2:
            self._donem_tablo_doldur(self.tbl_donemler)
        elif indeks == 3:
            self._ekip_ve_envanter_yenile()
        elif indeks == 4:
            self._rapor_donemlerini_yukle()
            self._rapor_trend_listeleri_yukle()
        elif indeks == 5:
            self._log_tablo_yenile()
        elif indeks == 6:
            self._analiz_donemlerini_yukle()
        elif indeks == 7:
            self._db_sayfasi_yenile()
        elif indeks == 8:
            self._ca7_sayfasi_yenile()
        sure_ms = (time.perf_counter() - basla) * 1000.0
        if sure_ms >= 500.0:
            self.db.log_ekle(
                "Performans ölçümü",
                f"Sayfa #{indeks} yenileme: {sure_ms:.0f} ms",
                seviye="BILGI",
                kaynak="perf",
            )

    def _donem_tablo_doldur(self, tablo: QTableWidget) -> None:
        donem_satirlar = [
            [
                (donem_etiketi(d["donem"]), d["donem"]),
                RAPOR_TURLERI.get(d["rapor_turu"], d["rapor_turu"]),
                d["kaynak_dosya"],
                d["kayit_sayisi"],
                d["yuklenme_tarihi"],
            ]
            for d in self._donem_onbellek
        ]
        _tablo_doldur(tablo, donem_satirlar)
        tablo.sortItems(0, Qt.SortOrder.DescendingOrder)

    def _genel_bakis_donemleri_doldur(self) -> None:
        self._donem_tablo_doldur(self.tbl_ozet_donemler)
        if hasattr(self, "cmb_dash_donem"):
            onceki = self.cmb_dash_donem.currentData()
            tekil_donemler = sorted({str(d["donem"]) for d in self._donem_onbellek}, reverse=True)
            self.cmb_dash_donem.blockSignals(True)
            self.cmb_dash_donem.clear()
            self.cmb_dash_donem.addItem("En Güncel Dönem", None)
            self.cmb_dash_donem.addItem("Son 3 Ay", "SON_3")
            self.cmb_dash_donem.addItem("Son 6 Ay", "SON_6")
            self.cmb_dash_donem.addItem("Son 9 Ay", "SON_9")
            self.cmb_dash_donem.addItem("Son 12 Ay (1 Yıl)", "SON_12")
            self.cmb_dash_donem.addItem("Son 24 Ay (2 Yıl)", "SON_24")
            for dm in tekil_donemler:
                self.cmb_dash_donem.addItem(donem_etiketi(dm), dm)
            secim_idx = self.cmb_dash_donem.findData(onceki) if onceki else 0
            self.cmb_dash_donem.setCurrentIndex(secim_idx if secim_idx >= 0 else 0)
            self.cmb_dash_donem.blockSignals(False)

        if hasattr(self, "cmb_trend_bas") and hasattr(self, "cmb_trend_bit"):
            artan_donemler = sorted({str(d["donem"]) for d in self._donem_onbellek})
            onceki_bas = self.cmb_trend_bas.currentData()
            onceki_bit = self.cmb_trend_bit.currentData()
            self.cmb_trend_bas.blockSignals(True)
            self.cmb_trend_bit.blockSignals(True)
            self.cmb_trend_bas.clear()
            self.cmb_trend_bit.clear()
            for dm in artan_donemler:
                etiket = donem_etiketi(dm)
                self.cmb_trend_bas.addItem(etiket, dm)
                self.cmb_trend_bit.addItem(etiket, dm)
            if artan_donemler:
                ib = self.cmb_trend_bas.findData(onceki_bas) if onceki_bas else 0
                ie = (
                    self.cmb_trend_bit.findData(onceki_bit)
                    if onceki_bit
                    else len(artan_donemler) - 1
                )
                self.cmb_trend_bas.setCurrentIndex(ib if ib >= 0 else 0)
                self.cmb_trend_bit.setCurrentIndex(
                    ie if ie >= 0 else len(artan_donemler) - 1
                )
            self.cmb_trend_bas.blockSignals(False)
            self.cmb_trend_bit.blockSignals(False)

    def _ekip_ve_envanter_yenile(self) -> None:
        self._ekip_onbellek = self.db.ekip_listele()
        _tablo_doldur(
            self.tbl_ekipler,
            [[e["ad"], e["kategori"], e["olusturma_tarihi"]] for e in self._ekip_onbellek],
        )
        if hasattr(self, "cmb_env_ekip"):
            onceki_ekip = self.cmb_env_ekip.currentText()
            self.cmb_env_ekip.blockSignals(True)
            self.cmb_env_ekip.clear()
            self.cmb_env_ekip.addItem("Tümü")
            for ad in sorted({str(e["ad"]) for e in self._ekip_onbellek}):
                self.cmb_env_ekip.addItem(ad)
            self.cmb_env_ekip.addItem("Atanmamış")
            idx_e = self.cmb_env_ekip.findText(onceki_ekip) if onceki_ekip else 0
            self.cmb_env_ekip.setCurrentIndex(idx_e if idx_e >= 0 else 0)
            self.cmb_env_ekip.blockSignals(False)

        self._envanter_tablo_yenile()
        self._eslesmemis_tablo_yenile()
        self._cakisma_tablo_yenile()

    # ------------------------------------------------------------------
    # Sayfa 1: Genel Bakış (Grafana Tarzı Dashboard)
    # ------------------------------------------------------------------

    def tum_verileri_yenile(self) -> None:
        basla = time.perf_counter()
        ozet = self.db.ozet_istatistikler()
        self.lbl_kart_donem.setText(str(ozet["donem_sayisi"]))
        self.lbl_kart_ekip.setText(str(ozet["ekip_sayisi"]))
        self.lbl_kart_envanter.setText(str(ozet["envanter_sayisi"]))
        self.lbl_kart_eslesmemis.setText(str(ozet["eslesmemis_sayisi"]))
        if hasattr(self.menu, "rozet_guncelle"):
            anomali_toplam = self.db.anomali_ozeti(esik_yuzde=50.0)["toplam"]
            self.menu.rozet_guncelle(ozet["eslesmemis_sayisi"], anomali_toplam)
        if hasattr(self.menu, "durum_guncelle"):
            try:
                ana_mb = self.db.db_yolu.stat().st_size / (1024 * 1024) if self.db.db_yolu.exists() else 0.0
                ana_ozet = f"Ana DB: {ana_mb:.2f} MB (WAL)"
            except OSError:
                ana_ozet = "Ana DB: -"
            try:
                ca7_kb = self.ca7_db.db_yolu.stat().st_size / 1024 if hasattr(self, "ca7_db") and self.ca7_db.db_yolu.exists() else 0.0
                ca7_ozet = f"CA-7 DB: {ca7_kb:.0f} KB"
            except OSError:
                ca7_ozet = "CA-7 DB: -"
            self.menu.durum_guncelle(ana_ozet, ca7_ozet, f"Kullanıcı: {kullanici_bilgisi()}")

        self._donem_onbellek = self.db.donem_listele()
        if hasattr(self, "donem_kutu"):
            self.donem_kutu.setTitle(f"Yüklü Dönemler ({len(self._donem_onbellek)})")

        # Tüm sayfaları kirli işaretle, ancak yalnızca o an görünen sayfayı hemen yenile
        self._kirli_sayfalar.update({0, 1, 2, 3, 4, 5, 6, 7})
        aktif = self.sayfalar.currentIndex() if hasattr(self, "sayfalar") else 0
        self._sayfa_kirli_ise_yenile(aktif)

        sure_ms = (time.perf_counter() - basla) * 1000.0
        if sure_ms >= 500.0:
            self.db.log_ekle(
                "Performans ölçümü",
                f"Genel yenileme (aktif sayfa #{aktif}): {sure_ms:.0f} ms",
                seviye="BILGI",
                kaynak="perf",
            )


    def _yedek_al(self) -> None:
        zaman = datetime.now().strftime("%Y-%m-%d_%H-%M")
        varsayilan = Path.cwd() / "yedekler" / f"sao_rapor_{zaman}.db"
        dosya, _ = QFileDialog.getSaveFileName(
            self,
            "Veritabanı Yedeği Kaydet",
            str(varsayilan),
            "SQLite Veritabanı (*.db)",
        )
        if not dosya:
            return
        try:
            self.db.yedek_al(dosya)
            self.db.log_ekle("Veritabanı yedeklendi", dosya, kaynak=Path(dosya).name)
        except Exception as hata:
            self.db.log_ekle("Yedekleme hatası", str(hata), seviye="HATA")
            QMessageBox.critical(self, "Yedekleme Hatası", str(hata))
            return
        QMessageBox.information(self, "Yedek Alındı", f"Veritabanı yedeği kaydedildi:\n{dosya}")
