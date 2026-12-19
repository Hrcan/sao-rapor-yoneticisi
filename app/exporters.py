"""SAO formatında biçimlendirilmiş Excel (.xlsx) rapor üretici modülü."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

AYLAR_TR = {
    1: "OCAK",
    2: "ŞUBAT",
    3: "MART",
    4: "NİSAN",
    5: "MAYIS",
    6: "HAZİRAN",
    7: "TEMMUZ",
    8: "AĞUSTOS",
    9: "EYLÜL",
    10: "EKİM",
    11: "KASIM",
    12: "ARALIK",
}

_BASLIK_DOLGU = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
_ALT_SATIR_DOLGU = PatternFill(start_color="F3F4F6", end_color="F3F4F6", fill_type="solid")
_TOPLAM_DOLGU = PatternFill(start_color="E5E7EB", end_color="E5E7EB", fill_type="solid")
_BASLIK_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
_NORMAL_FONT = Font(name="Calibri", size=10, color="111827")
_KALIN_FONT = Font(name="Calibri", size=10, bold=True, color="111827")
_INCE_KENAR = Side(border_style="thin", color="CBD5E1")
_KENARLIK = Border(left=_INCE_KENAR, right=_INCE_KENAR, top=_INCE_KENAR, bottom=_INCE_KENAR)
_ORTA = Alignment(horizontal="center", vertical="center", wrap_text=True)
_SOL = Alignment(horizontal="left", vertical="center")
_SAG = Alignment(horizontal="right", vertical="center")


def donem_etiketi(donem: str) -> str:
    """'2026-11' biçimindeki dönemi 'KASIM 2026' olarak döndürür."""
    parcalar = donem.split("-")
    if len(parcalar) == 2 and parcalar[0].isdigit() and parcalar[1].isdigit():
        yil = parcalar[0]
        ay = int(parcalar[1])
        if ay in AYLAR_TR:
            return f"{AYLAR_TR[ay]} {yil}"
    return donem


_FORMUL_BASLANGICLARI = ("=", "+", "-", "@", "\t", "\r")


def _excel_guvenli_deger(deger: Any) -> Any:
    """Excel/CSV formül enjeksiyonunu önlemek için riskli metin öneklerini etkisizleştirir."""
    if isinstance(deger, str) and deger.startswith(_FORMUL_BASLANGICLARI):
        return "'" + deger
    return deger


def _sutun_genislikleri_ayarla(ws, genislikler: dict[int, float]) -> None:
    for col_idx, genislik in genislikler.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = genislik


def _ozet_tablo_yaz(
    ws,
    baslangic_sutun: int,
    deger_baslik: str,
    ekipler: list[str],
    ekip_sutun_harfi: str,
    son_veri_satiri: int,
) -> None:
    """Ana tablonun sağ tarafına COUNTIF formüllü ekip özet tablosu ekler."""
    c_ekip = baslangic_sutun
    c_sayi = baslangic_sutun + 1

    h1 = ws.cell(row=1, column=c_ekip, value="Ekip Adı")
    h2 = ws.cell(row=1, column=c_sayi, value=deger_baslik)
    for cell in (h1, h2):
        cell.fill = _BASLIK_DOLGU
        cell.font = _BASLIK_FONT
        cell.alignment = _ORTA
        cell.border = _KENARLIK

    aktif_ekipler = sorted(set(ekipler))
    if not aktif_ekipler:
        aktif_ekipler = ["Veri Yok"]

    for i, ekip in enumerate(aktif_ekipler, start=2):
        ce = ws.cell(row=i, column=c_ekip, value=_excel_guvenli_deger(ekip))
        if ekip == "Veri Yok" or son_veri_satiri < 2:
            cs = ws.cell(row=i, column=c_sayi, value=0)
        else:
            aralik = f"${ekip_sutun_harfi}$2:${ekip_sutun_harfi}${son_veri_satiri}"
            ekip_hucre = f"{get_column_letter(c_ekip)}{i}"
            cs = ws.cell(row=i, column=c_sayi, value=f"=COUNTIF({aralik},{ekip_hucre})")
        ce.font = _NORMAL_FONT
        cs.font = _NORMAL_FONT
        ce.alignment = _SOL
        cs.alignment = _ORTA
        ce.border = _KENARLIK
        cs.border = _KENARLIK
        if i % 2 == 1:
            ce.fill = _ALT_SATIR_DOLGU
            cs.fill = _ALT_SATIR_DOLGU

    toplam_satir = len(aktif_ekipler) + 2
    ct = ws.cell(row=toplam_satir, column=c_ekip, value="Toplam")
    sayi_harf = get_column_letter(c_sayi)
    cv = ws.cell(
        row=toplam_satir,
        column=c_sayi,
        value=f"=SUM({sayi_harf}2:{sayi_harf}{toplam_satir - 1})",
    )
    for cell, hiza in ((ct, _SOL), (cv, _ORTA)):
        cell.fill = _TOPLAM_DOLGU
        cell.font = _KALIN_FONT
        cell.alignment = hiza
        cell.border = _KENARLIK


def _hatali_sekme_yaz(ws, donem: str, satirlar: list[dict[str, Any]]) -> None:
    donem_yazi = donem_etiketi(donem)
    yil = donem.split("-")[0] if "-" in donem else donem
    basliklar = [
        "Jcl Adı",
        f"Hatalı Çalışma Sayısı\n({donem_yazi})",
        "Son Hatalı Çalışma Tarihi",
        f"Hatalı Çalışma Sayısı\n({yil} Yılı Toplam)",
        "Sorumlu Ekip",
    ]
    ws.row_dimensions[1].height = 34
    for col_idx, baslik in enumerate(basliklar, start=1):
        h = ws.cell(row=1, column=col_idx, value=baslik)
        h.fill = _BASLIK_DOLGU
        h.font = _BASLIK_FONT
        h.alignment = _ORTA
        h.border = _KENARLIK

    for row_idx, kayit in enumerate(satirlar, start=2):
        degerler = [
            kayit["jcl_adi"],
            kayit["hata_sayi"],
            kayit["son_hata_trh"],
            kayit["hata_sayi_yillik"],
            kayit["ekip_adi"],
        ]
        for col_idx, deger in enumerate(degerler, start=1):
            c = ws.cell(row=row_idx, column=col_idx, value=_excel_guvenli_deger(deger))
            c.font = _NORMAL_FONT
            c.border = _KENARLIK
            c.alignment = _ORTA if col_idx in (2, 3, 4) else _SOL
            if row_idx % 2 == 1:
                c.fill = _ALT_SATIR_DOLGU

    son_satir = max(len(satirlar) + 1, 2)
    ws.auto_filter.ref = f"A1:E{son_satir}"
    ws.freeze_panes = "A2"

    sayim = Counter(k["ekip_adi"] for k in satirlar)
    _ozet_tablo_yaz(
        ws=ws,
        baslangic_sutun=7,
        deger_baslik="Hatalı Jcl",
        ekipler=list(sayim.keys()),
        ekip_sutun_harfi="E",
        son_veri_satiri=len(satirlar) + 1,
    )
    _sutun_genislikleri_ayarla(
        ws,
        {1: 16, 2: 20, 3: 18, 4: 20, 5: 22, 6: 4, 7: 22, 8: 12},
    )


def _uzun_sekme_yaz(ws, prefix: str, satirlar: list[dict[str, Any]]) -> None:
    basliklar = [
        "Jcl Adı",
        f"{prefix} Toplam Çalışma\nSayısı (Adet)",
        f"{prefix} Toplam Çalışma\nSüresi (Dakika)",
        "Sorumlu Ekip",
    ]
    ws.row_dimensions[1].height = 34
    for col_idx, baslik in enumerate(basliklar, start=1):
        h = ws.cell(row=1, column=col_idx, value=baslik)
        h.fill = _BASLIK_DOLGU
        h.font = _BASLIK_FONT
        h.alignment = _ORTA
        h.border = _KENARLIK

    for row_idx, kayit in enumerate(satirlar, start=2):
        degerler = [
            kayit["jcl_adi"],
            kayit["calisma_sayisi"],
            kayit["sure_dakika"],
            kayit["ekip_adi"],
        ]
        for col_idx, deger in enumerate(degerler, start=1):
            c = ws.cell(row=row_idx, column=col_idx, value=_excel_guvenli_deger(deger))
            c.font = _NORMAL_FONT
            c.border = _KENARLIK
            c.alignment = _SAG if col_idx in (2, 3) else _SOL
            if row_idx % 2 == 1:
                c.fill = _ALT_SATIR_DOLGU

    son_satir = max(len(satirlar) + 1, 2)
    ws.auto_filter.ref = f"A1:D{son_satir}"
    ws.freeze_panes = "A2"

    sayim = Counter(k["ekip_adi"] for k in satirlar)
    _ozet_tablo_yaz(
        ws=ws,
        baslangic_sutun=6,
        deger_baslik="Jcl",
        ekipler=list(sayim.keys()),
        ekip_sutun_harfi="D",
        son_veri_satiri=len(satirlar) + 1,
    )
    _sutun_genislikleri_ayarla(
        ws,
        {1: 16, 2: 24, 3: 24, 4: 22, 5: 4, 6: 22, 7: 10},
    )


def hatali_rapor_excel_olustur(
    hedef_yol: Path | str,
    donem: str,
    tum_satirlar: list[dict[str, Any]],
) -> Path:
    """Hatalı Biten İşler raporunu SAO şablonuna göre çok sekmeli Excel olarak kaydeder."""
    wb = Workbook()
    yazilim = [s for s in tum_satirlar if s["kategori"] == "Yazılım"]
    aydb = [s for s in tum_satirlar if s["kategori"] in ("Ana Sistemler", "AYDB")]
    diger = [s for s in tum_satirlar if s["kategori"] not in ("Yazılım", "Ana Sistemler", "AYDB")]

    ws_yaz = wb.active
    ws_yaz.title = "Hatalı İşler Yazılım PROD"
    _hatali_sekme_yaz(ws_yaz, donem, yazilim)

    ws_aydb = wb.create_sheet("Hatalı İşler AYDB PROD")
    _hatali_sekme_yaz(ws_aydb, donem, aydb)

    if diger:
        ws_diger = wb.create_sheet("Diğer ve Eşleşmemiş")
        _hatali_sekme_yaz(ws_diger, donem, diger)

    yol = Path(hedef_yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    wb.save(yol)
    return yol


def uzun_rapor_excel_olustur(
    hedef_yol: Path | str,
    gunici_satirlar: list[dict[str, Any]],
    tum_gun_satirlar: list[dict[str, Any]],
) -> Path:
    """Uzun Süren İşler raporunu SAO şablonuna göre çok sekmeli Excel olarak kaydeder."""
    wb = Workbook()
    ws_mesai = wb.active
    ws_mesai.title = "Mesai Saatleri"
    _uzun_sekme_yaz(ws_mesai, "Mesai Saatlerinde", gunici_satirlar)

    tg_yazilim = [s for s in tum_gun_satirlar if s["kategori"] == "Yazılım"]
    tg_anasistem = [s for s in tum_gun_satirlar if s["kategori"] in ("Ana Sistemler", "AYDB")]
    tg_diger = [s for s in tum_gun_satirlar if s["kategori"] not in ("Yazılım", "Ana Sistemler", "AYDB")]

    ws_tg_yaz = wb.create_sheet("Tüm Gün Yazılım")
    _uzun_sekme_yaz(ws_tg_yaz, "Tüm Gün", tg_yazilim)

    ws_tg_ana = wb.create_sheet("Tüm Gün AnaSistemler")
    _uzun_sekme_yaz(ws_tg_ana, "Tüm Gün", tg_anasistem)

    if tg_diger:
        ws_diger = wb.create_sheet("Tüm Gün Diğer-Eşleşmemiş")
        _uzun_sekme_yaz(ws_diger, "Tüm Gün", tg_diger)

    yol = Path(hedef_yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    wb.save(yol)
    return yol


def envanter_excel_olustur(hedef_yol: Path | str, kayitlar: list[dict[str, Any]]) -> Path:
    """JCL -> Ekip envanterini (veya boş şablonu) Excel olarak dışa aktarır."""
    wb = Workbook()
    ws = wb.active
    ws.title = "JCL Envanter"
    basliklar = ["JCL Adı", "Sorumlu Ekip", "Kategori", "Açıklama"]
    for col_idx, baslik in enumerate(basliklar, start=1):
        h = ws.cell(row=1, column=col_idx, value=baslik)
        h.fill = _BASLIK_DOLGU
        h.font = _BASLIK_FONT
        h.alignment = _ORTA
        h.border = _KENARLIK

    for row_idx, k in enumerate(kayitlar, start=2):
        degerler = [
            k.get("jcl_adi", ""),
            k.get("ekip_adi", ""),
            k.get("kategori", ""),
            k.get("aciklama", ""),
        ]
        for col_idx, deger in enumerate(degerler, start=1):
            c = ws.cell(row=row_idx, column=col_idx, value=_excel_guvenli_deger(deger))
            c.font = _NORMAL_FONT
            c.border = _KENARLIK
            c.alignment = _SOL
            if row_idx % 2 == 1:
                c.fill = _ALT_SATIR_DOLGU

    _sutun_genislikleri_ayarla(ws, {1: 18, 2: 24, 3: 18, 4: 34})
    ws.freeze_panes = "A2"
    yol = Path(hedef_yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    wb.save(yol)
    return yol


def trend_rapor_excel_olustur(
    hedef_yol: Path | str,
    filtre_ozeti: str,
    satirlar: list[dict[str, Any]],
) -> Path:
    """Seçili JCL/Ekip trend analizini biçimlendirilmiş Excel (.xlsx) olarak kaydeder."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Trend Analizi"

    ws.merge_cells("A1:C1")
    bas = ws.cell(row=1, column=1, value=_excel_guvenli_deger(f"JCL / Ekip Trend Analizi — {filtre_ozeti}"))
    bas.fill = _BASLIK_DOLGU
    bas.font = _BASLIK_FONT
    bas.alignment = _SOL
    ws.row_dimensions[1].height = 24

    basliklar = ["Dönem", "Hata Sayısı", "Çalışma Süresi (Saat)"]
    for col_idx, b in enumerate(basliklar, start=1):
        h = ws.cell(row=2, column=col_idx, value=b)
        h.fill = _BASLIK_DOLGU
        h.font = _BASLIK_FONT
        h.alignment = _ORTA
        h.border = _KENARLIK
    ws.row_dimensions[2].height = 22

    for row_idx, r in enumerate(satirlar, start=3):
        degerler = [r["donem_etiket"], r["hata_sayisi"], r["sure_saat"]]
        for col_idx, deger in enumerate(degerler, start=1):
            c = ws.cell(row=row_idx, column=col_idx, value=_excel_guvenli_deger(deger))
            c.font = _NORMAL_FONT
            c.border = _KENARLIK
            c.alignment = _SOL if col_idx == 1 else _SAG
            if row_idx % 2 == 0:
                c.fill = _ALT_SATIR_DOLGU

    son_veri = len(satirlar) + 2
    if satirlar:
        top_row = son_veri + 1
        ort_row = son_veri + 2
        for r_idx, etiket, fn in ((top_row, "Toplam", "SUM"), (ort_row, "Ortalama", "AVERAGE")):
            ce = ws.cell(row=r_idx, column=1, value=etiket)
            ch = ws.cell(row=r_idx, column=2, value=f"={fn}(B3:B{son_veri})")
            cs = ws.cell(row=r_idx, column=3, value=f"={fn}(C3:C{son_veri})")
            for c_cell, hiza in ((ce, _SOL), (ch, _SAG), (cs, _SAG)):
                c_cell.fill = _TOPLAM_DOLGU
                c_cell.font = _KALIN_FONT
                c_cell.alignment = hiza
                c_cell.border = _KENARLIK

        # Hata Sayısı ve Çalışma Süresi çizgi grafikleri
        kategoriler = Reference(ws, min_col=1, min_row=3, max_row=son_veri)

        g_hata = LineChart()
        g_hata.title = "Aylık Hata Sayısı Trendi"
        g_hata.y_axis.title = "Hata"
        g_hata.style = 10
        g_hata.height = 9
        g_hata.width = 18
        veri_h = Reference(ws, min_col=2, min_row=2, max_row=son_veri)
        g_hata.add_data(veri_h, titles_from_data=True)
        g_hata.set_categories(kategoriler)
        ws.add_chart(g_hata, "E2")

        g_sure = LineChart()
        g_sure.title = "Aylık Çalışma Süresi Trendi (Saat)"
        g_sure.y_axis.title = "Saat"
        g_sure.style = 11
        g_sure.height = 9
        g_sure.width = 18
        veri_s = Reference(ws, min_col=3, min_row=2, max_row=son_veri)
        g_sure.add_data(veri_s, titles_from_data=True)
        g_sure.set_categories(kategoriler)
        ws.add_chart(g_sure, "E20")

    _sutun_genislikleri_ayarla(ws, {1: 22, 2: 18, 3: 24})
    ws.freeze_panes = "A3"
    yol = Path(hedef_yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    wb.save(yol)
    return yol
