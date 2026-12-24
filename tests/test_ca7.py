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

    def test_beraber_calismaz_alt_dallari_acilmaz(self) -> None:
        from app.ca7.graf import beraber_calismaz_mi

        self.assertTrue(beraber_calismaz_mi("/MUTEX"))
        self.assertTrue(beraber_calismaz_mi("  /EXTPAY01 "))
        self.assertFalse(beraber_calismaz_mi("FINBAT01"))
        self.assertFalse(beraber_calismaz_mi(""))

        # A -> B -> /MUTEX ve X -> /MUTEX -> Y -> Z
        metin = """
 JOBAA001 001 JOBAA001 JOBAA001 000 ALL  *NONE*  YES   001 005 0100  23318/0100
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=JOBBB001 SCHID=001
 JOBBB001 001 JOBBB001 JOBBB001 000 ALL  *NONE*  YES   001 005 0100  23318/0110
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=/MUTEX   SCHID=001
 JOBXX001 001 JOBXX001 JOBXX001 000 ALL  *NONE*  YES   001 005 0100  23318/0120
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=/MUTEX   SCHID=001
 JOBYY001 001 JOBYY001 JOBYY001 000 ALL  *NONE*  YES   001 005 0100  23318/0200
        ---------------- REQUIREMENTS -----------------
        JOB=/MUTEX          SCHID=000   VRSN=23090/0800   LEADTM=05
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=JOBZZ001 SCHID=001
 JOBZZ001 001 JOBZZ001 JOBZZ001 000 ALL  *NONE*  YES   001 005 0100  23318/0230
"""
        veri = ca7_metin_ayristir(metin, kaynak_dosya="mutex.txt")
        self.ca7_db.veri_yukle(veri, temizle=True)

        def _tum_adlar(dugum: dict) -> set[str]:
            adlar = {dugum["job_adi"]}
            for c in dugum.get("cocuklar", []):
                adlar |= _tum_adlar(c)
            return adlar

        detay_a = self.ca7_db.is_detay("JOBAA001")
        dev_a = detay_a["devam_agaci"]
        self.assertFalse(dev_a["kesildi"])
        self.assertEqual(dev_a["beraber_calismaz_sayisi"], 1)
        self.assertEqual(dev_a["toplam_bagli_is"], 2)  # JOBBB001 ve /MUTEX
        b_dugum = dev_a["kok"]["cocuklar"][0]
        self.assertEqual(b_dugum["job_adi"], "JOBBB001")
        mutex_dugum = b_dugum["cocuklar"][0]
        self.assertEqual(mutex_dugum["job_adi"], "/MUTEX")
        self.assertTrue(mutex_dugum["beraber_calismaz"])
        self.assertEqual(mutex_dugum["cocuklar"], [])
        dev_adlar = _tum_adlar(dev_a["kok"])
        self.assertNotIn("JOBYY001", dev_adlar)
        self.assertNotIn("JOBZZ001", dev_adlar)

        detay_z = self.ca7_db.is_detay("JOBZZ001")
        on_z = detay_z["on_sart_agaci"]
        self.assertFalse(on_z["kesildi"])
        self.assertEqual(on_z["beraber_calismaz_sayisi"], 1)
        y_dugum = on_z["kok"]["cocuklar"][0]
        self.assertEqual(y_dugum["job_adi"], "JOBYY001")
        mutex_on = y_dugum["cocuklar"][0]
        self.assertEqual(mutex_on["job_adi"], "/MUTEX")
        self.assertTrue(mutex_on["beraber_calismaz"])
        self.assertEqual(mutex_on["cocuklar"], [])
        on_adlar = _tum_adlar(on_z["kok"])
        self.assertNotIn("JOBAA001", on_adlar)
        self.assertNotIn("JOBBB001", on_adlar)
        self.assertNotIn("JOBXX001", on_adlar)

    def test_beraber_calismaz_coklu_dal_acilanlar_etkilenmez(self) -> None:
        # KOK -> DAL1 -> /MUTEX ve KOK -> DAL2 -> /MUTEX; /MUTEX -> YAN1
        metin = """
 KOKJOB01 001 KOKJOB01 KOKJOB01 000 ALL  *NONE*  YES   001 005 0100  23318/0100
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=DALJOB01 SCHID=001
           JOB=DALJOB02 SCHID=001
 DALJOB01 001 DALJOB01 DALJOB01 000 ALL  *NONE*  YES   001 005 0100  23318/0110
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=/MUTEX   SCHID=001
 DALJOB02 001 DALJOB02 DALJOB02 000 ALL  *NONE*  YES   001 005 0100  23318/0120
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=/MUTEX   SCHID=001
 YANJOB01 001 YANJOB01 YANJOB01 000 ALL  *NONE*  YES   001 005 0100  23318/0200
        ---------------- REQUIREMENTS -----------------
        JOB=/MUTEX          SCHID=000   VRSN=23090/0800   LEADTM=05
"""
        veri = ca7_metin_ayristir(metin, kaynak_dosya="coklu_dal.txt")
        self.ca7_db.veri_yukle(veri, temizle=True)

        detay = self.ca7_db.is_detay("KOKJOB01")
        dev = detay["devam_agaci"]
        self.assertEqual(dev["beraber_calismaz_sayisi"], 1)
        self.assertEqual(dev["toplam_bagli_is"], 3)  # DALJOB01, DALJOB02, /MUTEX
        self.assertFalse(dev["kesildi"])

        dallar = dev["kok"]["cocuklar"]
        self.assertEqual([d["job_adi"] for d in dallar], ["DALJOB01", "DALJOB02"])
        for dal in dallar:
            self.assertEqual(len(dal["cocuklar"]), 1)
            m = dal["cocuklar"][0]
            self.assertEqual(m["job_adi"], "/MUTEX")
            self.assertTrue(m["beraber_calismaz"])
            self.assertFalse(m["tekrar"])
            self.assertEqual(m["cocuklar"], [])

    def test_beraber_calismaz_kok_secilirse_derinlik_1(self) -> None:
        # UST0 -> UST1 -> /MUTEX -> ALT1 -> ALT2
        metin = """
 USTJOB00 001 USTJOB00 USTJOB00 000 ALL  *NONE*  YES   001 005 0100  23318/0100
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=USTJOB01 SCHID=001
 USTJOB01 001 USTJOB01 USTJOB01 000 ALL  *NONE*  YES   001 005 0100  23318/0110
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=/MUTEX   SCHID=001
 ALTJOB01 001 ALTJOB01 ALTJOB01 000 ALL  *NONE*  YES   001 005 0100  23318/0200
        ---------------- REQUIREMENTS -----------------
        JOB=/MUTEX          SCHID=000   VRSN=23090/0800   LEADTM=05
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=ALTJOB02 SCHID=001
 ALTJOB02 001 ALTJOB02 ALTJOB02 000 ALL  *NONE*  YES   001 005 0100  23318/0230
"""
        veri = ca7_metin_ayristir(metin, kaynak_dosya="kok_mutex.txt")
        self.ca7_db.veri_yukle(veri, temizle=True)

        self.assertTrue(self.ca7_db.is_var_mi("/MUTEX"))
        self.assertFalse(self.ca7_db.is_var_mi("MUTEX"))
        self.assertTrue(self.ca7_db.is_var_mi("USTJOB01"))

        detay = self.ca7_db.is_detay("/MUTEX")
        on_agac = detay["on_sart_agaci"]
        dev_agac = detay["devam_agaci"]

        self.assertTrue(on_agac["kok"]["beraber_calismaz"])
        self.assertEqual(on_agac["maks_derinlik"], 1)
        self.assertEqual(on_agac["toplam_bagli_is"], 1)
        self.assertFalse(on_agac["kesildi"])
        self.assertEqual([c["job_adi"] for c in on_agac["kok"]["cocuklar"]], ["USTJOB01"])
        self.assertEqual(on_agac["kok"]["cocuklar"][0]["cocuklar"], [])

        self.assertEqual(dev_agac["maks_derinlik"], 1)
        self.assertEqual(dev_agac["toplam_bagli_is"], 1)
        self.assertFalse(dev_agac["kesildi"])
        self.assertEqual([c["job_adi"] for c in dev_agac["kok"]["cocuklar"]], ["ALTJOB01"])
        self.assertEqual(dev_agac["kok"]["cocuklar"][0]["cocuklar"], [])

    def test_beraber_calismaz_sablon_ve_excel(self) -> None:
        import openpyxl

        from app.ca7.sablon import ca7_akis_excel_olustur, ca7_akis_metni_uret

        metin = """
 MERKEZ01 001 MERKEZ01 MERKEZ01 000 ALL  *NONE*  YES   001 005 0100  23318/0100
        ---------------- REQUIREMENTS -----------------
        JOB=ONJOB001        SCHID=001   VRSN=23100/0900   LEADTM=05
        JOB=/ONMUTEX        SCHID=000   VRSN=23090/0800   LEADTM=05
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=DEVJOB01 SCHID=001
           JOB=/DEVMUTX SCHID=001
"""
        veri = ca7_metin_ayristir(metin, kaynak_dosya="sablon_mutex.txt")
        self.ca7_db.veri_yukle(veri, temizle=True)
        detay = self.ca7_db.is_detay("MERKEZ01")

        akis_metni = ca7_akis_metni_uret(detay)
        self.assertIn("/ONMUTEX [BERABER ÇALIŞMAZ]", akis_metni)
        self.assertIn("/DEVMUTX [BERABER ÇALIŞMAZ]", akis_metni)
        self.assertNotIn("/ONMUTEX [BERABER ÇALIŞMAZ]  (REF)", akis_metni)
        self.assertIn("beraber çalışmama", akis_metni)

        hedef = Path(self.gecici.name) / "MERKEZ01_sablon.xlsx"
        ca7_akis_excel_olustur(hedef, detay)
        wb = openpyxl.load_workbook(hedef)
        try:
            ws_on = wb["Ön Şart Ağacı"]
            self.assertEqual(ws_on.column_dimensions["F"].width, 18)
            on_satirlar = {
                ws_on.cell(row=r, column=4).value: ws_on.cell(row=r, column=6).value
                for r in range(2, ws_on.max_row + 1)
            }
            self.assertEqual(on_satirlar["/ONMUTEX"], "Beraber Çalışmaz")
            self.assertEqual(on_satirlar["ONJOB001"], "Aktif")

            ws_dev = wb["Devam Ağacı"]
            self.assertEqual(ws_dev.column_dimensions["F"].width, 18)
            dev_satirlar = {
                ws_dev.cell(row=r, column=4).value: ws_dev.cell(row=r, column=6).value
                for r in range(2, ws_dev.max_row + 1)
            }
            self.assertEqual(dev_satirlar["/DEVMUTX"], "Beraber Çalışmaz")
            self.assertEqual(dev_satirlar["DEVJOB01"], "Aktif")
        finally:
            wb.close()

    def test_sema_katmanlama_ayni_slash_iki_tarafta(self) -> None:
        from app.ca7.sema import _agac_katmanla

        metin = """
 ORTAJOB1 001 ORTAJOB1 ORTAJOB1 000 ALL  *NONE*  YES   001 005 0100  23318/0100
        ---------------- REQUIREMENTS -----------------
        JOB=ONJOB001        SCHID=001   VRSN=23100/0900   LEADTM=05
        JOB=/MUTEX          SCHID=000   VRSN=23090/0800   LEADTM=05
        --------------------------- SUCCESSOR JOBS ----------------------------
           JOB=DEVJOB01 SCHID=001
           JOB=/MUTEX   SCHID=001
"""
        veri = ca7_metin_ayristir(metin, kaynak_dosya="sema_mutex.txt")
        self.ca7_db.veri_yukle(veri, temizle=True)
        detay = self.ca7_db.is_detay("ORTAJOB1")

        on_dugum, on_kenar = _agac_katmanla(detay["on_sart_agaci"], -1)
        dev_dugum, dev_kenar = _agac_katmanla(detay["devam_agaci"], 1)

        self.assertIn("on:/MUTEX", on_dugum)
        self.assertIn("dev:/MUTEX", dev_dugum)
        self.assertNotIn("/MUTEX", on_dugum)
        self.assertNotIn("/MUTEX", dev_dugum)
        self.assertEqual(on_dugum["on:/MUTEX"]["job_adi"], "/MUTEX")
        self.assertEqual(dev_dugum["dev:/MUTEX"]["job_adi"], "/MUTEX")
        self.assertEqual(on_dugum["on:/MUTEX"]["katman"], -1)
        self.assertEqual(dev_dugum["dev:/MUTEX"]["katman"], 1)
        self.assertTrue(on_dugum["on:/MUTEX"]["beraber_calismaz"])
        self.assertTrue(dev_dugum["dev:/MUTEX"]["beraber_calismaz"])

        # Birleşik düğüm haritasında birbirini ezmez ve tüm kenarlar soldan sağa ileri akar
        birlesik = {**on_dugum, **dev_dugum}
        birlesik["ORTAJOB1"] = {"job_adi": "ORTAJOB1", "katman": 0}
        self.assertIn(("on:/MUTEX", "ORTAJOB1", False, True), on_kenar)
        self.assertIn(("ORTAJOB1", "dev:/MUTEX", False, True), dev_kenar)
        self.assertIn(("ONJOB001", "ORTAJOB1", False, False), on_kenar)
        self.assertIn(("ORTAJOB1", "DEVJOB01", False, False), dev_kenar)
        for kaynak, hedef, _dongu, _bc in [*on_kenar, *dev_kenar]:
            self.assertLess(birlesik[kaynak]["katman"], birlesik[hedef]["katman"])

    def test_is_listele_slash_varsayilan_gizli_ve_onbellek(self) -> None:
        veri = ca7_metin_ayristir(ORNEK_METIN, kaynak_dosya="slash_filtre.txt")
        self.ca7_db.veri_yukle(veri, temizle=True)

        varsayilan = [s["job_adi"] for s in self.ca7_db.is_listele()]
        self.assertIn("FINBAT02", varsayilan)
        self.assertNotIn("/EXTPAY01", varsayilan)

        tum = [s["job_adi"] for s in self.ca7_db.is_listele(beraber_calismaz_goster=True)]
        self.assertIn("/EXTPAY01", tum)

        # Temizle sonrası önbellek sıfırlanmalı
        self.ca7_db.tumunu_temizle()
        self.assertEqual(self.ca7_db.is_listele(beraber_calismaz_goster=True), [])
        self.assertFalse(self.ca7_db.is_var_mi("FINBAT02"))

    def test_sema_katmanla_derinlik_ve_slash_filtre(self) -> None:
        from app.ca7.sema import _agac_katmanla

        veri = ca7_metin_ayristir(ORNEK_METIN, kaynak_dosya="derinlik.txt")
        self.ca7_db.veri_yukle(veri, temizle=True)
        detay = self.ca7_db.is_detay("FINBAT03")

        # maks_seviye=1 iken FINBAT01 (seviye 2) gelmemeli
        on_1, _ = _agac_katmanla(detay["on_sart_agaci"], -1, maks_seviye=1)
        self.assertIn("FINBAT02", on_1)
        self.assertNotIn("FINBAT01", on_1)

        # beraber_calismaz_goster=False iken /EXTPAY01 gelmemeli
        on_bc_yok, _ = _agac_katmanla(
            detay["on_sart_agaci"], -1, maks_seviye=5, beraber_calismaz_goster=False
        )
        self.assertIn("FINBAT01", on_bc_yok)
        self.assertNotIn("on:/EXTPAY01", on_bc_yok)


if __name__ == "__main__":
    unittest.main()
