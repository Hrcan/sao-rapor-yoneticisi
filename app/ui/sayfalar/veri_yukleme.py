"""Veri Yükleme sayfası bileşenleri ve toplu aktarım metotları."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.db import RAPOR_TURLERI
from app.exporters import donem_etiketi
from app.parsers import (
    rapor_dosyasi_analiz_et,
    rapor_dosyasi_ayristir,
)
from app.ui.bilesenler import (
    DosyaSurukleAlani,
    KaydirilabilirMesajPenceresi,
    _tablo_hazirla,
)


class VeriYuklemeSayfasiMixin:
    """Veri Yükleme sayfası bileşenleri ve toplu aktarım metotları."""

    def _veri_yukleme_olustur(self) -> QWidget:
        sayfa = QWidget()
        duzen = QVBoxLayout(sayfa)
        duzen.setContentsMargins(24, 20, 24, 20)
        duzen.setSpacing(12)

        baslik = QLabel("Veri Yükleme (.TXT / .xlsx)")
        baslik.setObjectName("sayfaBaslik")
        duzen.addWidget(baslik)

        # Üst varsayılan dönem ayarları
        ayar_kutu = QGroupBox("Varsayılan Dönem ve Yükleme Ayarları")
        ayar_duzen = QHBoxLayout(ayar_kutu)
        simdi = datetime.now()
        self.spn_yil = QSpinBox()
        self.spn_yil.setRange(2020, 2099)
        self.spn_yil.setValue(simdi.year)
        self.spn_ay = QSpinBox()
        self.spn_ay.setRange(1, 12)
        self.spn_ay.setValue(simdi.month - 1 if simdi.month > 1 else 12)
        self.chk_uzerine_yaz = QCheckBox("Aynı dönem zaten yüklüyse otomatik üzerine yaz")
        self.chk_uzerine_yaz.setChecked(True)

        ayar_duzen.addWidget(QLabel("Varsayılan Yıl:"))
        ayar_duzen.addWidget(self.spn_yil)
        ayar_duzen.addWidget(QLabel("Ay:"))
        ayar_duzen.addWidget(self.spn_ay)
        ayar_duzen.addSpacing(16)
        ayar_duzen.addWidget(self.chk_uzerine_yaz)
        ayar_duzen.addStretch()
        duzen.addWidget(ayar_kutu)

        # Sürükle-bırak alanı
        self.surukle_alan = DosyaSurukleAlani()
        self.surukle_alan.btn_sec.clicked.connect(self._coklu_dosya_sec)
        self.surukle_alan.dosyalar_birakildi.connect(self._dosyalari_kuyruga_ekle)
        duzen.addWidget(self.surukle_alan)

        # Kuyruk kontrolleri
        kuyruk_ust = QHBoxLayout()
        self.lbl_kuyruk_bilgi = QLabel("Kuyruk boş — bir veya daha fazla dosya ekleyin.")
        self.lbl_kuyruk_bilgi.setObjectName("bilgiMetin")
        kuyruk_ust.addWidget(self.lbl_kuyruk_bilgi)
        kuyruk_ust.addStretch()

        self.btn_kuyruk_temizle = QPushButton("Listeyi Temizle")
        self.btn_kuyruk_temizle.clicked.connect(self._kuyruk_temizle)
        self.btn_kuyruk_temizle.setEnabled(False)

        self.btn_tumunu_yukle = QPushButton("Tümünü Veritabanına Yükle")
        self.btn_tumunu_yukle.setObjectName("birincilButon")
        self.btn_tumunu_yukle.setEnabled(False)
        self.btn_tumunu_yukle.clicked.connect(self._kuyrugu_kaydet)

        kuyruk_ust.addWidget(self.btn_kuyruk_temizle)
        kuyruk_ust.addWidget(self.btn_tumunu_yukle)
        duzen.addLayout(kuyruk_ust)

        splitter = QSplitter(Qt.Orientation.Vertical)
        self.tbl_kuyruk = QTableWidget(0, 6)
        self.tbl_kuyruk.setHorizontalHeaderLabels(
            ["Dosya Adı", "Algılanan Rapor Türü", "Algılama", "Dönem (YYYY-MM)", "Kayıt", "Durum"]
        )
        self.tbl_kuyruk.verticalHeader().setVisible(False)
        self.tbl_kuyruk.setAlternatingRowColors(True)
        self.tbl_kuyruk.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tbl_kuyruk.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        splitter.addWidget(self.tbl_kuyruk)

        self.donem_kutu = QGroupBox("Yüklü Dönemler")
        donem_duzen = QVBoxLayout(self.donem_kutu)
        donem_ust = QHBoxLayout()
        donem_ust.addStretch()
        btn_donem_sil = QPushButton("Seçili Dönemi Sil")
        btn_donem_sil.setObjectName("tehlikeButon")
        btn_donem_sil.clicked.connect(self._secili_donemi_sil)
        donem_ust.addWidget(btn_donem_sil)
        donem_duzen.addLayout(donem_ust)

        self.tbl_donemler = _tablo_hazirla(
            ["Dönem", "Rapor Türü", "Kaynak Dosya", "Kayıt Sayısı", "Yüklenme Tarihi"]
        )
        d_hdr = self.tbl_donemler.horizontalHeader()
        d_hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        d_hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        d_hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        d_hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        d_hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Interactive)
        self.tbl_donemler.setColumnWidth(0, 120)
        self.tbl_donemler.setColumnWidth(1, 245)
        self.tbl_donemler.setColumnWidth(3, 100)
        self.tbl_donemler.setColumnWidth(4, 155)
        donem_duzen.addWidget(self.tbl_donemler)
        splitter.addWidget(self.donem_kutu)
        splitter.setSizes([200, 340])
        duzen.addWidget(splitter, 1)
        return sayfa

    def _varsayilan_donem(self) -> str:
        return f"{self.spn_yil.value():04d}-{self.spn_ay.value():02d}"

    def _coklu_dosya_sec(self) -> None:
        dosyalar, _ = QFileDialog.getOpenFileNames(
            self,
            "Rapor Veri Dosyalarını Seç (Çoklu Seçim)",
            str(Path.cwd()),
            "Desteklenen Dosyalar (*.txt *.TXT *.xlsx *.xlsm);;Tüm Dosyalar (*.*)",
        )
        if dosyalar:
            self._dosyalari_kuyruga_ekle(dosyalar)

    def _dosyalari_kuyruga_ekle(self, yollar: list[str]) -> None:
        varsayilan = self._varsayilan_donem()
        mevcut_yollar = {str(item["yol"]) for item in self._yukleme_kuyrugu}
        yeni_yollar: list[Path] = []

        for yol_str in yollar:
            yol = Path(yol_str)
            if str(yol) not in mevcut_yollar:
                yeni_yollar.append(yol)
                mevcut_yollar.add(str(yol))

        if not yeni_yollar:
            return

        def _analiz_et() -> list[dict[str, Any]]:
            return [rapor_dosyasi_analiz_et(y, varsayilan) for y in yeni_yollar]

        def _tamam(sonuclar: list[dict[str, Any]]) -> None:
            self._yukleme_kuyrugu.extend(sonuclar)
            self._kuyruk_tablo_yenile()

        self._arka_planda_calistir(
            f"{len(yeni_yollar)} dosya analiz ediliyor...",
            _analiz_et,
            _tamam,
            lambda m: QMessageBox.critical(self, "Dosya Analiz Hatası", m),
        )

    def _kuyruk_tablo_yenile(self) -> None:
        self.tbl_kuyruk.setRowCount(len(self._yukleme_kuyrugu))
        hazir_sayisi = 0

        for row_idx, item in enumerate(self._yukleme_kuyrugu):
            # 0: Dosya adı
            it_ad = QTableWidgetItem(item["dosya_adi"])
            it_ad.setFlags(it_ad.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tbl_kuyruk.setItem(row_idx, 0, it_ad)

            # 1: Algılanan tür (ComboBox ile düzeltilebilir)
            cmb = QComboBox()
            cmb.addItem("— Seçiniz —", None)
            secili_idx = 0
            for idx, (kod, ad) in enumerate(RAPOR_TURLERI.items(), start=1):
                cmb.addItem(ad, kod)
                if item["rapor_turu"] == kod:
                    secili_idx = idx
            cmb.setCurrentIndex(secili_idx)
            cmb.currentIndexChanged.connect(
                lambda _i, r=row_idx, c=cmb: self._kuyruk_tur_degisti(r, c.currentData())
            )
            self.tbl_kuyruk.setCellWidget(row_idx, 1, cmb)

            # 2: Algılama kaynağı
            it_kaynak = QTableWidgetItem(item["algilama_kaynagi"] or "-")
            it_kaynak.setFlags(it_kaynak.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tbl_kuyruk.setItem(row_idx, 2, it_kaynak)

            # 3: Dönem (düzenlenebilir)
            txt_donem = QLineEdit(item["donem"])
            txt_donem.setAlignment(Qt.AlignmentFlag.AlignCenter)
            txt_donem.textChanged.connect(
                lambda metin, r=row_idx: self._kuyruk_donem_degisti(r, metin)
            )
            self.tbl_kuyruk.setCellWidget(row_idx, 3, txt_donem)

            # 4: Kayıt sayısı
            it_sayi = QTableWidgetItem(str(len(item["kayitlar"])))
            it_sayi.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            it_sayi.setFlags(it_sayi.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tbl_kuyruk.setItem(row_idx, 4, it_sayi)

            # 5: Durum
            if item["hata"]:
                durum = f"Hata: {item['hata']}"
            elif not item["rapor_turu"]:
                durum = "Tür seçin"
            elif self.db.birebir_ayni_var_mi(item["donem"], item["rapor_turu"], item["kayitlar"]):
                durum = "⚠ 1e1 Aynı Veri (Zaten Yüklü)"
                hazir_sayisi += 1
            elif self.db.donem_var_mi(item["donem"], item["rapor_turu"]):
                durum = "Mevcut (Farklı Veri)" if self.chk_uzerine_yaz.isChecked() else "Mevcut (Atlanır)"
                hazir_sayisi += 1
            else:
                durum = "Yüklemeye Hazır"
                hazir_sayisi += 1
            it_durum = QTableWidgetItem(durum)
            it_durum.setFlags(it_durum.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tbl_kuyruk.setItem(row_idx, 5, it_durum)

        self.btn_kuyruk_temizle.setEnabled(bool(self._yukleme_kuyrugu))
        self.btn_tumunu_yukle.setEnabled(hazir_sayisi > 0)
        self.lbl_kuyruk_bilgi.setText(
            f"{len(self._yukleme_kuyrugu)} dosya kuyrukta • {hazir_sayisi} dosya yüklemeye hazır."
            if self._yukleme_kuyrugu
            else "Kuyruk boş — bir veya daha fazla dosya ekleyin."
        )

    def _kuyruk_tur_degisti(self, satir: int, yeni_tur: str | None) -> None:
        if satir < 0 or satir >= len(self._yukleme_kuyrugu):
            return
        item = self._yukleme_kuyrugu[satir]
        item["rapor_turu"] = yeni_tur
        item["algilama_kaynagi"] = "Manuel"
        item["hata"] = ""
        item["kayitlar"] = []
        if yeni_tur:
            try:
                item["kayitlar"] = rapor_dosyasi_ayristir(item["yol"], yeni_tur)
            except Exception as hata:
                item["hata"] = str(hata)
        self._kuyruk_tablo_yenile()

    def _kuyruk_donem_degisti(self, satir: int, metin: str) -> None:
        if 0 <= satir < len(self._yukleme_kuyrugu):
            self._yukleme_kuyrugu[satir]["donem"] = metin.strip()

    def _kuyruk_temizle(self) -> None:
        self._yukleme_kuyrugu.clear()
        self._kuyruk_tablo_yenile()

    def _kuyrugu_kaydet(self) -> None:
        if not self._yukleme_kuyrugu:
            return
        uzerine_yaz = self.chk_uzerine_yaz.isChecked()

        # 1e1 aynı veri kontrolü (yalnızca birebir eşit olanlarda uyar)
        ayni_dosyalar: list[str] = []
        for item in self._yukleme_kuyrugu:
            if not item["hata"] and item["rapor_turu"] and item["kayitlar"]:
                if self.db.birebir_ayni_var_mi(
                    item["donem"].strip(), item["rapor_turu"], item["kayitlar"]
                ):
                    ayni_dosyalar.append(item["dosya_adi"])

        aynilari_yukle = True
        if ayni_dosyalar:
            liste_yazi = "\n".join(f"• {ad}" for ad in ayni_dosyalar)
            uyari_penceresi = KaydirilabilirMesajPenceresi(
                self,
                "1e1 Aynı Veri Uyarısı",
                f"Aşağıdaki {len(ayni_dosyalar)} dosya daha önce veritabanına yüklenen veriyle "
                "birebir (1e1) aynı. Yine de tekrar yüklemek istiyor musunuz?\n"
                "('Hayır, Atla' seçerseniz bu dosyalar atlanır, diğerleri yüklenir.)",
                liste_yazi,
                onay_modu=True,
            )
            aynilari_yukle = uyari_penceresi.exec() == QDialog.DialogCode.Accepted

        kuyruk_kopya = list(self._yukleme_kuyrugu)
        ayni_kume = set(ayni_dosyalar)
        if hasattr(self, "btn_kuyruk_kaydet"):
            self.btn_kuyruk_kaydet.setEnabled(False)

        def _toplu_kaydet() -> dict[str, object]:
            yedek_bilgi = ""
            try:
                yedek_yol = self.db.otomatik_yedek_al("toplu_yukleme")
                yedek_bilgi = f"Otomatik yedek: {yedek_yol.name}"
                self.db.log_ekle("Otomatik DB yedeği alındı", str(yedek_yol), kaynak=yedek_yol.name)
            except Exception as hata:
                self.db.log_ekle("Otomatik yedek hatası", str(hata), seviye="UYARI")

            basarili = 0
            atlanan = 0
            hatali = 0
            toplam_cakisma = 0
            ozet_satirlar: list[str] = []

            for item in kuyruk_kopya:
                dosya_adi = item["dosya_adi"]
                tur = item["rapor_turu"]
                donem = item["donem"].strip()
                kayitlar = item["kayitlar"]

                if item["hata"] or not tur or not kayitlar:
                    hatali += 1
                    neden = item["hata"] or "Geçerli tür veya kayıt yok"
                    ozet_satirlar.append(f"• {dosya_adi}: HATA ({neden})")
                    self.db.log_ekle("Dosya yükleme hatası", neden, seviye="HATA", kaynak=dosya_adi)
                    continue

                if dosya_adi in ayni_kume and not aynilari_yukle:
                    atlanan += 1
                    ozet_satirlar.append(f"• {dosya_adi}: ATLANDI (1e1 aynı veri)")
                    self.db.log_ekle(
                        "1e1 aynı veri atlandı",
                        f"{donem} - {RAPOR_TURLERI[tur]} içeriği birebir aynı olduğu için atlandı",
                        seviye="UYARI",
                        kaynak=dosya_adi,
                    )
                    continue

                if self.db.donem_var_mi(donem, tur) and not uzerine_yaz and dosya_adi not in ayni_kume:
                    atlanan += 1
                    ozet_satirlar.append(f"• {dosya_adi}: ATLANDI ({donem} zaten yüklü)")
                    self.db.log_ekle(
                        "Dosya atlandı",
                        f"{donem} - {RAPOR_TURLERI[tur]} zaten yüklü",
                        seviye="UYARI",
                        kaynak=dosya_adi,
                    )
                    continue

                try:
                    if tur == "HATALI_PROD":
                        self.db.hatali_veri_yukle(donem, dosya_adi, kayitlar, uzerine_yaz=True)
                    else:
                        self.db.uzun_veri_yukle(donem, tur, dosya_adi, kayitlar, uzerine_yaz=True)

                    ekip_kayitlari = [
                        {
                            "jcl_adi": k["jcl_adi"],
                            "ekip_adi": k.get("ekip_adi", ""),
                            "kategori": k.get("kategori", "") or "Yazılım",
                            "aciklama": "",
                        }
                        for k in kayitlar
                        if str(k.get("ekip_adi", "")).strip()
                    ]
                    ekip_notu = ""
                    if ekip_kayitlari:
                        cakismalar = self.db.ekip_cakismasi_tespit_et(ekip_kayitlari, dosya_adi)
                        cakisan_jcller = {c["jcl_adi"] for c in cakismalar}
                        temiz_kayitlar = [
                            k for k in ekip_kayitlari if str(k["jcl_adi"]).upper() not in cakisan_jcller
                        ]
                        es_sonuc = self.db.envanter_toplu_aktar(temiz_kayitlar) if temiz_kayitlar else {"yeni_ekip": 0}
                        ekip_notu = (
                            f" | Ekip eşleşen: {len(temiz_kayitlar)} (yeni ekip: {es_sonuc['yeni_ekip']})"
                        )
                        if cakismalar:
                            toplam_cakisma += len(cakismalar)
                            ekip_notu += f" | ⚠ Çakışma: {len(cakismalar)} JCL"
                            self.db.log_ekle(
                                "Ekip çakışması tespit edildi",
                                f"{len(cakismalar)} JCL için farklı ekip adı geldi (JCL ve Ekipler → Birden Fazla Ekip sekmesinden inceleyin)",
                                seviye="UYARI",
                                kaynak=dosya_adi,
                            )

                    basarili += 1
                    ozet_satirlar.append(
                        f"• {dosya_adi}: {donem_etiketi(donem)} - {RAPOR_TURLERI[tur]} "
                        f"({len(kayitlar)} kayıt{ekip_notu})"
                    )
                    self.db.log_ekle(
                        "Veri yüklendi",
                        f"{donem_etiketi(donem)} | {RAPOR_TURLERI[tur]} | {len(kayitlar)} kayıt | "
                        f"{item['algilama_kaynagi']}{ekip_notu}",
                        seviye="BILGI",
                        kaynak=dosya_adi,
                    )
                except Exception as hata:
                    hatali += 1
                    ozet_satirlar.append(f"• {dosya_adi}: HATA ({hata})")
                    self.db.log_ekle("Dosya yükleme hatası", str(hata), seviye="HATA", kaynak=dosya_adi)

            return {
                "basarili": basarili,
                "atlanan": atlanan,
                "hatali": hatali,
                "toplam_cakisma": toplam_cakisma,
                "ozet_satirlar": ozet_satirlar,
                "yedek_bilgi": yedek_bilgi,
            }

        def _tamam(sonuc: dict[str, object]) -> None:
            if hasattr(self, "btn_kuyruk_kaydet"):
                self.btn_kuyruk_kaydet.setEnabled(True)
            self._yukleme_kuyrugu.clear()
            self._kuyruk_tablo_yenile()
            self.tum_verileri_yenile()

            yedek_bilgi_s = str(sonuc["yedek_bilgi"])
            toplam_cakisma_s = int(sonuc["toplam_cakisma"])
            ek_not = f"\n{yedek_bilgi_s}" if yedek_bilgi_s else ""
            if toplam_cakisma_s > 0:
                ek_not += (
                    f"\n⚠ {toplam_cakisma_s} JCL için birden fazla farklı ekip adı tespit edildi! "
                    "('JCL ve Ekipler → Birden Fazla Ekip' sekmesinden kontrol edip düzeltebilirsiniz.)"
                )
            ozet_penceresi = KaydirilabilirMesajPenceresi(
                self,
                "Toplu Yükleme Tamamlandı",
                f"Başarılı: {sonuc['basarili']}   •   Atlanan: {sonuc['atlanan']}   •   Hatalı: {sonuc['hatali']}{ek_not}",
                "\n".join(sonuc["ozet_satirlar"]),  # type: ignore[arg-type]
            )
            ozet_penceresi.exec()

        def _hata(mesaj: str) -> None:
            if hasattr(self, "btn_kuyruk_kaydet"):
                self.btn_kuyruk_kaydet.setEnabled(True)
            QMessageBox.critical(self, "Toplu Yükleme Hatası", mesaj)

        self._arka_planda_calistir(
            f"{len(kuyruk_kopya)} dosya veritabanına kaydediliyor...",
            _toplu_kaydet,
            _tamam,
            _hata,
        )

    def _secili_donemi_sil(self) -> None:
        satir = self.tbl_donemler.currentRow()
        if satir < 0:
            QMessageBox.warning(self, "Uyarı", "Lütfen silmek istediğiniz dönemi seçin.")
            return
        hucre_donem = self.tbl_donemler.item(satir, 0)
        hucre_tur = self.tbl_donemler.item(satir, 1)
        secili_donem = hucre_donem.data(Qt.ItemDataRole.UserRole) if hucre_donem else None
        secili_tur_etiket = hucre_tur.text() if hucre_tur else ""
        kayit = next(
            (
                d
                for d in self._donem_onbellek
                if str(d["donem"]) == str(secili_donem)
                and RAPOR_TURLERI.get(d["rapor_turu"], d["rapor_turu"]) == secili_tur_etiket
            ),
            None,
        )
        if kayit is None:
            QMessageBox.warning(self, "Uyarı", "Seçili dönem kaydı bulunamadı.")
            return
        etiket = f"{donem_etiketi(kayit['donem'])} - {RAPOR_TURLERI.get(kayit['rapor_turu'], kayit['rapor_turu'])}"
        cevap = QMessageBox.question(
            self,
            "Dönem Sil",
            f"{etiket}\nbu dönem ve içindeki tüm satırlar silinecek. Onaylıyor musunuz?",
        )
        if cevap == QMessageBox.StandardButton.Yes:
            self.db.donem_sil(kayit["id"])
            self.db.log_ekle("Dönem silindi", etiket, seviye="UYARI", kaynak=kayit["kaynak_dosya"])
            self.tum_verileri_yenile()

    # ------------------------------------------------------------------
    # Sayfa 3: Envanter ve Ekipler
    # ------------------------------------------------------------------
