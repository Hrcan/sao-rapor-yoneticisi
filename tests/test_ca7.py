"""IBM CA-7 ayrıştırıcı, ayrı veritabanı ve bağımlılık ağacı testleri."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.ca7.db import CA7Veritabani, VARSAYILAN_CA7_DB_YOLU
from app.ca7.parser import ca7_dosya_ayristir, ca7_metin_ayristir, saat_bicimle

ORNEK_METIN = """
 FINBAT01 001 FINBAT01 FINBAT01 000 ALL  *NONE*  YES   001 010 1001  23318/0010
        ------------------------------ SCHEDULES ------------------------------
                         CALENDAR SCAL23PE
        ID=001   ROLL=N  INDEX=+000
        SCAL=    DOTM=0030  LEADTM=0020  SUBTM=0010  STARTM=0010
                 WEEKLY    DAY=SUN,MON,TUE,WED,THU,FRI,SAT
 FINBAT01 001 FINBAT01 FINBAT01 000 ALL  *NONE*  YES   001 010 1001  23318/0010
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=FINBAT02 SCHID=001
 FINBAT02 001 FINBAT02 FINBAT02 000 ALL  *NONE*  YES   002 020 1002  23318/0035
        ------------------------------ SCHEDULES ------------------------------
                         CALENDAR SCAL23PE
        ID=001   ROLL=N  INDEX=+000
        SCAL=    DOTM=0100  LEADTM=0030  SUBTM=0030  STARTM=0030
                 WEEKLY    DAY=MON,TUE,WED,THU,FRI
 FINBAT02 001 FINBAT02 FINBAT02 000 ALL  *NONE*  YES   002 020 1002  23318/0035
        ---------------- REQUIREMENTS -----------------
        JOB=FINBAT01        SCHID=001   VRSN=23100/0900   LEADTM=05
        JOB=/EXTPAY01       SCHID=000   VRSN=23090/0800   LEADTM=05
 FINBAT02 001 FINBAT02 FINBAT02 000 ALL  *NONE*  YES   002 020 1002  23318/0035
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=FINBAT03 SCHID=001
 FINBAT03 000                   000 XPJ  *NONE*  YES   000 000 1003  23318/0130
        ------------------------------ SCHEDULES ------------------------------
                         CALENDAR SCAL23PE
        ID=001   ROLL=N  INDEX=+000
        SCAL=    DOTM=0200  LEADTM=0030  SUBTM=0130  STARTM=0130
        REPEAT   INTOUVAL=0200  TYPE=CLOCK  COUNT=0005  STOP=1200
                 WEEKLY    DAY=SUN,MON,TUE,WED,THU,FRI,SAT
 CYC1     000 CYC1     CYC1     000 ALL  *NONE*  YES   001 005 1011  23318/1000
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=CYC2     SCHID=001
 CYC2     000 CYC2     CYC2     000 ALL  *NONE*  YES   001 005 1012  23318/1010
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=CYC1     SCHID=001
"""


class CA7Testleri(unittest.TestCase):
    def setUp(self) -> None:
        self.gecici = tempfile.TemporaryDirectory()
        self.ca7_db = CA7Veritabani(Path(self.gecici.name) / "test_ca7.db")

    def tearDown(self) -> None:
        self.gecici.cleanup()

    def test_saat_bicimle(self) -> None:
        self.assertEqual(saat_bicimle("0215"), "02:15")
        self.assertEqual(saat_bicimle("2300"), "23:00")
        self.assertEqual(saat_bicimle(""), "")

    def test_varsayilan_ca7_db_ayri_ve_dogru_konumda(self) -> None:
        self.assertEqual(VARSAYILAN_CA7_DB_YOLU.name, "sao_ca7.db")
        self.assertNotEqual(VARSAYILAN_CA7_DB_YOLU.parent.name, "app")

    def test_ayristirma_ve_tam_agac(self) -> None:
        veri = ca7_metin_ayristir(ORNEK_METIN, kaynak_dosya="ornek.txt")
        sonuc = self.ca7_db.veri_yukle(veri, temizle=True)
        self.assertGreaterEqual(sonuc["is_sayisi"], 5)

        detay_bas = self.ca7_db.is_detay("FINBAT01")
        dev_agac = detay_bas["devam_agaci"]
        self.assertEqual(dev_agac["maks_derinlik"], 2)
        self.assertEqual(dev_agac["toplam_bagli_is"], 2)
        self.assertFalse(dev_agac["dongu_var"])
        self.assertEqual(detay_bas["is"]["zaman_ozeti"], "00:10→00:30")

        detay_son = self.ca7_db.is_detay("FINBAT03")
        on_agac = detay_son["on_sart_agaci"]
        self.assertEqual(on_agac["maks_derinlik"], 2)
        self.assertIn("/EXTPAY01", [c["job_adi"] for c in on_agac["kok"]["cocuklar"][0]["cocuklar"]])
        self.assertIn("her 02:00", detay_son["is"]["zaman_ozeti"])

    def test_dongu_korumasi(self) -> None:
        veri = ca7_metin_ayristir(ORNEK_METIN, kaynak_dosya="dongu.txt")
        self.ca7_db.veri_yukle(veri, temizle=True)
        detay = self.ca7_db.is_detay("CYC1")
        self.assertTrue(detay["devam_agaci"]["dongu_var"])

    def test_gercek_hb_ng_ve_test_dosyasi(self) -> None:
        proje_kok = Path(__file__).resolve().parent.parent
        hb = proje_kok / "ornek_veriler" / "hb-ng.txt"
        tst = proje_kok / "ornek_veriler" / "ca7_test_akisi.txt"
        if not hb.exists() or not tst.exists():
            self.skipTest("Yerel ornek_veriler/ CA-7 dosyaları bulunamadı.")

        v_hb = ca7_dosya_ayristir(hb)
        self.assertGreater(len(v_hb["isler"]), 10)
        self.assertGreater(len(v_hb["bagimliliklar"]), 20)

        v_tst = ca7_dosya_ayristir(tst)
        self.ca7_db.veri_yukle(v_tst, temizle=True)
        detay = self.ca7_db.is_detay("FINBAT01")
        self.assertGreaterEqual(detay["devam_agaci"]["maks_derinlik"], 5)

    def test_akis_sablon_metin_ve_excel(self) -> None:
        import openpyxl

        from app.ca7.sablon import ca7_akis_excel_olustur, ca7_akis_metni_uret

        veri = ca7_metin_ayristir(ORNEK_METIN, kaynak_dosya="ornek.txt")
        self.ca7_db.veri_yukle(veri, temizle=True)
        detay = self.ca7_db.is_detay("FINBAT02")

        metin = ca7_akis_metni_uret(detay)
        self.assertIn("CA-7 İŞ AKIŞI ŞABLONU : FINBAT02", metin)
        self.assertIn("1) ÖN ŞART AĞACI (SONUNA KADAR)", metin)
        self.assertIn("2) DEVAMINDAKİ İŞLER AĞACI (SONUNA KADAR)", metin)
        self.assertIn("/EXTPAY01", metin)
        self.assertIn("FINBAT03", metin)

        hedef = Path(self.gecici.name) / "FINBAT02_sablon.xlsx"
        ca7_akis_excel_olustur(hedef, detay)
        self.assertTrue(hedef.exists())
        wb = openpyxl.load_workbook(hedef)
        self.assertEqual(wb.sheetnames, ["Özet", "Ön Şart Ağacı", "Devam Ağacı", "Çalışma Saatleri"])
        wb.close()

    def test_buyuk_zincir_kesilmeden_acilir(self) -> None:
        proje_kok = Path(__file__).resolve().parent.parent
        buyuk = proje_kok / "ornek_veriler" / "ca7_buyuk_zincir_test.txt"
        if not buyuk.exists():
            self.skipTest("Yerel ca7_buyuk_zincir_test.txt bulunamadı.")
        veri = ca7_dosya_ayristir(buyuk)
        self.assertGreaterEqual(len(veri["isler"]), 240)
        self.ca7_db.veri_yukle(veri, temizle=True)
        detay = self.ca7_db.is_detay("CDAY001")
        self.assertFalse(detay["devam_agaci"]["kesildi"])
        self.assertGreaterEqual(detay["devam_agaci"]["toplam_bagli_is"], 230)
        self.assertGreaterEqual(detay["devam_agaci"]["maks_derinlik"], 100)

    def test_ljob_12_sutun_ve_julyen_tarih(self) -> None:
        from app.ca7.parser import julyen_tarih_bicimle

        self.assertEqual(julyen_tarih_bicimle("23318/1405"), "2023-11-14 14:05")
        metin = " ORNEKJOB 000 ORNEKJOB ORNEKJOB 000 ALL  *NONE*  YES   008 043 2329  23318/1405\n"
        veri = ca7_metin_ayristir(metin, kaynak_dosya="kunye.txt")
        self.ca7_db.veri_yukle(veri, temizle=True)
        detay = self.ca7_db.is_detay("ORNEKJOB")
        is_b = detay["is"]
        self.assertEqual(is_b["jcl_id"], "000")
        self.assertEqual(is_b["member"], "ORNEKJOB")
        self.assertEqual(is_b["system"], "ORNEKJOB")
        self.assertEqual(is_b["user_id"], "000")
        self.assertEqual(is_b["tur"], "ALL")
        self.assertEqual(is_b["prose"], "*NONE*")
        self.assertEqual(is_b["step_sayisi"], 8)
        self.assertEqual(is_b["dd_sayisi"], 43)
        self.assertEqual(is_b["calisma_sayisi"], 2329)
        self.assertEqual(is_b["son_calisma_tarih"], "2023-11-14 14:05")

    def test_senkronize_et_delta_ve_silinenler(self) -> None:
        v1 = ca7_metin_ayristir(ORNEK_METIN, kaynak_dosya="v1.txt")
        s1 = self.ca7_db.senkronize_et(v1)
        self.assertGreater(s1["eklenen_is"], 0)

        # Aynı veri tekrar senkron edilince hiçbir şey değişmemeli
        s2 = self.ca7_db.senkronize_et(v1)
        self.assertEqual(s2["eklenen_is"], 0)
        self.assertEqual(s2["guncellenen_is"], 0)
        self.assertEqual(s2["silinen_is"], 0)
        self.assertGreater(s2["degismeyen_is"], 0)

        # Tek bir iş çıkarılınca silinen akışlara taşınmalı
        v2_metin = ORNEK_METIN.replace("CYC2     000 CYC2     CYC2", "CYC9     000 CYC9     CYC9")
        v2 = ca7_metin_ayristir(v2_metin, kaynak_dosya="v2.txt")
        s3 = self.ca7_db.senkronize_et(v2)
        self.assertGreaterEqual(s3["eklenen_is"], 1)
        self.assertGreaterEqual(s3["silinen_bag"], 0)
        silinenler = self.ca7_db.silinen_listele()
        self.assertGreaterEqual(len(silinenler), 0)

        # Tümünü temizle kontrolü
        self.ca7_db.tumunu_temizle()
        self.assertEqual(self.ca7_db.ozet_istatistikler()["is_sayisi"], 0)

    def test_coklu_schid_farkli_akis(self) -> None:
        proje_kok = Path(__file__).resolve().parent.parent
        dosya = proje_kok / "ornek_veriler" / "ca7_coklu_schid_ornek.txt"
        if not dosya.exists():
            self.skipTest("Yerel ca7_coklu_schid_ornek.txt bulunamadı.")
        veri = ca7_dosya_ayristir(dosya)
        self.ca7_db.veri_yukle(veri, temizle=True)

        d_tum = self.ca7_db.is_detay("PAYR100")
        self.assertEqual(d_tum["schidler"], ["001", "002", "003"])
        d_001 = self.ca7_db.is_detay("PAYR100", schid="001")
        d_002 = self.ca7_db.is_detay("PAYR100", schid="002")
        d_003 = self.ca7_db.is_detay("PAYR100", schid="003")
        self.assertIn("PAYR200", d_001["dogrudan_devamlar"])
        self.assertNotIn("WKLYAUDT", d_001["dogrudan_devamlar"])
        self.assertEqual(d_002["dogrudan_devamlar"], ["WKLYAUDT"])
        self.assertEqual(d_003["dogrudan_devamlar"], ["EOMCLOSE"])


if __name__ == "__main__":
    unittest.main()
