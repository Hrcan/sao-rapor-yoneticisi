"""JCL ve Ekipler sayfası, desen atama ve çakışma yönetimi."""

from __future__ import annotations

import fnmatch
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QCompleter,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.db import VARSAYILAN_KATEGORILER
from app.exporters import envanter_excel_olustur
from app.parsers import envanter_dosyasi_ayristir
from app.ui.bilesenler import (
    EkipDuzenleDialog,
    JclAtamaDialog,
    _tablo_doldur,
    _tablo_hazirla,
)


class EnvanterSayfasiMixin:
    """JCL ve Ekipler sayfası, desen atama ve çakışma yönetimi."""

    def _envanter_olustur(self) -> QWidget:
        sayfa = QWidget()
        duzen = QVBoxLayout(sayfa)
        duzen.setContentsMargins(24, 20, 24, 20)
        duzen.setSpacing(12)

        baslik = QLabel("JCL ve Ekipler")
        baslik.setObjectName("sayfaBaslik")
        duzen.addWidget(baslik)

        sekmeler = QTabWidget()

        # Sekme 1: JCL -> Ekip Eşleştirme
        sek_jcl = QWidget()
        j_duzen = QVBoxLayout(sek_jcl)
        ust = QHBoxLayout()
        self.txt_env_ara = QLineEdit()
        self.txt_env_ara.setPlaceholderText("JCL adı veya ekip ara...")
        self.txt_env_ara.textChanged.connect(self._envanter_tablo_yenile)

        ust.addWidget(self.txt_env_ara, 1)
        ust.addWidget(QLabel("Ekip:"))
        self.cmb_env_ekip = QComboBox()
        self.cmb_env_ekip.setMinimumWidth(145)
        self.cmb_env_ekip.currentIndexChanged.connect(self._envanter_tablo_yenile)
        ust.addWidget(self.cmb_env_ekip)

        ust.addWidget(QLabel("Kategori:"))
        self.cmb_env_kat = QComboBox()
        self.cmb_env_kat.setMinimumWidth(130)
        self.cmb_env_kat.addItems(["Tümü", *VARSAYILAN_KATEGORILER, "Atanmamış"])
        self.cmb_env_kat.currentIndexChanged.connect(self._envanter_tablo_yenile)
        ust.addWidget(self.cmb_env_kat)

        btn_jcl_ekle = QPushButton("JCL Ekle")
        btn_jcl_ekle.setObjectName("birincilButon")
        btn_jcl_ekle.clicked.connect(self._jcl_ekle)
        btn_jcl_duzenle = QPushButton("Düzenle")
        btn_jcl_duzenle.clicked.connect(self._jcl_duzenle)
        btn_jcl_sil = QPushButton("Sil")
        btn_jcl_sil.setObjectName("tehlikeButon")
        btn_jcl_sil.clicked.connect(self._jcl_sil)
        btn_ice = QPushButton("İçe Aktar (.xlsx/.txt)")
        btn_ice.clicked.connect(self._envanter_ice_aktar)
        btn_disa = QPushButton("Dışa Aktar / Şablon")
        btn_disa.clicked.connect(self._envanter_disa_aktar)

        ust.addWidget(btn_jcl_ekle)
        ust.addWidget(btn_jcl_duzenle)
        ust.addWidget(btn_jcl_sil)
        ust.addWidget(btn_ice)
        ust.addWidget(btn_disa)
        j_duzen.addLayout(ust)

        self.tbl_envanter = _tablo_hazirla(
            ["JCL Adı", "Sorumlu Ekip", "Kategori", "Güncelleme"]
        )
        j_duzen.addWidget(self.tbl_envanter)
        sekmeler.addTab(sek_jcl, "JCL Envanteri")

        # Sekme 2: Ekipler
        sek_ekip = QWidget()
        e_duzen = QVBoxLayout(sek_ekip)
        e_ust = QHBoxLayout()
        e_ust.addStretch()
        btn_e_ekle = QPushButton("Ekip Ekle")
        btn_e_ekle.setObjectName("birincilButon")
        btn_e_ekle.clicked.connect(self._ekip_ekle)
        btn_e_duzenle = QPushButton("Düzenle")
        btn_e_duzenle.clicked.connect(self._ekip_duzenle)
        btn_e_sil = QPushButton("Sil")
        btn_e_sil.setObjectName("tehlikeButon")
        btn_e_sil.clicked.connect(self._ekip_sil)
        e_ust.addWidget(btn_e_ekle)
        e_ust.addWidget(btn_e_duzenle)
        e_ust.addWidget(btn_e_sil)
        e_duzen.addLayout(e_ust)

        self.tbl_ekipler = _tablo_hazirla(["Ekip Adı", "Kategori", "Oluşturulma"])
        e_duzen.addWidget(self.tbl_ekipler)
        sekmeler.addTab(sek_ekip, "Ekipler")

        # Sekme 3: Eşleşmemiş JCL'ler (toplu desen + hızlı satır içi ekip atama)
        sek_es = QWidget()
        es_duzen = QVBoxLayout(sek_es)
        es_duzen.setSpacing(10)

        desen_kutu = QGroupBox("Desen ile Filtreleme ve Toplu Ekip Atama (Joker: * ve ?)")
        desen_dis = QVBoxLayout(desen_kutu)
        desen_dis.setSpacing(8)

        d_satir1 = QHBoxLayout()
        d_satir1.setSpacing(8)
        self.txt_desen = QLineEdit()
        self.txt_desen.setPlaceholderText("Örn: ORNEK*  veya  APP*BAT  (yazdıkça alttaki liste filtrelenir)")
        self.txt_desen.setMinimumWidth(280)
        self.txt_desen.textChanged.connect(self._eslesmemis_filtrele)

        btn_desen_temizle = QPushButton("Filtreyi Temizle")
        btn_desen_temizle.clicked.connect(lambda: self.txt_desen.clear())

        self.lbl_desen_sayac = QLabel("")
        self.lbl_desen_sayac.setObjectName("bilgiMetin")

        d_satir1.addWidget(QLabel("Desen / Ara:"))
        d_satir1.addWidget(self.txt_desen, 1)
        d_satir1.addWidget(btn_desen_temizle)
        d_satir1.addWidget(self.lbl_desen_sayac)
        desen_dis.addLayout(d_satir1)

        d_satir2 = QHBoxLayout()
        d_satir2.setSpacing(10)
        self.cmb_desen_ekip = QComboBox()
        self.cmb_desen_ekip.setEditable(True)
        self.cmb_desen_ekip.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.cmb_desen_ekip.setMinimumWidth(210)
        self.cmb_desen_ekip.lineEdit().setPlaceholderText("Ekip seçin veya yazın...")

        self.cmb_desen_kat = QComboBox()
        self.cmb_desen_kat.setEditable(True)
        self.cmb_desen_kat.addItems(VARSAYILAN_KATEGORILER)
        self.cmb_desen_kat.setMinimumWidth(140)

        self.chk_desen_tum = QCheckBox("Mevcut atananları da güncelle")

        btn_desen_uygula = QPushButton("Desene Uyanlara Ata")
        btn_desen_uygula.setObjectName("birincilButon")
        btn_desen_uygula.clicked.connect(self._desen_uygula)

        d_satir2.addWidget(QLabel("Ekip:"))
        d_satir2.addWidget(self.cmb_desen_ekip)
        d_satir2.addSpacing(8)
        d_satir2.addWidget(QLabel("Kategori:"))
        d_satir2.addWidget(self.cmb_desen_kat)
        d_satir2.addSpacing(8)
        d_satir2.addWidget(self.chk_desen_tum)
        d_satir2.addStretch()
        d_satir2.addWidget(btn_desen_uygula)
        desen_dis.addLayout(d_satir2)
        es_duzen.addWidget(desen_kutu)

        es_ust = QHBoxLayout()
        es_ust.addWidget(
            QLabel("Tekil satırlarda ekip adını listeden seçebilir veya doğrudan yazabilirsiniz:")
        )
        es_ust.addStretch()
        btn_toplu_kaydet = QPushButton("Girilen Eşleştirmeleri Kaydet")
        btn_toplu_kaydet.setObjectName("birincilButon")
        btn_toplu_kaydet.clicked.connect(self._eslesmemis_toplu_kaydet)
        es_ust.addWidget(btn_toplu_kaydet)
        es_duzen.addLayout(es_ust)

        self.tbl_eslesmemis = QTableWidget(0, 3)
        self.tbl_eslesmemis.setHorizontalHeaderLabels(["JCL Adı", "Sorumlu Ekip (Seç veya Yaz)", "Kategori"])
        self.tbl_eslesmemis.verticalHeader().setVisible(False)
        self.tbl_eslesmemis.setAlternatingRowColors(True)
        self.tbl_eslesmemis.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tbl_eslesmemis.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        es_duzen.addWidget(self.tbl_eslesmemis)
        sekmeler.addTab(sek_es, "Eşleşmemiş JCL'ler")

        # Sekme 4: Birden Fazla Ekip Bilgisi Olan JCL'ler (Çakışmalar)
        sek_cak = QWidget()
        ck_duzen = QVBoxLayout(sek_cak)
        ck_duzen.setSpacing(10)
        lbl_ck_info = QLabel(
            "Rapor yüklemelerinde mevcut envanterden farklı bir ekip adı gelen JCL'ler burada listelenir. "
            "Seçili satır için mevcut ekibi koruyabilir veya yeni ekibi envantere uygulayabilirsiniz."
        )
        lbl_ck_info.setObjectName("bilgiMetin")
        lbl_ck_info.setWordWrap(True)
        ck_duzen.addWidget(lbl_ck_info)

        ck_ust = QHBoxLayout()
        self.lbl_cakisma_sayac = QLabel("0 çakışma")
        self.lbl_cakisma_sayac.setObjectName("bilgiMetin")
        ck_ust.addWidget(self.lbl_cakisma_sayac)
        ck_ust.addStretch()

        btn_ck_koru = QPushButton("Mevcut Ekibi Koru")
        btn_ck_koru.clicked.connect(lambda: self._cakisma_coz(False))
        btn_ck_uygula = QPushButton("Yeni Ekibi Uygula")
        btn_ck_uygula.setObjectName("birincilButon")
        btn_ck_uygula.clicked.connect(lambda: self._cakisma_coz(True))
        ck_ust.addWidget(btn_ck_koru)
        ck_ust.addWidget(btn_ck_uygula)
        ck_duzen.addLayout(ck_ust)

        self.tbl_cakismalar = _tablo_hazirla(
            ["JCL Adı", "Mevcut Ekip", "Gelen Yeni Ekip", "Kaynak Dosya", "Tespit Tarihi"]
        )
        ck_duzen.addWidget(self.tbl_cakismalar, 1)
        sekmeler.addTab(sek_cak, "Birden Fazla Ekip (Çakışmalar)")
        self._cakisma_onbellek: list[dict[str, Any]] = []

        duzen.addWidget(sekmeler, 1)
        return sayfa

    def _jcl_ekle(self) -> None:
        dlg = JclAtamaDialog(self.db.ekip_listele(), self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            jcl, ekip_id, aciklama = dlg.degerler()
            try:
                self.db.envanter_kaydet(jcl, ekip_id, aciklama)
                self.db.log_ekle("JCL eklendi/güncellendi", f"{jcl} | Ekip ID: {ekip_id}", kaynak=jcl)
            except Exception as hata:
                QMessageBox.warning(self, "Uyarı", str(hata))
                return
            self.tum_verileri_yenile()

    def _jcl_duzenle(self) -> None:
        satir = self.tbl_envanter.currentRow()
        if satir < 0:
            QMessageBox.warning(self, "Uyarı", "Lütfen düzenlemek istediğiniz JCL satırını seçin.")
            return
        secili_jcl = self.tbl_envanter.item(satir, 0).text()
        kayit = next((k for k in self._envanter_onbellek if k["jcl_adi"] == secili_jcl), None)
        if not kayit:
            return
        dlg = JclAtamaDialog(
            self.db.ekip_listele(),
            self,
            jcl_adi=kayit["jcl_adi"],
            ekip_id=kayit["ekip_id"],
            aciklama=kayit["aciklama"],
            jcl_kilitli=True,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            jcl, ekip_id, aciklama = dlg.degerler()
            self.db.envanter_kaydet(jcl, ekip_id, aciklama)
            self.db.log_ekle("JCL düzenlendi", f"{jcl} | Ekip ID: {ekip_id}", kaynak=jcl)
            self.tum_verileri_yenile()

    def _jcl_sil(self) -> None:
        satir = self.tbl_envanter.currentRow()
        if satir < 0:
            QMessageBox.warning(self, "Uyarı", "Lütfen silmek istediğiniz JCL satırını seçin.")
            return
        secili_jcl = self.tbl_envanter.item(satir, 0).text()
        kayit = next((k for k in self._envanter_onbellek if k["jcl_adi"] == secili_jcl), None)
        if not kayit:
            return
        cevap = QMessageBox.question(
            self, "JCL Sil", f"{kayit['jcl_adi']} envanterden silinsin mi?"
        )
        if cevap == QMessageBox.StandardButton.Yes:
            self.db.envanter_sil(kayit["id"])
            self.db.log_ekle("JCL silindi", kayit["jcl_adi"], seviye="UYARI", kaynak=kayit["jcl_adi"])
            self.tum_verileri_yenile()

    def _envanter_ice_aktar(self) -> None:
        dosya, _ = QFileDialog.getOpenFileName(
            self,
            "Envanter Dosyası Seç",
            str(Path.cwd()),
            "Desteklenen Dosyalar (*.xlsx *.xlsm *.txt *.csv);;Tüm Dosyalar (*.*)",
        )
        if not dosya:
            return
        yol = Path(dosya)
        def _ice_aktar() -> dict[str, int]:
            yedek_yol = self.db.otomatik_yedek_al("envanter_ice_aktar")
            self.db.log_ekle("Otomatik DB yedeği alındı", str(yedek_yol), kaynak=yedek_yol.name)
            kayitlar = envanter_dosyasi_ayristir(yol)
            sonuc = self.db.envanter_toplu_aktar(kayitlar)
            self.db.log_ekle(
                "Envanter içe aktarıldı",
                f"Eklenen: {sonuc['eklenen']}, Güncellenen: {sonuc['guncellenen']}, Yeni Ekip: {sonuc['yeni_ekip']}",
                kaynak=yol.name,
            )
            return sonuc

        def _tamam(sonuc: dict[str, int]) -> None:
            QMessageBox.information(
                self,
                "Envanter Güncellendi",
                f"Eklenen JCL: {sonuc['eklenen']}\n"
                f"Güncellenen JCL: {sonuc['guncellenen']}\n"
                f"Yeni Oluşturulan Ekip: {sonuc['yeni_ekip']}",
            )
            self.tum_verileri_yenile()

        def _hata(mesaj: str) -> None:
            self.db.log_ekle("Envanter içe aktarma hatası", mesaj, seviye="HATA", kaynak=yol.name)
            QMessageBox.critical(self, "İçe Aktarma Hatası", mesaj)

        self._arka_planda_calistir(
            "Envanter dosyası içe aktarılıyor...",
            _ice_aktar,
            _tamam,
            _hata,
        )

    def _envanter_disa_aktar(self) -> None:
        dosya, _ = QFileDialog.getSaveFileName(
            self,
            "Envanter Excel Kaydet",
            str(Path.cwd() / "jcl_envanter_sablon.xlsx"),
            "Excel Dosyası (*.xlsx)",
        )
        if not dosya:
            return
        kayitlar = self.db.envanter_listele()

        def _tamam(_) -> None:
            self.db.log_ekle("Envanter dışa aktarıldı", dosya, kaynak=Path(dosya).name)
            QMessageBox.information(self, "Kaydedildi", f"Envanter dosyası kaydedildi:\n{dosya}")

        def _hata(mesaj: str) -> None:
            self.db.log_ekle("Envanter dışa aktarma hatası", mesaj, seviye="HATA")
            QMessageBox.critical(self, "Dışa Aktarma Hatası", mesaj)

        self._arka_planda_calistir(
            "Envanter Excel oluşturuluyor...",
            lambda: envanter_excel_olustur(dosya, kayitlar),
            _tamam,
            _hata,
        )

    def _ekip_ekle(self) -> None:
        dlg = EkipDuzenleDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            ad, kategori = dlg.degerler()
            try:
                self.db.ekip_kaydet(ad, kategori)
                self.db.log_ekle("Ekip eklendi", f"{ad} ({kategori})", kaynak=ad)
            except Exception as hata:
                QMessageBox.warning(self, "Uyarı", str(hata))
                return
            self.tum_verileri_yenile()

    def _ekip_duzenle(self) -> None:
        satir = self.tbl_ekipler.currentRow()
        if satir < 0:
            QMessageBox.warning(self, "Uyarı", "Lütfen düzenlemek istediğiniz ekibi seçin.")
            return
        secili_ad = self.tbl_ekipler.item(satir, 0).text()
        kayit = next((e for e in self._ekip_onbellek if e["ad"] == secili_ad), None)
        if not kayit:
            return
        dlg = EkipDuzenleDialog(self, ad=kayit["ad"], kategori=kayit["kategori"])
        if dlg.exec() == QDialog.DialogCode.Accepted:
            ad, kategori = dlg.degerler()
            try:
                self.db.ekip_kaydet(ad, kategori, ekip_id=kayit["id"])
                self.db.log_ekle("Ekip düzenlendi", f"{ad} ({kategori})", kaynak=ad)
            except Exception as hata:
                QMessageBox.warning(self, "Uyarı", str(hata))
                return
            self.tum_verileri_yenile()

    def _ekip_sil(self) -> None:
        satir = self.tbl_ekipler.currentRow()
        if satir < 0:
            QMessageBox.warning(self, "Uyarı", "Lütfen silmek istediğiniz ekibi seçin.")
            return
        secili_ad = self.tbl_ekipler.item(satir, 0).text()
        kayit = next((e for e in self._ekip_onbellek if e["ad"] == secili_ad), None)
        if not kayit:
            return
        cevap = QMessageBox.question(
            self,
            "Ekip Sil",
            f"'{kayit['ad']}' ekibi silinecek (bağlı JCL'ler 'Atanmamış' olur). Onaylıyor musunuz?",
        )
        if cevap == QMessageBox.StandardButton.Yes:
            self.db.ekip_sil(kayit["id"])
            self.db.log_ekle("Ekip silindi", kayit["ad"], seviye="UYARI", kaynak=kayit["ad"])
            self.tum_verileri_yenile()

    def _desen_uygula(self) -> None:
        desen = self.txt_desen.text().strip().upper()
        ekip = self.cmb_desen_ekip.currentText().strip()
        kat = self.cmb_desen_kat.currentText().strip() or "Yazılım"
        sadece_eslesmemis = not self.chk_desen_tum.isChecked()
        if not desen or not ekip:
            QMessageBox.warning(self, "Uyarı", "Lütfen hem JCL deseni (ör. ORNEK*) hem de ekip adı girin.")
            return
        try:
            sonuc = self.db.desen_ile_ekip_ata(
                desen=desen,
                ekip_adi=ekip,
                kategori=kat,
                sadece_eslesmemis=sadece_eslesmemis,
            )
        except Exception as hata:
            QMessageBox.critical(self, "Hata", str(hata))
            return
        if sonuc["eslesen"] == 0:
            QMessageBox.information(
                self,
                "Eşleşme Bulunamadı",
                f"'{desen}' desenine uyan JCL bulunamadı.",
            )
            return
        self.db.log_ekle(
            "Desen ile toplu ekip atama",
            f"Desen: {desen} → Ekip: {ekip} ({kat}) | Güncellenen JCL: {sonuc['eslesen']}",
            kaynak=desen,
        )
        QMessageBox.information(
            self,
            "Toplu Atama Tamamlandı",
            f"'{desen}' desenine uyan {sonuc['eslesen']} JCL → '{ekip}' ({kat}) olarak atandı.",
        )
        self.txt_desen.clear()
        self.tum_verileri_yenile()

    def _eslesmemis_tablo_yenile(self) -> None:
        self._eslesmemis_onbellek = self.db.eslesmemis_jcller()
        ekip_adlari = sorted(e["ad"] for e in self._ekip_onbellek)
        ekip_kategorileri = {e["ad"].lower(): e["kategori"] for e in self._ekip_onbellek}

        # Desen ComboBox'ını da güncel ekiplerle yenile (boş satır olmadan)
        if hasattr(self, "cmb_desen_ekip"):
            eski_metin = self.cmb_desen_ekip.currentText()
            self.cmb_desen_ekip.blockSignals(True)
            self.cmb_desen_ekip.clear()
            self.cmb_desen_ekip.addItems(ekip_adlari)
            self.cmb_desen_ekip.setCurrentIndex(-1)
            if eski_metin:
                self.cmb_desen_ekip.setCurrentText(eski_metin)
            desen_comp = QCompleter(ekip_adlari, self.cmb_desen_ekip)
            desen_comp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            desen_comp.setFilterMode(Qt.MatchFlag.MatchContains)
            self.cmb_desen_ekip.setCompleter(desen_comp)
            self.cmb_desen_ekip.blockSignals(False)

        self.tbl_eslesmemis.setRowCount(len(self._eslesmemis_onbellek))
        for r, kayit in enumerate(self._eslesmemis_onbellek):
            it_jcl = QTableWidgetItem(kayit["jcl_adi"])
            it_jcl.setFlags(it_jcl.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tbl_eslesmemis.setItem(r, 0, it_jcl)

            cmb_ekip = QComboBox()
            cmb_ekip.setEditable(True)
            cmb_ekip.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
            cmb_ekip.addItems(ekip_adlari)
            cmb_ekip.setCurrentIndex(-1)
            cmb_ekip.lineEdit().setPlaceholderText("Ekip adı seçin veya yazın...")
            completer = QCompleter(ekip_adlari, cmb_ekip)
            completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            completer.setFilterMode(Qt.MatchFlag.MatchContains)
            cmb_ekip.setCompleter(completer)

            cmb_kat = QComboBox()
            cmb_kat.setEditable(True)
            cmb_kat.addItems(VARSAYILAN_KATEGORILER)

            def _ekip_degisti(metin: str, kat_kutu: QComboBox = cmb_kat) -> None:
                kat = ekip_kategorileri.get(metin.strip().lower())
                if kat:
                    kat_kutu.setCurrentText(kat)

            cmb_ekip.currentTextChanged.connect(_ekip_degisti)
            self.tbl_eslesmemis.setCellWidget(r, 1, cmb_ekip)
            self.tbl_eslesmemis.setCellWidget(r, 2, cmb_kat)
        self._eslesmemis_filtrele()

    def _eslesmemis_filtrele(self) -> None:
        if not hasattr(self, "tbl_eslesmemis"):
            return
        desen = self.txt_desen.text().strip().upper() if hasattr(self, "txt_desen") else ""
        gorunen = 0
        toplam = self.tbl_eslesmemis.rowCount()
        joker_var = "*" in desen or "?" in desen

        for r in range(toplam):
            item = self.tbl_eslesmemis.item(r, 0)
            jcl = item.text().upper() if item else ""
            if not desen:
                eslesti = True
            elif joker_var:
                eslesti = fnmatch.fnmatchcase(jcl, desen)
            else:
                eslesti = desen in jcl
            self.tbl_eslesmemis.setRowHidden(r, not eslesti)
            if eslesti:
                gorunen += 1

        if hasattr(self, "lbl_desen_sayac"):
            if desen:
                self.lbl_desen_sayac.setText(f"{gorunen} / {toplam} JCL eşleşti")
            else:
                self.lbl_desen_sayac.setText(f"Toplam {toplam} eşleşmemiş JCL")

    def _eslesmemis_toplu_kaydet(self) -> None:
        kayitlar: list[dict[str, str]] = []
        for r in range(self.tbl_eslesmemis.rowCount()):
            jcl = self.tbl_eslesmemis.item(r, 0).text().strip().upper()
            cmb_ekip = self.tbl_eslesmemis.cellWidget(r, 1)
            cmb_kat = self.tbl_eslesmemis.cellWidget(r, 2)
            if not isinstance(cmb_ekip, QComboBox) or not isinstance(cmb_kat, QComboBox):
                continue
            ekip_adi = cmb_ekip.currentText().strip()
            if not ekip_adi:
                continue
            kayitlar.append(
                {
                    "jcl_adi": jcl,
                    "ekip_adi": ekip_adi,
                    "kategori": cmb_kat.currentText().strip() or "Yazılım",
                    "aciklama": "",
                }
            )
        if not kayitlar:
            QMessageBox.information(self, "Bilgi", "Kaydedilecek yeni ekip girişi bulunmadı.")
            return
        def _kaydet() -> dict[str, int]:
            sonuc = self.db.envanter_toplu_aktar(kayitlar)
            self.db.log_ekle(
                "Eşleşmemiş JCL'ler atandı",
                f"Atanan: {len(kayitlar)}, Yeni Ekip: {sonuc['yeni_ekip']}",
            )
            return sonuc

        def _tamam(sonuc: dict[str, int]) -> None:
            QMessageBox.information(
                self,
                "Kaydedildi",
                f"{len(kayitlar)} JCL için ekip ataması kaydedildi.\n"
                f"Yeni oluşturulan ekip: {sonuc['yeni_ekip']}",
            )
            self.tum_verileri_yenile()

        self._arka_planda_calistir(
            f"{len(kayitlar)} eşleşmemiş JCL kaydediliyor...",
            _kaydet,
            _tamam,
            lambda m: QMessageBox.critical(self, "Kayıt Hatası", m),
        )

    # ------------------------------------------------------------------
    # Sayfa 4: Raporlar ve Excel Çıktı
    # ------------------------------------------------------------------

    def _cakisma_tablo_yenile(self) -> None:
        if not hasattr(self, "tbl_cakismalar"):
            return
        self._cakisma_onbellek = self.db.cakismalari_listele()
        _tablo_doldur(
            self.tbl_cakismalar,
            [
                [
                    c["jcl_adi"],
                    c["mevcut_ekip"],
                    c["yeni_ekip"],
                    c["kaynak_dosya"],
                    c["tespit_tarihi"],
                ]
                for c in self._cakisma_onbellek
            ],
        )
        self.lbl_cakisma_sayac.setText(f"{len(self._cakisma_onbellek)} çakışma")

    def _cakisma_coz(self, yeni_ekibi_uygula: bool) -> None:
        if not hasattr(self, "tbl_cakismalar"):
            return
        satir = self.tbl_cakismalar.currentRow()
        if satir < 0:
            QMessageBox.warning(self, "Uyarı", "Lütfen çözmek istediğiniz çakışma satırını seçin.")
            return
        jcl = self.tbl_cakismalar.item(satir, 0).text()
        mevcut = self.tbl_cakismalar.item(satir, 1).text()
        yeni = self.tbl_cakismalar.item(satir, 2).text()
        kayit = next(
            (
                c
                for c in self._cakisma_onbellek
                if c["jcl_adi"] == jcl and c["mevcut_ekip"] == mevcut and c["yeni_ekip"] == yeni
            ),
            None,
        )
        if kayit is None:
            return
        self.db.cakisma_coz(int(kayit["id"]), yeni_ekibi_uygula)
        eylem = f"Yeni ekip uygulandı ({yeni})" if yeni_ekibi_uygula else f"Mevcut ekip korundu ({mevcut})"
        self.db.log_ekle("Ekip çakışması çözüldü", f"{jcl}: {eylem}", kaynak=kayit["kaynak_dosya"])
        self.tum_verileri_yenile()

    def _envanter_tablo_yenile(self) -> None:
        arama = self.txt_env_ara.text() if hasattr(self, "txt_env_ara") else ""
        secili_ekip = self.cmb_env_ekip.currentText() if hasattr(self, "cmb_env_ekip") else "Tümü"
        secili_kat = self.cmb_env_kat.currentText() if hasattr(self, "cmb_env_kat") else "Tümü"
        tum = self.db.envanter_listele(arama=arama)
        filtreli = []
        for k in tum:
            ekip_ad = k["ekip_adi"] or "Atanmamış"
            kat_ad = k["kategori"] or "Atanmamış"
            if secili_ekip != "Tümü" and ekip_ad != secili_ekip:
                continue
            if secili_kat != "Tümü" and kat_ad != secili_kat:
                continue
            filtreli.append(k)
        self._envanter_onbellek = filtreli
        _tablo_doldur(
            self.tbl_envanter,
            [
                [
                    k["jcl_adi"],
                    k["ekip_adi"] or "Atanmamış",
                    k["kategori"] or "-",
                    k["guncelleme_tarihi"],
                ]
                for k in self._envanter_onbellek
            ],
        )

