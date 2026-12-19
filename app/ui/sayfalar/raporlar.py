"""Raporlar ve Excel/PDF Trend Analizi sayfası."""

from __future__ import annotations

import base64
import fnmatch
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import (
    QBuffer,
    QIODevice,
    Qt,
)
from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.themes import koyu_tema_mi
from app.db import VARSAYILAN_KATEGORILER
from app.exporters import (
    donem_etiketi,
    hatali_rapor_excel_olustur,
    trend_rapor_excel_olustur,
    uzun_rapor_excel_olustur,
)
from app.perf import kullanici_bilgisi
from app.ui.bilesenler import (
    _tablo_doldur,
    _tablo_hazirla,
)
from app.ui.charts import GrafanaLinePanel


class RaporlarSayfasiMixin:
    """Raporlar ve Excel/PDF Trend Analizi sayfası."""

    def _raporlar_olustur(self) -> QWidget:
        sayfa = QWidget()
        duzen = QVBoxLayout(sayfa)
        duzen.setContentsMargins(24, 20, 24, 20)
        duzen.setSpacing(12)

        baslik = QLabel("Raporlar ve Excel Çıktı")
        baslik.setObjectName("sayfaBaslik")
        duzen.addWidget(baslik)

        self.rapor_sekmeler = QTabWidget()
        sekmeler = self.rapor_sekmeler
        sekme_rapor = QWidget()
        rapor_duzen = QVBoxLayout(sekme_rapor)
        rapor_duzen.setSpacing(12)

        filtre_kutu = QGroupBox("Rapor Seçimi ve Dışa Aktarma")
        filtre_dis = QVBoxLayout(filtre_kutu)
        filtre_dis.setSpacing(10)

        satir1 = QHBoxLayout()
        satir1.setSpacing(10)
        satir1.addWidget(QLabel("Rapor:"))
        self.cmb_rapor_secim = QComboBox()
        self.cmb_rapor_secim.setMinimumWidth(290)
        self.cmb_rapor_secim.addItem("Hatalı Çalışan İşler (PROD)", "HATALI_PROD")
        self.cmb_rapor_secim.addItem("Uzun Süren İşler (Mesai Saatleri)", "UZUN_GUNICI")
        self.cmb_rapor_secim.addItem("Uzun Süren İşler (Tüm Gün)", "UZUN_TUM_GUN")
        self.cmb_rapor_secim.currentIndexChanged.connect(self._rapor_donemlerini_yukle)
        satir1.addWidget(self.cmb_rapor_secim)

        satir1.addSpacing(12)
        satir1.addWidget(QLabel("Dönem:"))
        self.cmb_rapor_donem = QComboBox()
        self.cmb_rapor_donem.setMinimumWidth(210)
        self.cmb_rapor_donem.currentIndexChanged.connect(self._rapor_tablo_yenile)
        satir1.addWidget(self.cmb_rapor_donem)

        satir1.addSpacing(12)
        satir1.addWidget(QLabel("Kategori:"))
        self.cmb_rapor_kategori = QComboBox()
        self.cmb_rapor_kategori.setMinimumWidth(140)
        self.cmb_rapor_kategori.addItems(["Tümü", *VARSAYILAN_KATEGORILER, "Eşleşmemiş"])
        self.cmb_rapor_kategori.currentIndexChanged.connect(self._rapor_tablo_yenile)
        satir1.addWidget(self.cmb_rapor_kategori)

        satir1.addSpacing(12)
        satir1.addWidget(QLabel("Excel Maks. JCL:"))
        self.cmb_excel_limit = QComboBox()
        self.cmb_excel_limit.setMinimumWidth(95)
        self.cmb_excel_limit.addItem("Hepsi", None)
        self.cmb_excel_limit.addItem("50", 50)
        self.cmb_excel_limit.addItem("100", 100)
        self.cmb_excel_limit.addItem("200", 200)
        self.cmb_excel_limit.addItem("500", 500)
        # Kayıtlı Excel Maks. JCL limitini geri yükle
        kayitli_limit = self.db.ayar_getir("excel_maks_jcl", "")
        if kayitli_limit:
            for i in range(self.cmb_excel_limit.count()):
                if str(self.cmb_excel_limit.itemData(i) or "") == kayitli_limit:
                    self.cmb_excel_limit.setCurrentIndex(i)
                    break
        self.cmb_excel_limit.currentIndexChanged.connect(
            lambda: self.db.ayar_kaydet(
                "excel_maks_jcl",
                str(self.cmb_excel_limit.currentData() or ""),
            )
        )
        satir1.addWidget(self.cmb_excel_limit)
        satir1.addStretch()
        filtre_dis.addLayout(satir1)

        satir2 = QHBoxLayout()
        satir2.setSpacing(10)
        self.lbl_rapor_bilgi = QLabel("Görüntülemek için yüklü bir dönem seçin.")
        self.lbl_rapor_bilgi.setObjectName("bilgiMetin")
        satir2.addWidget(self.lbl_rapor_bilgi)
        satir2.addStretch()

        btn_hatali_excel = QPushButton("Hatalı İşler Excel Üret")
        btn_hatali_excel.setObjectName("birincilButon")
        btn_hatali_excel.clicked.connect(self._hatali_excel_uret)

        btn_uzun_excel = QPushButton("Uzun Süren İşler Excel Üret")
        btn_uzun_excel.setObjectName("birincilButon")
        btn_uzun_excel.clicked.connect(self._uzun_excel_uret)

        satir2.addWidget(btn_hatali_excel)
        satir2.addWidget(btn_uzun_excel)
        filtre_dis.addLayout(satir2)
        rapor_duzen.addWidget(filtre_kutu)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.tbl_rapor = _tablo_hazirla(["JCL Adı", "Değer 1", "Değer 2", "Değer 3", "Sorumlu Ekip"])
        self.tbl_rapor_ozet = _tablo_hazirla(["Ekip Adı", "JCL Adedi"])
        self.tbl_rapor_ozet.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tbl_rapor_ozet.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.tbl_rapor_ozet.setColumnWidth(1, 95)
        splitter.addWidget(self.tbl_rapor)
        splitter.addWidget(self.tbl_rapor_ozet)
        splitter.setSizes([780, 290])
        rapor_duzen.addWidget(splitter, 1)
        sekmeler.addTab(sekme_rapor, "Rapor Tablosu ve Excel")

        # Sekme 2: Çoklu JCL / Ekip Trend Analizi
        sekme_trend = QWidget()
        tr_duzen = QVBoxLayout(sekme_trend)
        tr_duzen.setSpacing(10)

        tr_ust = QHBoxLayout()
        tr_ust.addWidget(QLabel("Trend Aralığı:"))
        self.cmb_rapor_trend_aralik = QComboBox()
        self.cmb_rapor_trend_aralik.addItem("Tümü", None)
        self.cmb_rapor_trend_aralik.addItem("Son 3 Ay", 3)
        self.cmb_rapor_trend_aralik.addItem("Son 6 Ay", 6)
        self.cmb_rapor_trend_aralik.addItem("Son 9 Ay", 9)
        self.cmb_rapor_trend_aralik.addItem("Son 12 Ay (1 Yıl)", 12)
        self.cmb_rapor_trend_aralik.addItem("Son 24 Ay (2 Yıl)", 24)
        self.cmb_rapor_trend_aralik.currentIndexChanged.connect(self._rapor_trend_yenile)
        tr_ust.addWidget(self.cmb_rapor_trend_aralik)
        tr_ust.addSpacing(12)

        btn_tr_temizle = QPushButton("Seçimi Temizle")
        btn_tr_temizle.clicked.connect(self._rapor_trend_secim_temizle)
        btn_tr_guncelle = QPushButton("Trendi Güncelle")
        btn_tr_guncelle.setObjectName("birincilButon")
        btn_tr_guncelle.clicked.connect(self._rapor_trend_yenile)
        btn_tr_excel = QPushButton("Excel'e Aktar")
        btn_tr_excel.clicked.connect(self._rapor_trend_excel_aktar)
        btn_tr_pdf = QPushButton("PDF'e Aktar")
        btn_tr_pdf.clicked.connect(self._rapor_trend_pdf_aktar)
        tr_ust.addWidget(btn_tr_temizle)
        tr_ust.addWidget(btn_tr_guncelle)
        tr_ust.addWidget(btn_tr_excel)
        tr_ust.addWidget(btn_tr_pdf)
        tr_ust.addSpacing(12)
        self.lbl_rapor_trend_ozet = QLabel("Çoklu seçim için Ctrl / Shift kullanabilirsiniz.")
        self.lbl_rapor_trend_ozet.setObjectName("bilgiMetin")
        tr_ust.addWidget(self.lbl_rapor_trend_ozet, 1)
        tr_duzen.addLayout(tr_ust)

        secim_izgara = QGridLayout()
        secim_izgara.setSpacing(10)

        jcl_kutu = QGroupBox("JCL Seçimi (Çoklu)")
        jcl_kutu.setMaximumHeight(200)
        jd = QVBoxLayout(jcl_kutu)
        self.txt_tr_jcl_ara = QLineEdit()
        self.txt_tr_jcl_ara.setPlaceholderText("JCL ara (ör. ORNEK*, APPJOB1)...")
        self.txt_tr_jcl_ara.textChanged.connect(self._rapor_trend_listeleri_filtrele)
        jd.addWidget(self.txt_tr_jcl_ara)
        self.lst_tr_jcl = QListWidget()
        self.lst_tr_jcl.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.lst_tr_jcl.setMinimumHeight(110)
        self.lst_tr_jcl.setMaximumHeight(135)
        self.lst_tr_jcl.itemSelectionChanged.connect(self._rapor_trend_yenile)
        jd.addWidget(self.lst_tr_jcl)

        ekip_kutu = QGroupBox("Ekip Seçimi (Çoklu)")
        ekip_kutu.setMaximumHeight(200)
        ed = QVBoxLayout(ekip_kutu)
        self.txt_tr_ekip_ara = QLineEdit()
        self.txt_tr_ekip_ara.setPlaceholderText("Ekip ara (ör. YGDB*, AnaSistemler)...")
        self.txt_tr_ekip_ara.textChanged.connect(self._rapor_trend_listeleri_filtrele)
        ed.addWidget(self.txt_tr_ekip_ara)
        self.lst_tr_ekip = QListWidget()
        self.lst_tr_ekip.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.lst_tr_ekip.setMinimumHeight(110)
        self.lst_tr_ekip.setMaximumHeight(135)
        self.lst_tr_ekip.itemSelectionChanged.connect(self._rapor_trend_yenile)
        ed.addWidget(self.lst_tr_ekip)

        secim_izgara.addWidget(jcl_kutu, 0, 0)
        secim_izgara.addWidget(ekip_kutu, 0, 1)
        tr_duzen.addLayout(secim_izgara)

        tr_grafik_izgara = QGridLayout()
        tr_grafik_izgara.setSpacing(12)
        self.pnl_rapor_trend_hata = GrafanaLinePanel("Seçili JCL / Ekip Hata Trendi")
        self.pnl_rapor_trend_sure = GrafanaLinePanel("Seçili JCL / Ekip Çalışma Süresi Trendi")
        self.pnl_rapor_trend_hata.setMaximumHeight(265)
        self.pnl_rapor_trend_sure.setMaximumHeight(265)
        tr_grafik_izgara.addWidget(self.pnl_rapor_trend_hata, 0, 0)
        tr_grafik_izgara.addWidget(self.pnl_rapor_trend_sure, 0, 1)
        tr_duzen.addLayout(tr_grafik_izgara)

        self.tbl_rapor_trend = _tablo_hazirla(
            ["Dönem", "Hata Sayısı", "Çalışma Süresi (Saat)"]
        )
        self.tbl_rapor_trend.setMinimumHeight(160)
        tr_duzen.addWidget(self.tbl_rapor_trend, 1)
        sekmeler.addTab(sekme_trend, "JCL / Ekip Trend Analizi")

        duzen.addWidget(sekmeler, 1)
        self._tum_tr_jcller: list[str] = []
        self._tum_tr_ekipler: list[str] = []
        self._son_trend_satirlar: list[dict[str, Any]] = []
        self._son_trend_filtre_not = "Tüm JCL ve Ekipler"
        return sayfa

    def _rapor_trend_listeleri_yukle(self) -> None:
        if not hasattr(self, "lst_tr_jcl"):
            return
        self._tum_tr_jcller = self.db.tum_rapor_jclleri()
        self._tum_tr_ekipler = sorted({str(e["ad"]) for e in self._ekip_onbellek} | {"Eşleşmemiş"})
        self._rapor_trend_listeleri_filtrele()
        self._rapor_trend_yenile()

    def _rapor_trend_listeleri_filtrele(self) -> None:
        if not hasattr(self, "lst_tr_jcl"):
            return
        secili_jcl = {i.text() for i in self.lst_tr_jcl.selectedItems()}
        secili_ekip = {i.text() for i in self.lst_tr_ekip.selectedItems()}
        jcl_q = self.txt_tr_jcl_ara.text().strip().upper()
        ekip_q = self.txt_tr_ekip_ara.text().strip().lower()

        self.lst_tr_jcl.blockSignals(True)
        self.lst_tr_jcl.clear()
        for j in self._tum_tr_jcller:
            if not jcl_q or fnmatch.fnmatch(j, jcl_q) or jcl_q in j:
                self.lst_tr_jcl.addItem(j)
                if j in secili_jcl:
                    self.lst_tr_jcl.item(self.lst_tr_jcl.count() - 1).setSelected(True)
        self.lst_tr_jcl.blockSignals(False)

        self.lst_tr_ekip.blockSignals(True)
        self.lst_tr_ekip.clear()
        for e in self._tum_tr_ekipler:
            if not ekip_q or fnmatch.fnmatch(e.lower(), ekip_q) or ekip_q in e.lower():
                self.lst_tr_ekip.addItem(e)
                if e in secili_ekip:
                    self.lst_tr_ekip.item(self.lst_tr_ekip.count() - 1).setSelected(True)
        self.lst_tr_ekip.blockSignals(False)

    def _rapor_trend_secim_temizle(self) -> None:
        if not hasattr(self, "lst_tr_jcl"):
            return
        self.lst_tr_jcl.blockSignals(True)
        self.lst_tr_ekip.blockSignals(True)
        self.lst_tr_jcl.clearSelection()
        self.lst_tr_ekip.clearSelection()
        self.txt_tr_jcl_ara.clear()
        self.txt_tr_ekip_ara.clear()
        self.cmb_rapor_trend_aralik.blockSignals(True)
        self.cmb_rapor_trend_aralik.setCurrentIndex(0)  # Tümü
        self.cmb_rapor_trend_aralik.blockSignals(False)
        self.lst_tr_jcl.blockSignals(False)
        self.lst_tr_ekip.blockSignals(False)
        self._rapor_trend_yenile()

    def _rapor_trend_yenile(self) -> None:
        if not hasattr(self, "pnl_rapor_trend_hata"):
            return
        koyu = koyu_tema_mi(self._tema)
        secili_jcl = [i.text() for i in self.lst_tr_jcl.selectedItems()]
        secili_ekip = [i.text() for i in self.lst_tr_ekip.selectedItems()]
        son_ay = self.cmb_rapor_trend_aralik.currentData()

        t = self.db.secili_trend_verileri(
            jcl_listesi=secili_jcl or None,
            ekip_listesi=secili_ekip or None,
            son_ay=son_ay,
        )
        h_seri = [(donem_etiketi(r["donem"]), float(r["deger"])) for r in t["hatali_trend"]]
        u_seri = [(donem_etiketi(r["donem"]), float(r["deger"])) for r in t["uzun_trend"]]
        h_ort = round(sum(x[1] for x in h_seri) / len(h_seri), 1) if h_seri else 0.0
        u_ort = round(sum(x[1] for x in u_seri) / len(u_seri), 1) if u_seri else 0.0

        filtre_parcalari: list[str] = []
        if secili_jcl:
            if len(secili_jcl) <= 3:
                filtre_parcalari.append(f"JCL: {', '.join(secili_jcl)}")
            else:
                filtre_parcalari.append(f"{len(secili_jcl)} JCL ({', '.join(secili_jcl[:2])}…)")
        if secili_ekip:
            if len(secili_ekip) <= 2:
                filtre_parcalari.append(f"Ekip: {', '.join(secili_ekip)}")
            else:
                filtre_parcalari.append(f"{len(secili_ekip)} Ekip ({', '.join(secili_ekip[:2])}…)")
        filtre_not = " | ".join(filtre_parcalari) if filtre_parcalari else "Tüm JCL ve Ekipler"
        self._son_trend_filtre_not = filtre_not

        # Aylık birleşik tablo satırları
        h_map = {str(r["donem"]): int(r["deger"]) for r in t["hatali_trend"]}
        u_map = {str(r["donem"]): float(r["deger"]) for r in t["uzun_trend"]}
        tum_donemler = sorted(set(h_map.keys()) | set(u_map.keys()))
        self._son_trend_satirlar = [
            {
                "donem": dm,
                "donem_etiket": donem_etiketi(dm),
                "hata_sayisi": h_map.get(dm, 0),
                "sure_saat": u_map.get(dm, 0.0),
            }
            for dm in tum_donemler
        ]
        if hasattr(self, "tbl_rapor_trend"):
            _tablo_doldur(
                self.tbl_rapor_trend,
                [
                    [
                        (r["donem_etiket"], r["donem"]),
                        r["hata_sayisi"],
                        r["sure_saat"],
                    ]
                    for r in self._son_trend_satirlar
                ],
            )
            self.tbl_rapor_trend.sortItems(0, Qt.SortOrder.DescendingOrder)

        toplam_hata = sum(x[1] for x in h_seri)
        toplam_sure = round(sum(x[1] for x in u_seri), 1)
        self.lbl_rapor_trend_ozet.setText(
            f"{filtre_not} • {len(h_seri)} dönem • Toplam: {int(toplam_hata)} hata / {toplam_sure} saat"
        )
        self.pnl_rapor_trend_hata.veri_ayarla(
            h_seri,
            f"{filtre_not} • Aylık ort. {h_ort} hata",
            birim="hata",
            renk="#F97316",
            koyu_tema=koyu,
        )
        self.pnl_rapor_trend_sure.veri_ayarla(
            u_seri,
            f"{filtre_not} • Aylık ort. {u_ort} saat",
            birim="saat",
            renk="#06B6D4",
            koyu_tema=koyu,
        )

    def _rapor_trend_excel_aktar(self) -> None:
        if not self._son_trend_satirlar:
            QMessageBox.warning(self, "Uyarı", "Dışa aktarılacak trend verisi bulunamadı.")
            return
        zaman = datetime.now().strftime("%Y-%m-%d_%H-%M")
        varsayilan = Path.cwd() / "cikti_raporlar" / f"JCL_Ekip_Trend_{zaman}.xlsx"
        dosya, _ = QFileDialog.getSaveFileName(
            self,
            "Trend Analizini Excel Olarak Kaydet",
            str(varsayilan),
            "Excel Dosyası (*.xlsx)",
        )
        if not dosya:
            return
        filtre_not = self._son_trend_filtre_not
        trend_satirlar = list(self._son_trend_satirlar)

        def _tamam(_) -> None:
            self.db.log_ekle(
                "Trend Excel çıktısı üretildi",
                f"{filtre_not} -> {dosya}",
                kaynak=Path(dosya).name,
            )
            QMessageBox.information(self, "Kaydedildi", f"Trend Excel raporu kaydedildi:\n{dosya}")

        self._arka_planda_calistir(
            "Trend Excel raporu oluşturuluyor...",
            lambda: trend_rapor_excel_olustur(dosya, filtre_not, trend_satirlar),
            _tamam,
            lambda m: QMessageBox.critical(self, "Excel Üretim Hatası", m),
        )

    def _rapor_trend_pdf_aktar(self) -> None:
        if not self._son_trend_satirlar:
            QMessageBox.warning(self, "Uyarı", "Dışa aktarılacak trend verisi bulunamadı.")
            return
        zaman = datetime.now().strftime("%Y-%m-%d_%H-%M")
        varsayilan = Path.cwd() / "cikti_raporlar" / f"JCL_Ekip_Trend_{zaman}.pdf"
        dosya, _ = QFileDialog.getSaveFileName(
            self,
            "Trend Analizini PDF Olarak Kaydet",
            str(varsayilan),
            "PDF Dosyası (*.pdf)",
        )
        if not dosya:
            return
        def _widget_base64_png(widget: QWidget) -> str:
            pix = widget.grab()
            buf = QBuffer()
            buf.open(QIODevice.OpenModeFlag.WriteOnly)
            pix.save(buf, "PNG")
            return base64.b64encode(bytes(buf.data())).decode("ascii")

        # Qt widget grab() yalnızca ana thread'de güvenlidir
        img_hata = _widget_base64_png(self.pnl_rapor_trend_hata)
        img_sure = _widget_base64_png(self.pnl_rapor_trend_sure)
        trend_satirlar = list(self._son_trend_satirlar)
        filtre_not = self._son_trend_filtre_not
        tarih_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        kullanici = kullanici_bilgisi()

        def _pdf_yaz() -> None:
            Path(dosya).parent.mkdir(parents=True, exist_ok=True)
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            printer.setOutputFileName(dosya)

            satirlar_html = "".join(
                f"<tr><td>{r['donem_etiket']}</td>"
                f"<td align='right'>{r['hata_sayisi']}</td>"
                f"<td align='right'>{r['sure_saat']}</td></tr>"
                for r in trend_satirlar
            )
            toplam_h = sum(r["hata_sayisi"] for r in trend_satirlar)
            toplam_s = round(sum(r["sure_saat"] for r in trend_satirlar), 1)
            html = (
                f"<h2>SAO JCL / Ekip Trend Analizi</h2>"
                f"<p><b>Filtre:</b> {filtre_not}<br>"
                f"<b>Tarih:</b> {tarih_str}<br>"
                f"<b>Kullanıcı:</b> {kullanici}</p>"
                f"<table width='100%' cellspacing='6'><tr>"
                f"<td width='50%'><img src='data:image/png;base64,{img_hata}' width='340'/></td>"
                f"<td width='50%'><img src='data:image/png;base64,{img_sure}' width='340'/></td>"
                f"</tr></table><br>"
                f"<table border='1' cellspacing='0' cellpadding='6' width='100%'>"
                f"<tr bgcolor='#1F2937' style='color:#ffffff;'>"
                f"<th>Dönem</th><th>Hata Sayısı</th><th>Çalışma Süresi (Saat)</th></tr>"
                f"{satirlar_html}"
                f"<tr bgcolor='#E5E7EB'><td><b>Toplam</b></td>"
                f"<td align='right'><b>{toplam_h}</b></td>"
                f"<td align='right'><b>{toplam_s}</b></td></tr>"
                f"</table>"
            )
            doc = QTextDocument()
            doc.setHtml(html)
            doc.print_(printer)

        def _tamam(_sonuc) -> None:
            self.db.log_ekle(
                "Trend PDF çıktısı üretildi",
                f"{filtre_not} -> {dosya}",
                kaynak=Path(dosya).name,
            )
            QMessageBox.information(self, "Kaydedildi", f"Trend PDF raporu kaydedildi:\n{dosya}")

        self._arka_planda_calistir(
            "Trend PDF raporu oluşturuluyor...",
            _pdf_yaz,
            _tamam,
            lambda m: QMessageBox.critical(self, "PDF Üretim Hatası", m),
        )

    def _rapor_donemlerini_yukle(self) -> None:
        tur = self.cmb_rapor_secim.currentData()
        donemler = self.db.donem_listele(tur)
        self.cmb_rapor_donem.blockSignals(True)
        self.cmb_rapor_donem.clear()
        for d in donemler:
            self.cmb_rapor_donem.addItem(f"{donem_etiketi(d['donem'])} ({d['kayit_sayisi']} kayıt)", d)
        self.cmb_rapor_donem.blockSignals(False)
        self._rapor_tablo_yenile()

    def _rapor_tablo_yenile(self) -> None:
        donem_bilgi = self.cmb_rapor_donem.currentData()
        if not donem_bilgi:
            self.tbl_rapor.setRowCount(0)
            self.tbl_rapor_ozet.setRowCount(0)
            self.lbl_rapor_bilgi.setText("Bu rapor türü için henüz yüklü dönem yok.")
            return

        tur = donem_bilgi["rapor_turu"]
        secili_kat = self.cmb_rapor_kategori.currentText()
        kategoriler = None if secili_kat == "Tümü" else [secili_kat]

        if tur == "HATALI_PROD":
            satirlar = self.db.hatali_rapor_getir(donem_bilgi["id"], kategoriler)
            self.tbl_rapor.setColumnCount(5)
            self.tbl_rapor.setHorizontalHeaderLabels(
                ["JCL Adı", "Hata Sayısı", "Son Hata Tarihi", "Yıllık Hata", "Sorumlu Ekip"]
            )
            _tablo_doldur(
                self.tbl_rapor,
                [
                    [s["jcl_adi"], s["hata_sayi"], s["son_hata_trh"], s["hata_sayi_yillik"], s["ekip_adi"]]
                    for s in satirlar
                ],
            )
        else:
            satirlar = self.db.uzun_rapor_getir(donem_bilgi["id"], kategoriler)
            self.tbl_rapor.setColumnCount(4)
            self.tbl_rapor.setHorizontalHeaderLabels(
                ["JCL Adı", "Çalışma Sayısı", "Süre (Dakika)", "Sorumlu Ekip"]
            )
            _tablo_doldur(
                self.tbl_rapor,
                [
                    [s["jcl_adi"], s["calisma_sayisi"], s["sure_dakika"], s["ekip_adi"]]
                    for s in satirlar
                ],
            )

        sayim = Counter(s["ekip_adi"] for s in satirlar)
        ozet_satirlar = [[ekip, adet] for ekip, adet in sorted(sayim.items(), key=lambda x: (-x[1], x[0]))]
        if ozet_satirlar:
            ozet_satirlar.append(["TOPLAM", len(satirlar)])
        _tablo_doldur(self.tbl_rapor_ozet, ozet_satirlar)
        if ozet_satirlar:
            son_r = len(ozet_satirlar) - 1
            for c in (0, 1):
                it = self.tbl_rapor_ozet.item(son_r, c)
                if it:
                    f = it.font()
                    f.setBold(True)
                    it.setFont(f)
        self.lbl_rapor_bilgi.setText(
            f"{donem_etiketi(donem_bilgi['donem'])}  •  {len(satirlar)} JCL listeleniyor  •  {len(sayim)} ekip"
        )

    def _hatali_excel_uret(self) -> None:
        donemler = self.db.donem_listele("HATALI_PROD")
        if not donemler:
            QMessageBox.warning(self, "Uyarı", "Önce Hatalı Çalışan İşler verisi yükleyin.")
            return
        secili_bilgi = self.cmb_rapor_donem.currentData()
        hedef_donem = (
            secili_bilgi
            if secili_bilgi and secili_bilgi["rapor_turu"] == "HATALI_PROD"
            else donemler[0]
        )

        etiket = donem_etiketi(hedef_donem["donem"]).replace(" ", "_")
        varsayilan_ad = f"SAO_Ana_Sistemler_Hatali_Biten_Isler_Raporu_({etiket}).xlsx"
        dosya, _ = QFileDialog.getSaveFileName(
            self,
            "Hatalı İşler Excel Kaydet",
            str(Path.cwd() / "cikti_raporlar" / varsayilan_ad),
            "Excel Dosyası (*.xlsx)",
        )
        if not dosya:
            return
        satirlar = self.db.hatali_rapor_getir(hedef_donem["id"])
        limit = self.cmb_excel_limit.currentData() if hasattr(self, "cmb_excel_limit") else None
        if limit:
            satirlar = satirlar[: int(limit)]
        donem_kodu = hedef_donem["donem"]

        def _tamam(_) -> None:
            self.db.log_ekle(
                "Hatalı İşler Excel üretildi",
                f"{donem_etiketi(donem_kodu)} | {len(satirlar)} satır"
                + (f" (maks. {limit})" if limit else ""),
                kaynak=Path(dosya).name,
            )
            QMessageBox.information(self, "Rapor Oluşturuldu", f"Excel raporu kaydedildi:\n{dosya}")

        def _hata(mesaj: str) -> None:
            self.db.log_ekle("Excel üretim hatası", mesaj, seviye="HATA")
            QMessageBox.critical(self, "Excel Üretim Hatası", mesaj)

        self._arka_planda_calistir(
            "Hatalı İşler Excel raporu oluşturuluyor...",
            lambda: hatali_rapor_excel_olustur(dosya, donem_kodu, satirlar),
            _tamam,
            _hata,
        )

    def _uzun_excel_uret(self) -> None:
        gunici_donemler = self.db.donem_listele("UZUN_GUNICI")
        tum_gun_donemler = self.db.donem_listele("UZUN_TUM_GUN")
        if not gunici_donemler and not tum_gun_donemler:
            QMessageBox.warning(self, "Uyarı", "Önce Uzun Süren İşler verisi yükleyin.")
            return

        secili_bilgi = self.cmb_rapor_donem.currentData()
        if secili_bilgi and secili_bilgi["rapor_turu"] in ("UZUN_GUNICI", "UZUN_TUM_GUN"):
            hedef_ay = secili_bilgi["donem"]
        else:
            hedef_ay = (gunici_donemler or tum_gun_donemler)[0]["donem"]

        gunici_es = next((d for d in gunici_donemler if d["donem"] == hedef_ay), None)
        tum_gun_es = next((d for d in tum_gun_donemler if d["donem"] == hedef_ay), None)

        gunici_satir = self.db.uzun_rapor_getir(gunici_es["id"]) if gunici_es else []
        tum_gun_satir = self.db.uzun_rapor_getir(tum_gun_es["id"]) if tum_gun_es else []

        etiket = donem_etiketi(hedef_ay).replace(" ", "_")
        varsayilan_ad = f"SAO_Sistem_Operasyon_Uzun_Suren_Isler_({etiket}).xlsx"
        dosya, _ = QFileDialog.getSaveFileName(
            self,
            "Uzun Süren İşler Excel Kaydet",
            str(Path.cwd() / "cikti_raporlar" / varsayilan_ad),
            "Excel Dosyası (*.xlsx)",
        )
        if not dosya:
            return
        limit = self.cmb_excel_limit.currentData() if hasattr(self, "cmb_excel_limit") else None
        if limit:
            gunici_satir = gunici_satir[: int(limit)]
            tum_gun_satir = tum_gun_satir[: int(limit)]

        def _tamam(_) -> None:
            self.db.log_ekle(
                "Uzun Süren İşler Excel üretildi",
                f"{donem_etiketi(hedef_ay)} | Gün İçi: {len(gunici_satir)}, Tüm Gün: {len(tum_gun_satir)}"
                + (f" (maks. {limit})" if limit else ""),
                kaynak=Path(dosya).name,
            )
            QMessageBox.information(self, "Rapor Oluşturuldu", f"Excel raporu kaydedildi:\n{dosya}")

        def _hata(mesaj: str) -> None:
            self.db.log_ekle("Excel üretim hatası", mesaj, seviye="HATA")
            QMessageBox.critical(self, "Excel Üretim Hatası", mesaj)

        self._arka_planda_calistir(
            "Uzun Süren İşler Excel raporu oluşturuluyor...",
            lambda: uzun_rapor_excel_olustur(dosya, gunici_satir, tum_gun_satir),
            _tamam,
            _hata,
        )

    # ------------------------------------------------------------------
    # Sayfa 5: İşlem Logları
    # ------------------------------------------------------------------
