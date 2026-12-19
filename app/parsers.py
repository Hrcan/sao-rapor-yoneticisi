"""DB2 .TXT ve Excel (.xlsx) veri ayrıştırma modülü."""

from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

_DB2_SATIR_DESENI = re.compile(r"^\s*\d+_\s*!(.+)!\s*$")
_IZINLI_UZANTILAR = {".txt", ".xlsx", ".csv"}
_MAKS_DOSYA_BAYT = 25 * 1024 * 1024  # 25 MB
_MAKS_SATIR_SAYISI = 100_000
_MAKS_SAYI_DEGERI = 10_000_000


def _dosya_guvenlik_kontrolu(dosya_yolu: Path) -> None:
    """Dosyanın varlığı, türü, uzantısı ve boyutunu doğrular."""
    if dosya_yolu.is_symlink():
        raise ValueError("Sembolik bağlantılar güvenlik nedeniyle kabul edilmiyor.")
    if not dosya_yolu.exists() or not dosya_yolu.is_file():
        raise ValueError(f"Geçerli bir dosya bulunamadı: {dosya_yolu.name}")
    if dosya_yolu.suffix.lower() not in _IZINLI_UZANTILAR:
        raise ValueError(
            f"Desteklenmeyen dosya uzantısı ({dosya_yolu.suffix}). "
            "Yalnızca .txt, .xlsx ve .csv kabul edilir."
        )
    if dosya_yolu.stat().st_size > _MAKS_DOSYA_BAYT:
        raise ValueError("Dosya boyutu 25 MB güvenlik sınırını aşıyor.")


def _metin_oku(dosya_yolu: Path) -> str:
    """Farklı karakter kodlamalarını deneyerek metin dosyasını okur."""
    _dosya_guvenlik_kontrolu(dosya_yolu)
    for kodlama in ("utf-8-sig", "cp1254", "latin-1"):
        try:
            return dosya_yolu.read_text(encoding=kodlama)
        except UnicodeDecodeError:
            continue
    return dosya_yolu.read_text(encoding="utf-8", errors="replace")


def _baslik_normallestir(deger: Any) -> str:
    """Excel/CSV sütun başlıklarını karşılaştırma için sadeleştirir."""
    if deger is None:
        return ""
    metin = str(deger).strip().lower()
    ceviri = str.maketrans("ıİşŞğĞüÜöÖçÇ", "iissgguuoocc")
    metin = metin.translate(ceviri)
    return re.sub(r"[^a-z0-9]+", "_", metin).strip("_")


def _tam_sayi(deger: Any, varsayilan: int = 0) -> int:
    if deger is None:
        return varsayilan
    if isinstance(deger, (int, float)):
        sonuc = int(deger)
    else:
        metin = str(deger).strip().replace(".", "").replace(",", "")
        if not metin:
            return varsayilan
        sonuc = int(metin)
    if sonuc < 0 or sonuc > _MAKS_SAYI_DEGERI:
        raise ValueError(f"Sayısal değer geçerli aralığın dışında: {sonuc}")
    return sonuc


def _tarih_str(deger: Any) -> str:
    if deger is None:
        return ""
    if hasattr(deger, "strftime"):
        return deger.strftime("%Y-%m-%d")
    return str(deger).strip()


def _db2_satirlarini_ayristir(metin: str) -> list[list[str]]:
    """DB2 SPUFI çıktısındaki `!` ayırıcılı veri satırlarını döndürür."""
    sonuc: list[list[str]] = []
    for satir in metin.splitlines():
        eslesme = _DB2_SATIR_DESENI.match(satir)
        if not eslesme:
            continue
        parcalar = [p.strip() for p in eslesme.group(1).split("!")]
        sonuc.append(parcalar)
    return sonuc


def hatali_txt_ayristir(dosya_yolu: Path | str) -> list[dict[str, Any]]:
    """AYLIK_HATALI_CALISAN_PROD.TXT biçimindeki dosyayı ayrıştırır."""
    yol = Path(dosya_yolu)
    satirlar = _db2_satirlarini_ayristir(_metin_oku(yol))
    kayitlar: list[dict[str, Any]] = []
    for hucreler in satirlar:
        if len(hucreler) < 4:
            continue
        kayitlar.append(
            {
                "jcl_adi": hucreler[0].upper(),
                "hata_sayi": _tam_sayi(hucreler[1]),
                "son_hata_trh": hucreler[2],
                "hata_sayi_yillik": _tam_sayi(hucreler[3]),
            }
        )
    if not kayitlar:
        raise ValueError("Dosyada geçerli 'Hatalı Çalışan İşler' DB2 satırı bulunamadı.")
    return kayitlar


def uzun_txt_ayristir(dosya_yolu: Path | str) -> list[dict[str, Any]]:
    """AYLIK_UZUN_CALISAN_GUNICI/TUM_GUN.TXT biçimindeki dosyayı ayrıştırır."""
    yol = Path(dosya_yolu)
    satirlar = _db2_satirlarini_ayristir(_metin_oku(yol))
    kayitlar: list[dict[str, Any]] = []
    for hucreler in satirlar:
        if len(hucreler) < 3:
            continue
        kayitlar.append(
            {
                "jcl_adi": hucreler[0].upper(),
                "calisma_sayisi": _tam_sayi(hucreler[1]),
                "sure_dakika": _tam_sayi(hucreler[2]),
            }
        )
    if not kayitlar:
        raise ValueError("Dosyada geçerli 'Uzun Süren İşler' DB2 satırı bulunamadı.")
    return kayitlar


def _excel_tablo_oku(dosya_yolu: Path) -> tuple[list[str], list[list[Any]]]:
    _dosya_guvenlik_kontrolu(dosya_yolu)
    wb = load_workbook(dosya_yolu, data_only=True, read_only=True)
    try:
        ws = wb.active
        bos_olmayan: list[list[Any]] = []
        for s in ws.iter_rows(values_only=True):
            if any(h is not None and str(h).strip() for h in s):
                bos_olmayan.append(list(s))
                if len(bos_olmayan) > _MAKS_SATIR_SAYISI + 1:
                    raise ValueError(
                        f"Excel dosyası {_MAKS_SATIR_SAYISI} satır güvenlik sınırını aşıyor."
                    )
    finally:
        wb.close()
    if not bos_olmayan:
        raise ValueError("Excel dosyası boş görünüyor.")
    basliklar = [_baslik_normallestir(h) for h in bos_olmayan[0]]
    return basliklar, bos_olmayan[1:]


def _sutun_bul(basliklar: list[str], adaylar: tuple[str, ...]) -> int | None:
    for aday in adaylar:
        for idx, baslik in enumerate(basliklar):
            if aday in baslik:
                return idx
    return None


def _varsayilan_kategori(ekip_adi: str) -> str:
    sade = _metin_sadelestir(ekip_adi)
    if any(k in sade for k in ("anasistemler", "ana sistemler", "guvenligi", "networking", "aydb")):
        return "Ana Sistemler"
    return "Yazılım"


def hatali_excel_ayristir(dosya_yolu: Path | str) -> list[dict[str, Any]]:
    """Excel dosyasından hatalı işler rapor verisini (varsa ekip bilgisiyle) okur."""
    basliklar, satirlar = _excel_tablo_oku(Path(dosya_yolu))
    idx_jcl = _sutun_bul(basliklar, ("jobname", "jcl_adi", "jcl"))
    idx_hata = _sutun_bul(basliklar, ("hata_sayi", "hatali_calisma_sayisi", "hata"))
    idx_trh = _sutun_bul(basliklar, ("son_hata_trh", "son_hatali", "tarih"))
    idx_yil = _sutun_bul(basliklar, ("yillik", "yil_toplam", "hata_sayi_yillik"))
    idx_ekip = _sutun_bul(basliklar, ("sorumlu_ekip", "ekip_adi", "ekip"))
    idx_kat = _sutun_bul(basliklar, ("kategori", "grup"))

    if idx_jcl is None or idx_hata is None:
        raise ValueError(
            "Excel'de en az 'JCL Adı' ve 'Hata Sayısı' sütunları bulunmalıdır."
        )

    kayitlar: list[dict[str, Any]] = []
    for satir in satirlar:
        jcl_ham = satir[idx_jcl] if idx_jcl < len(satir) else None
        if not jcl_ham or not str(jcl_ham).strip():
            continue
        ekip = (
            str(satir[idx_ekip]).strip()
            if idx_ekip is not None and idx_ekip < len(satir) and satir[idx_ekip] is not None
            else ""
        )
        kat = (
            str(satir[idx_kat]).strip()
            if idx_kat is not None and idx_kat < len(satir) and satir[idx_kat] is not None
            else (_varsayilan_kategori(ekip) if ekip else "")
        )
        kayitlar.append(
            {
                "jcl_adi": str(jcl_ham).strip().upper(),
                "hata_sayi": _tam_sayi(satir[idx_hata] if idx_hata < len(satir) else 0),
                "son_hata_trh": _tarih_str(satir[idx_trh]) if idx_trh is not None and idx_trh < len(satir) else "",
                "hata_sayi_yillik": _tam_sayi(satir[idx_yil]) if idx_yil is not None and idx_yil < len(satir) else 0,
                "ekip_adi": ekip,
                "kategori": kat,
            }
        )
    if not kayitlar:
        raise ValueError("Excel dosyasında aktarılabilir kayıt bulunamadı.")
    return kayitlar


def uzun_excel_ayristir(dosya_yolu: Path | str) -> list[dict[str, Any]]:
    """Excel dosyasından uzun süren işler rapor verisini (varsa ekip bilgisiyle) okur."""
    basliklar, satirlar = _excel_tablo_oku(Path(dosya_yolu))
    idx_jcl = _sutun_bul(basliklar, ("jobname", "jcl_adi", "jcl"))
    idx_adet = _sutun_bul(basliklar, ("calisma_sayisi", "adet", "sayi"))
    idx_sure = _sutun_bul(basliklar, ("sure_dakika", "dakika", "sure"))
    idx_ekip = _sutun_bul(basliklar, ("sorumlu_ekip", "ekip_adi", "ekip"))
    idx_kat = _sutun_bul(basliklar, ("kategori", "grup"))

    if idx_jcl is None or idx_sure is None:
        raise ValueError(
            "Excel'de en az 'JCL Adı' ve 'Süre (Dakika)' sütunları bulunmalıdır."
        )

    kayitlar: list[dict[str, Any]] = []
    for satir in satirlar:
        jcl_ham = satir[idx_jcl] if idx_jcl < len(satir) else None
        if not jcl_ham or not str(jcl_ham).strip():
            continue
        ekip = (
            str(satir[idx_ekip]).strip()
            if idx_ekip is not None and idx_ekip < len(satir) and satir[idx_ekip] is not None
            else ""
        )
        kat = (
            str(satir[idx_kat]).strip()
            if idx_kat is not None and idx_kat < len(satir) and satir[idx_kat] is not None
            else (_varsayilan_kategori(ekip) if ekip else "")
        )
        kayitlar.append(
            {
                "jcl_adi": str(jcl_ham).strip().upper(),
                "calisma_sayisi": _tam_sayi(satir[idx_adet]) if idx_adet is not None and idx_adet < len(satir) else 0,
                "sure_dakika": _tam_sayi(satir[idx_sure] if idx_sure < len(satir) else 0),
                "ekip_adi": ekip,
                "kategori": kat,
            }
        )
    if not kayitlar:
        raise ValueError("Excel dosyasında aktarılabilir kayıt bulunamadı.")
    return kayitlar


def rapor_dosyasi_ayristir(dosya_yolu: Path | str, rapor_turu: str) -> list[dict[str, Any]]:
    """Dosya uzantısına ve rapor türüne göre uygun ayrıştırıcıyı çağırır."""
    yol = Path(dosya_yolu)
    uzanti = yol.suffix.lower()
    if rapor_turu == "HATALI_PROD":
        if uzanti in (".xlsx", ".xlsm"):
            return hatali_excel_ayristir(yol)
        return hatali_txt_ayristir(yol)
    if rapor_turu in ("UZUN_GUNICI", "UZUN_TUM_GUN"):
        if uzanti in (".xlsx", ".xlsm"):
            return uzun_excel_ayristir(yol)
        return uzun_txt_ayristir(yol)
    raise ValueError(f"Desteklenmeyen rapor türü: {rapor_turu}")


def _metin_sadelestir(deger: str) -> str:
    ceviri = str.maketrans("ıİşŞğĞüÜöÖçÇ", "iissgguuoocc")
    return re.sub(r"[^a-z0-9]+", " ", deger.translate(ceviri).lower()).strip()


_AY_ADLARI_TR = {
    "ocak": 1, "subat": 2, "mart": 3, "nisan": 4,
    "mayis": 5, "haziran": 6, "temmuz": 7, "agustos": 8,
    "eylul": 9, "ekim": 10, "kasim": 11, "aralik": 12,
}


def _dosya_adindan_donem_bul(dosya_adi: str) -> str | None:
    sade = _metin_sadelestir(dosya_adi)
    # Örn: 2026 11 veya 202611
    es = re.search(r"\b(20\d{2})\s?(0[1-9]|1[0-2])\b", sade)
    if es:
        return f"{es.group(1)}-{es.group(2)}"
    # Örn: kasim 2026
    for ay_adi, ay_no in _AY_ADLARI_TR.items():
        es_ay = re.search(rf"\b{ay_adi}\s+(20\d{{2}})\b", sade)
        if es_ay:
            return f"{es_ay.group(1)}-{ay_no:02d}"
    return None


def _icerikten_tur_algila_txt(metin: str) -> str | None:
    ust = metin.upper()
    if "HATA_SAYI" in ust or "INCDT" in ust or "SON_HATA_TRH" in ust:
        return "HATALI_PROD"
    if "DAYOFWEEK" in ust or ("START_TIME" in ust and "END_TIME" in ust):
        return "UZUN_GUNICI"
    if "ELAPSED_TIME" in ust or "SURE_DAKIKA" in ust:
        return "UZUN_TUM_GUN"
    satirlar = _db2_satirlarini_ayristir(metin)
    if satirlar:
        if len(satirlar[0]) >= 4:
            return "HATALI_PROD"
        if len(satirlar[0]) == 3:
            return "UZUN_TUM_GUN"
    return None


def _icerikten_tur_algila_excel(basliklar: list[str], dosya_sade: str) -> str | None:
    birlesik = " ".join(basliklar)
    if any(k in birlesik for k in ("hata_sayi", "hatali", "son_hata", "yillik")):
        return "HATALI_PROD"
    if any(k in birlesik for k in ("mesai", "gunici", "gun_ici")):
        return "UZUN_GUNICI"
    if any(k in birlesik for k in ("tum_gun", "tumgun")):
        return "UZUN_TUM_GUN"
    if any(k in birlesik for k in ("sure_dakika", "calisma_sayisi", "dakika")):
        if any(k in dosya_sade for k in ("gunici", "gun ici", "mesai")):
            return "UZUN_GUNICI"
        return "UZUN_TUM_GUN"
    return None


def _dosya_adindan_tur_algila(dosya_adi: str) -> str | None:
    sade = _metin_sadelestir(dosya_adi)
    if any(k in sade for k in ("hatali", "abend", "error", "hata")):
        return "HATALI_PROD"
    if any(k in sade for k in ("gunici", "gun ici", "mesai", "workhour")):
        return "UZUN_GUNICI"
    if any(k in sade for k in ("tum gun", "tumgun", "allday", "all day")):
        return "UZUN_TUM_GUN"
    return None


def rapor_dosyasi_analiz_et(
    dosya_yolu: Path | str,
    varsayilan_donem: str,
) -> dict[str, Any]:
    """
    Dosya adını ve içeriğini inceleyerek rapor türünü, dönemini ve kayıtlarını otomatik algılar.
    Dönüş: {yol, dosya_adi, rapor_turu, algilama_kaynagi, donem, kayitlar, hata}
    """
    yol = Path(dosya_yolu)
    sonuc: dict[str, Any] = {
        "yol": yol,
        "dosya_adi": yol.name,
        "rapor_turu": None,
        "algilama_kaynagi": "",
        "donem": _dosya_adindan_donem_bul(yol.name) or varsayilan_donem,
        "kayitlar": [],
        "hata": "",
    }
    try:
        uzanti = yol.suffix.lower()
        tur_ad = _dosya_adindan_tur_algila(yol.name)
        tur_icerik: str | None = None

        if uzanti in (".xlsx", ".xlsm"):
            basliklar, _ = _excel_tablo_oku(yol)
            tur_icerik = _icerikten_tur_algila_excel(basliklar, _metin_sadelestir(yol.name))
        else:
            metin = _metin_oku(yol)
            tur_icerik = _icerikten_tur_algila_txt(metin)

        if tur_icerik and tur_ad and tur_icerik == tur_ad:
            sonuc["rapor_turu"] = tur_icerik
            sonuc["algilama_kaynagi"] = "Dosya Adı + İçerik"
        elif tur_icerik:
            sonuc["rapor_turu"] = tur_icerik
            sonuc["algilama_kaynagi"] = "İçerik"
        elif tur_ad:
            sonuc["rapor_turu"] = tur_ad
            sonuc["algilama_kaynagi"] = "Dosya Adı"
        else:
            if "envanter" in _metin_sadelestir(yol.name):
                sonuc["hata"] = "Bu bir envanter dosyasıdır; 'Envanter ve Ekipler → İçe Aktar' bölümünden yükleyin."
            else:
                sonuc["hata"] = "Rapor türü dosya adından veya içerikten otomatik algılanamadı."
            return sonuc

        kayitlar = rapor_dosyasi_ayristir(yol, sonuc["rapor_turu"])
        sonuc["kayitlar"] = kayitlar

        # Hatalı işlerde SON_HATA_TRH alanından dönem öner
        if sonuc["rapor_turu"] == "HATALI_PROD":
            aylar = [
                k["son_hata_trh"][:7]
                for k in kayitlar
                if len(str(k.get("son_hata_trh", ""))) >= 7
                and re.match(r"^\d{4}-\d{2}$", str(k["son_hata_trh"])[:7])
            ]
            if aylar:
                sonuc["donem"] = Counter(aylar).most_common(1)[0][0]
    except Exception as hata:
        sonuc["hata"] = str(hata)
    return sonuc


def envanter_dosyasi_ayristir(dosya_yolu: Path | str) -> list[dict[str, str]]:
    """Excel (.xlsx) veya metin (.txt/.csv) envanter dosyasını ayrıştırır."""
    yol = Path(dosya_yolu)
    uzanti = yol.suffix.lower()
    if uzanti in (".xlsx", ".xlsm"):
        basliklar, satirlar = _excel_tablo_oku(yol)
    else:
        metin = _metin_oku(yol)
        satir_listesi = [s for s in metin.splitlines() if s.strip()]
        if not satir_listesi:
            raise ValueError("Envanter dosyası boş görünüyor.")
        ilk = satir_listesi[0]
        ayirici = ";" if ";" in ilk else ("\t" if "\t" in ilk else ("!" if "!" in ilk else ","))
        okuyucu = list(csv.reader(satir_listesi, delimiter=ayirici))
        basliklar = [_baslik_normallestir(h) for h in okuyucu[0]]
        satirlar = okuyucu[1:]

    idx_jcl = _sutun_bul(basliklar, ("jcl_adi", "jobname", "jcl"))
    idx_ekip = _sutun_bul(basliklar, ("sorumlu_ekip", "ekip_adi", "ekip"))
    idx_kat = _sutun_bul(basliklar, ("kategori", "grup", "tur"))
    idx_acik = _sutun_bul(basliklar, ("aciklama", "not"))

    # Başlık yoksa konumsal varsay: 0=JCL, 1=Ekip, 2=Kategori, 3=Açıklama
    if idx_jcl is None and idx_ekip is None and len(basliklar) >= 2:
        satirlar = [basliklar] + satirlar
        idx_jcl, idx_ekip = 0, 1
        idx_kat = 2 if len(basliklar) >= 3 else None
        idx_acik = 3 if len(basliklar) >= 4 else None

    if idx_jcl is None:
        raise ValueError("Envanter dosyasında 'JCL Adı' sütunu bulunamadı.")

    kayitlar: list[dict[str, str]] = []
    for satir in satirlar:
        jcl = str(satir[idx_jcl]).strip().upper() if idx_jcl < len(satir) and satir[idx_jcl] is not None else ""
        if not jcl:
            continue
        ekip = str(satir[idx_ekip]).strip() if idx_ekip is not None and idx_ekip < len(satir) and satir[idx_ekip] is not None else ""
        kat = str(satir[idx_kat]).strip() if idx_kat is not None and idx_kat < len(satir) and satir[idx_kat] is not None else "Yazılım"
        acik = str(satir[idx_acik]).strip() if idx_acik is not None and idx_acik < len(satir) and satir[idx_acik] is not None else ""
        kayitlar.append(
            {
                "jcl_adi": jcl,
                "ekip_adi": ekip,
                "kategori": kat or "Yazılım",
                "aciklama": acik,
            }
        )
    if not kayitlar:
        raise ValueError("Envanter dosyasında geçerli kayıt bulunamadı.")
    return kayitlar
