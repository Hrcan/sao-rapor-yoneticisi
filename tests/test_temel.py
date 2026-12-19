"""SAO Rapor ve Envanter Yöneticisi için temel birim testleri."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.db import Veritabani
from app.exporters import _excel_guvenli_deger, donem_etiketi
from app.parsers import (
    _dosya_adindan_donem_bul,
    _dosya_adindan_tur_algila,
    hatali_txt_ayristir,
    uzun_txt_ayristir,
)


class ExporterTestleri(unittest.TestCase):
    def test_excel_formul_enjeksiyonu_korumasi(self) -> None:
        self.assertEqual(_excel_guvenli_deger("=SUM(A1:A2)"), "'=SUM(A1:A2)")
        self.assertEqual(_excel_guvenli_deger("+1+1"), "'+1+1")
        self.assertEqual(_excel_guvenli_deger("-10"), "'-10")
        self.assertEqual(_excel_guvenli_deger("@CMD"), "'@CMD")
        self.assertEqual(_excel_guvenli_deger("NORMAL_JCL"), "NORMAL_JCL")
        self.assertEqual(_excel_guvenli_deger(42), 42)

    def test_donem_etiketi(self) -> None:
        etiket = donem_etiketi("2026-12")
        self.assertIn("2026", etiket)
        self.assertIn("ARALIK", etiket.upper())


class ParserTestleri(unittest.TestCase):
    def test_dosya_adindan_donem_bul(self) -> None:
        self.assertEqual(
            _dosya_adindan_donem_bul("SAO_Rapor_(ARALIK_2026).xlsx"),
            "2026-12",
        )
        self.assertEqual(
            _dosya_adindan_donem_bul("Uzun_Suren_(NİSAN_2026).xlsx"),
            "2026-04",
        )

    def test_dosya_adindan_tur_algila(self) -> None:
        self.assertEqual(
            _dosya_adindan_tur_algila("AYLIK_HATALI_CALISAN_PROD.TXT"),
            "HATALI_PROD",
        )
        self.assertEqual(
            _dosya_adindan_tur_algila("AYLIK_UZUN_CALISAN_GUNICI.TXT"),
            "UZUN_GUNICI",
        )
        self.assertEqual(
            _dosya_adindan_tur_algila("AYLIK_UZUN_CALISAN_TUM_GUN.TXT"),
            "UZUN_TUM_GUN",
        )

    def test_ornek_txt_dosyalari_ayristir(self) -> None:
        ornek_dir = Path(__file__).resolve().parent.parent / "ornek_veriler"
        hatali_txt = ornek_dir / "AYLIK_HATALI_CALISAN_PROD.TXT"
        uzun_txt = ornek_dir / "AYLIK_UZUN_CALISAN_TUM_GUN.TXT"
        if hatali_txt.exists():
            kayitlar = hatali_txt_ayristir(hatali_txt)
            self.assertGreater(len(kayitlar), 0)
            self.assertIn("jcl_adi", kayitlar[0])
        if uzun_txt.exists():
            kayitlar = uzun_txt_ayristir(uzun_txt)
            self.assertGreater(len(kayitlar), 0)
            self.assertIn("sure_dakika", kayitlar[0])


class VeritabaniTestleri(unittest.TestCase):
    def setUp(self) -> None:
        self.gecici = tempfile.TemporaryDirectory()
        self.db_yolu = Path(self.gecici.name) / "data" / "test_sao.db"
        self.db = Veritabani(self.db_yolu)

    def tearDown(self) -> None:
        self.gecici.cleanup()

    def test_ayarlar_ve_loglar(self) -> None:
        self.db.ayar_kaydet("excel_limit", "100")
        self.assertEqual(self.db.ayar_getir("excel_limit"), "100")
        self.assertEqual(self.db.ayar_getir("olmayan", "vars"), "vars")
        self.db.log_ekle("TEST", "Birim testi log kaydı", "BILGI", "unittest")
        loglar = self.db.log_listele(limit=10)
        self.assertTrue(any(l["islem"] == "TEST" for l in loglar))

    def test_ekip_desen_atama_ve_cakisma(self) -> None:
        ekip1 = self.db.ekip_getir_veya_olustur("Ekip Alfa", "Yazılım")
        self.db.ekip_getir_veya_olustur("Ekip Beta", "Ana Sistemler")
        self.db.hatali_veri_yukle(
            donem="2026-11",
            kaynak_dosya="test_kasim.txt",
            kayitlar=[
                {
                    "jcl_adi": "ALFA001",
                    "hata_sayi": 3,
                    "son_hata_trh": "2026-11-15",
                    "hata_sayi_yillik": 5,
                },
                {
                    "jcl_adi": "ALFA002",
                    "hata_sayi": 1,
                    "son_hata_trh": "2026-11-10",
                    "hata_sayi_yillik": 2,
                },
            ],
        )
        atanan = self.db.desen_ile_ekip_ata("ALFA*", "Ekip Alfa")
        self.assertEqual(atanan["eslesen"], 2)

        tespit = self.db.ekip_cakismasi_tespit_et(
            [{"jcl_adi": "ALFA001", "ekip_adi": "Ekip Beta"}],
            "yeni.xlsx",
        )
        self.assertEqual(len(tespit), 1)
        cakismalar = self.db.cakismalari_listele()
        self.assertEqual(len(cakismalar), 1)

        # Yeni ekibi uygula
        self.db.cakisma_coz(cakismalar[0]["id"], yeni_ekibi_uygula=True)
        self.assertEqual(len(self.db.cakismalari_listele()), 0)
        envanter = self.db.envanter_listele(arama="ALFA001")
        self.assertEqual(envanter[0]["ekip_adi"], "Ekip Beta")

    def test_indeksler_ve_sema_surumu(self) -> None:
        with closing(sqlite3.connect(self.db_yolu)) as conn:
            indeksler = {
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index'"
                ).fetchall()
            }
            user_version = conn.execute("PRAGMA user_version").fetchone()[0]
            journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        self.assertIn("idx_hatali_donem", indeksler)
        self.assertIn("idx_hatali_donem_jcl", indeksler)
        self.assertIn("idx_uzun_donem_jcl", indeksler)
        self.assertIn("idx_donem_tur_donem", indeksler)
        self.assertIn("idx_cakisma_jcl", indeksler)
        self.assertEqual(user_version, 2)
        self.assertEqual(journal_mode.lower(), "wal")

    def test_yedek_rotasyonu(self) -> None:
        yedek_dir = Path(self.gecici.name) / "yedekler"
        yedek_dir.mkdir(parents=True, exist_ok=True)
        for i in range(5):
            dosya = yedek_dir / f"otomatik_yukleme_2026-12-0{i + 1}_10-00-00.db"
            dosya.write_bytes(b"test")
        # Manuel yedek silinmemeli
        manuel = yedek_dir / "manuel_yedek.db"
        manuel.write_bytes(b"manuel")
        silinen = self.db.yedek_rotasyonu_uygula(yedek_dir, maks_yedek=2)
        self.assertEqual(len(silinen), 3)
        kalan = sorted(p.name for p in yedek_dir.glob("*.db"))
        self.assertIn("manuel_yedek.db", kalan)
        self.assertEqual(len([p for p in kalan if p.startswith("otomatik_")]), 2)

    def test_anomali_ozeti_ve_dashboard(self) -> None:
        self.db.hatali_veri_yukle(
            donem="2026-10",
            kaynak_dosya="ekim.txt",
            kayitlar=[
                {"jcl_adi": "SIKRA01", "hata_sayi": 2, "son_hata_trh": "", "hata_sayi_yillik": 2},
                {"jcl_adi": "STABIL1", "hata_sayi": 4, "son_hata_trh": "", "hata_sayi_yillik": 4},
            ],
        )
        self.db.hatali_veri_yukle(
            donem="2026-11",
            kaynak_dosya="kasim.txt",
            kayitlar=[
                {"jcl_adi": "SIKRA01", "hata_sayi": 5, "son_hata_trh": "", "hata_sayi_yillik": 7},
                {"jcl_adi": "STABIL1", "hata_sayi": 4, "son_hata_trh": "", "hata_sayi_yillik": 8},
            ],
        )
        self.db.uzun_veri_yukle(
            donem="2026-10",
            rapor_turu="UZUN_TUM_GUN",
            kaynak_dosya="u_ekim.txt",
            kayitlar=[{"jcl_adi": "YAVAS01", "calisma_sayisi": 10, "sure_dakika": 100}],
        )
        self.db.uzun_veri_yukle(
            donem="2026-11",
            rapor_turu="UZUN_TUM_GUN",
            kaynak_dosya="u_kasim.txt",
            kayitlar=[{"jcl_adi": "YAVAS01", "calisma_sayisi": 10, "sure_dakika": 180}],
        )

        anom = self.db.anomali_ozeti(esik_yuzde=50.0)
        self.assertEqual(anom["toplam"], 2)
        self.assertEqual(anom["hatali_artislari"][0]["jcl_adi"], "SIKRA01")
        self.assertEqual(anom["sure_artislari"][0]["jcl_adi"], "YAVAS01")

        dash = self.db.dashboard_verileri()
        self.assertIn("top_hatali", dash)
        self.assertIn("top_uzun", dash)
        trend = self.db.trend_verileri()
        self.assertGreaterEqual(len(trend["hatali_trend"]), 2)
        self.assertGreaterEqual(len(trend["uzun_trend"]), 2)
        kars = self.db.donem_karsilastirma("2026-11")
        self.assertIn("satirlar", kars)
        darbogaz = self.db.ortalama_sure_darbogazlari(son_ay=6)
        self.assertTrue(any(d["jcl_adi"] == "YAVAS01" for d in darbogaz))

    def test_birebir_ayni_sha256(self) -> None:
        kayitlar = [{"jcl_adi": "AYNI01", "hata_sayi": 3, "son_hata_trh": "", "hata_sayi_yillik": 3}]
        self.db.hatali_veri_yukle("2026-11", "ayni.txt", kayitlar)
        self.assertIsNotNone(self.db.birebir_ayni_var_mi("2026-11", "HATALI_PROD", kayitlar))
        farkli = [{"jcl_adi": "AYNI01", "hata_sayi": 4, "son_hata_trh": "", "hata_sayi_yillik": 4}]
        self.assertIsNone(self.db.birebir_ayni_var_mi("2026-11", "HATALI_PROD", farkli))

    def test_excel_export_gercek_dosya(self) -> None:
        import openpyxl

        from app.exporters import envanter_excel_olustur, hatali_rapor_excel_olustur

        hedef_h = Path(self.gecici.name) / "hatali.xlsx"
        hatali_rapor_excel_olustur(
            hedef_h,
            "2026-11",
            [
                {
                    "jcl_adi": "=EVIL()",
                    "hata_sayi": 2,
                    "son_hata_trh": "",
                    "hata_sayi_yillik": 2,
                    "ekip_adi": "Ekip1",
                    "kategori": "Yazılım",
                }
            ],
        )
        self.assertTrue(hedef_h.exists())
        wb = openpyxl.load_workbook(hedef_h)
        self.assertGreaterEqual(len(wb.sheetnames), 1)
        wb.close()

        hedef_e = Path(self.gecici.name) / "env.xlsx"
        envanter_excel_olustur(
            hedef_e,
            [{"jcl_adi": "JCL01", "ekip_adi": "Ekip1", "kategori": "Yazılım", "aciklama": "", "guncelleme_tarihi": ""}],
        )
        self.assertTrue(hedef_e.exists())

    def test_parser_gecersiz_uzanti_guvenlik(self) -> None:
        from app.parsers import _dosya_guvenlik_kontrolu

        sahte = Path(self.gecici.name) / "kotu.exe"
        sahte.write_bytes(b"MZ")
        with self.assertRaises(ValueError):
            _dosya_guvenlik_kontrolu(sahte)

    def test_kronik_hatali_isler(self) -> None:
        self.db.hatali_veri_yukle(
            donem="2026-10",
            kaynak_dosya="ekim.txt",
            kayitlar=[{"jcl_adi": "KRONIK1", "hata_sayi": 2, "son_hata_trh": "", "hata_sayi_yillik": 2}],
        )
        self.db.hatali_veri_yukle(
            donem="2026-11",
            kaynak_dosya="kasim.txt",
            kayitlar=[{"jcl_adi": "KRONIK1", "hata_sayi": 4, "son_hata_trh": "", "hata_sayi_yillik": 6}],
        )
        sonuc = self.db.kronik_hatali_isler(min_tekrar=2)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["jcl_adi"], "KRONIK1")
        self.assertEqual(sonuc[0]["toplam_hata"], 6)

    def test_coklu_thread_guvenli_yazma(self) -> None:
        import threading

        hatalar: list[Exception] = []

        def _yaz(thread_id: int) -> None:
            try:
                for i in range(15):
                    self.db.log_ekle(f"T{thread_id}-I{i}", "eşzamanlı test")
                    self.db.ayar_kaydet(f"anahtar_{thread_id}", str(i))
            except Exception as exc:
                hatalar.append(exc)

        threadler = [threading.Thread(target=_yaz, args=(t,)) for t in range(4)]
        for t in threadler:
            t.start()
        for t in threadler:
            t.join()

        self.assertEqual(hatalar, [])
        loglar = self.db.log_listele(limit=100)
        self.assertEqual(len(loglar), 60)
        for t_id in range(4):
            self.assertEqual(self.db.ayar_getir(f"anahtar_{t_id}"), "14")

    def test_dashboard_coklu_ay_ve_donem_secimi(self) -> None:
        self.db.hatali_veri_yukle(
            "2026-09", "eylul.txt", [{"jcl_adi": "J1", "hata_sayi": 2, "son_hata_trh": "", "hata_sayi_yillik": 2}]
        )
        self.db.hatali_veri_yukle(
            "2026-10", "ekim.txt", [{"jcl_adi": "J1", "hata_sayi": 3, "son_hata_trh": "", "hata_sayi_yillik": 5}]
        )
        self.db.uzun_veri_yukle(
            "2026-10", "UZUN_TUM_GUN", "uzun.txt", [{"jcl_adi": "U1", "calisma_sayisi": 2, "sure_dakika": 120}]
        )
        coklu = self.db.dashboard_verileri(son_ay=3)
        self.assertEqual(coklu["hatali_donem"], "Son 2 Ay")
        self.assertEqual(coklu["toplam_hata"], 5)
        self.assertEqual(coklu["toplam_sure_saat"], 2.0)

        tek = self.db.dashboard_verileri(secili_donem="2026-09")
        self.assertEqual(tek["hatali_donem"], "2026-09")
        self.assertEqual(tek["toplam_hata"], 2)

        yok = self.db.dashboard_verileri(secili_donem="2099-01")
        self.assertEqual(yok["hatali_donem"], "")
        self.assertEqual(yok["toplam_hata"], 0)
        self.assertEqual(yok["toplam_sure_saat"], 0.0)

    def test_bos_veri_dashboard_ve_anomali(self) -> None:
        dash = self.db.dashboard_verileri()
        self.assertEqual(dash["toplam_hata"], 0)
        self.assertEqual(dash["top_hatali"], [])
        anomali = self.db.anomali_ozeti()
        self.assertEqual(anomali["toplam"], 0)
        self.assertEqual(anomali["hatali_artislari"], [])
        self.assertEqual(anomali["sure_artislari"], [])

    def test_cakisma_coz_her_iki_secenek(self) -> None:
        self.db.envanter_toplu_aktar(
            [
                {"jcl_adi": "KORU1", "ekip_adi": "Ekip A", "kategori": "Yazılım"},
                {"jcl_adi": "DEGIS1", "ekip_adi": "Ekip A", "kategori": "Yazılım"},
            ]
        )
        self.db.ekip_cakismasi_tespit_et(
            [
                {"jcl_adi": "KORU1", "ekip_adi": "Ekip B"},
                {"jcl_adi": "DEGIS1", "ekip_adi": "Ekip C"},
            ],
            "cakisma.xlsx",
        )
        cakismalar = {c["jcl_adi"]: c["id"] for c in self.db.cakismalari_listele()}
        self.db.cakisma_coz(cakismalar["KORU1"], yeni_ekibi_uygula=False)
        self.db.cakisma_coz(cakismalar["DEGIS1"], yeni_ekibi_uygula=True)
        self.assertEqual(self.db.cakismalari_listele(), [])
        env = {r["jcl_adi"]: r["ekip_adi"] for r in self.db.envanter_listele()}
        self.assertEqual(env["KORU1"], "Ekip A")
        self.assertEqual(env["DEGIS1"], "Ekip C")

    def test_proje_koku_ve_varsayilan_db_yolu(self) -> None:
        from app.db import PROJE_KOKU, VARSAYILAN_DB_YOLU

        self.assertTrue((PROJE_KOKU / "app").is_dir())
        self.assertNotEqual(PROJE_KOKU.name, "app")
        self.assertEqual(VARSAYILAN_DB_YOLU, PROJE_KOKU / "data" / "sao_rapor.db")

    def test_veritabani_yonetimi_tam_yetkili(self) -> None:
        bilgi = self.db.veritabani_bilgisi()
        tablo_adlari = {t["ad"] for t in bilgi["tablolar"]}
        self.assertIn("ekipler", tablo_adlari)

        rowid = self.db.tablo_satir_ekle(
            "ekipler",
            {"ad": "Test Ekip", "kategori": "Yazılım", "aktif": 1, "olusturma_tarihi": "2026-12-19 12:00:00"},
        )
        self.assertGreater(rowid, 0)
        self.db.tablo_hucre_guncelle("ekipler", rowid, "kategori", "AYDB")
        oniz = self.db.tablo_onizleme("ekipler", limit=50, arama="Test Ekip")
        self.assertEqual(len(oniz["satirlar"]), 1)
        self.assertEqual(oniz["satirlar"][0]["kategori"], "AYDB")

        sql_sec = self.db.sql_calistir("SELECT ad, kategori FROM ekipler WHERE ad = 'Test Ekip'")
        self.assertEqual(sql_sec["tip"], "sorgu")
        self.assertEqual(sql_sec["satirlar"][0][1], "AYDB")

        sql_upd = self.db.sql_calistir("UPDATE ekipler SET kategori = 'Diğer' WHERE ad = 'Test Ekip'")
        self.assertEqual(sql_upd["tip"], "komut")
        self.assertEqual(sql_upd["etkilenen"], 1)

        self.db.tablo_satir_sil("ekipler", rowid)
        oniz2 = self.db.tablo_onizleme("ekipler", limit=50, arama="Test Ekip")
        self.assertEqual(oniz2["satirlar"], [])


if __name__ == "__main__":
    unittest.main()
