"""Veritabanı sabitleri ve yardımcı fonksiyonlar."""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

def _veri_koku() -> Path:
    """Veri kök klasörünü belirler (kaynak: proje, .exe: taşınabilir veya LOCALAPPDATA)."""
    if not getattr(sys, "frozen", False):
        return Path(__file__).resolve().parent.parent.parent
    exe_klasor = Path(sys.executable).resolve().parent
    if (exe_klasor / "portable.txt").exists():
        return exe_klasor
    taban = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(taban) / "SAO_Rapor_Yoneticisi"


PROJE_KOKU = _veri_koku()
VARSAYILAN_DB_YOLU = PROJE_KOKU / "data" / "sao_rapor.db"

RAPOR_TURLERI = {
    "HATALI_PROD": "Hatalı Çalışan İşler (PROD)",
    "UZUN_GUNICI": "Uzun Süren İşler (Mesai Saatleri)",
    "UZUN_TUM_GUN": "Uzun Süren İşler (Tüm Gün)",
}

VARSAYILAN_KATEGORILER = [
    "Yazılım",
    "Ana Sistemler",
    "AYDB",
    "Diğer",
]


def simdi_str() -> str:
    """Tarih-saat bilgisini ISO benzeri okunabilir biçimde döndürür."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _veri_ozeti_hesapla(rapor_turu: str, kayitlar: list[dict[str, Any]]) -> str:
    """Kayıt listesinin kanonik SHA-256 özetini hesaplar (1e1 aynı veri tespiti için)."""
    if rapor_turu == "HATALI_PROD":
        normalize = sorted(
            (
                str(k["jcl_adi"]).strip().upper(),
                int(k["hata_sayi"]),
                str(k.get("son_hata_trh", "")).strip(),
                int(k.get("hata_sayi_yillik", 0)),
            )
            for k in kayitlar
        )
    else:
        normalize = sorted(
            (
                str(k["jcl_adi"]).strip().upper(),
                int(k["calisma_sayisi"]),
                int(k["sure_dakika"]),
            )
            for k in kayitlar
        )
    ham = json.dumps(normalize, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(ham).hexdigest()

