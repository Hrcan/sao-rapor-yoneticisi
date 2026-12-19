"""Ayarlar, işlem logları, özet istatistik ve yedekleme mixin modülü."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from app.veritabani.sabitler import PROJE_KOKU, simdi_str


class SistemMixin:
    """Ayar, log, istatistik ve yedekleme işlemleri."""

    def ozet_istatistikler(self) -> dict[str, int]:
        with self._baglanti() as conn:
            return {
                "ekip_sayisi": conn.execute("SELECT COUNT(*) FROM ekipler").fetchone()[0],
                "envanter_sayisi": conn.execute("SELECT COUNT(*) FROM jcl_envanter").fetchone()[0],
                "donem_sayisi": conn.execute("SELECT COUNT(*) FROM rapor_donemleri").fetchone()[0],
                "eslesmemis_sayisi": len(self.eslesmemis_jcller()),
            }

    # ------------------------------------------------------------------
    # Ayarlar ve İşlem Logları
    # ------------------------------------------------------------------
    def ayar_getir(self, anahtar: str, varsayilan: str = "") -> str:
        with self._baglanti() as conn:
            satir = conn.execute(
                "SELECT deger FROM ayarlar WHERE anahtar = ?", (anahtar,)
            ).fetchone()
            return str(satir["deger"]) if satir else varsayilan

    def ayar_kaydet(self, anahtar: str, deger: str) -> None:
        with self._baglanti() as conn:
            conn.execute(
                """
                INSERT INTO ayarlar (anahtar, deger) VALUES (?, ?)
                ON CONFLICT(anahtar) DO UPDATE SET deger = excluded.deger
                """,
                (anahtar, str(deger)),
            )

    def log_ekle(self, islem: str, detay: str = "", seviye: str = "BILGI", kaynak: str = "") -> None:
        """İşlemi hem SQLite veritabanına hem de logs/sao_rapor.log dosyasına kaydeder."""
        zaman = simdi_str()
        seviye_temiz = seviye.strip().upper() or "BILGI"
        with self._baglanti() as conn:
            conn.execute(
                """
                INSERT INTO islem_loglari (zaman, seviye, islem, detay, kaynak)
                VALUES (?, ?, ?, ?, ?)
                """,
                (zaman, seviye_temiz, islem.strip(), detay.strip(), kaynak.strip()),
            )
        try:
            log_dosyasi = self.db_yolu.parent.parent / "logs" / "sao_rapor.log"
            log_dosyasi.parent.mkdir(parents=True, exist_ok=True)
            satir = f"[{zaman}] [{seviye_temiz}] {islem}"
            if kaynak:
                satir += f" | Kaynak: {kaynak}"
            if detay:
                satir += f" | {detay}"
            with log_dosyasi.open("a", encoding="utf-8") as f:
                f.write(satir + "\n")
        except OSError:
            pass

    def log_dosya_yolu(self) -> Path:
        return self.db_yolu.parent.parent / "logs" / "sao_rapor.log"

    def log_listele(
        self,
        arama: str = "",
        seviye: str = "Tümü",
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        kosullar = []
        parametreler: list[Any] = []
        if seviye and seviye != "Tümü":
            kosullar.append("seviye = ?")
            parametreler.append(seviye.upper())
        if arama.strip():
            desen = f"%{arama.strip()}%"
            kosullar.append("(islem LIKE ? OR detay LIKE ? OR kaynak LIKE ?)")
            parametreler.extend([desen, desen, desen])
        where_sql = f"WHERE {' AND '.join(kosullar)}" if kosullar else ""
        parametreler.append(limit)
        sorgu = f"""
            SELECT id, zaman, seviye, islem, detay, kaynak
            FROM islem_loglari
            {where_sql}
            ORDER BY id DESC
            LIMIT ?
        """
        with self._baglanti() as conn:
            return [dict(r) for r in conn.execute(sorgu, parametreler).fetchall()]

    # ------------------------------------------------------------------
    # Ekip Çakışma Takibi (Birden Fazla Ekip Bilgisi Olan JCL'ler)
    # ------------------------------------------------------------------

    def otomatik_yedek_al(self, etiket: str = "yukleme", maks_yedek: int = 15) -> Path:
        """Yükleme öncesinde yedekler/ klasörüne zaman damgalı otomatik yedek alır ve rotasyon uygular."""
        zaman = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        yedek_klasor = self.db_yolu.parent.parent / "yedekler"
        hedef = yedek_klasor / f"otomatik_{etiket}_{zaman}.db"
        alinan = self.yedek_al(hedef)
        self.yedek_rotasyonu_uygula(yedek_klasor=yedek_klasor, maks_yedek=maks_yedek)
        return alinan

    def yedek_rotasyonu_uygula(
        self,
        yedek_klasor: Path | None = None,
        maks_yedek: int = 15,
    ) -> list[Path]:
        """Yalnızca otomatik_*.db yedeklerinden en yeni maks_yedek adedini tutar."""
        klasor = yedek_klasor or (self.db_yolu.parent.parent / "yedekler")
        if not klasor.exists() or maks_yedek < 1:
            return []
        dosyalar = sorted(
            klasor.glob("otomatik_*.db"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        silinenler: list[Path] = []
        for eski in dosyalar[maks_yedek:]:
            eski.unlink(missing_ok=True)
            silinenler.append(eski)
        return silinenler

    def yedek_al(self, hedef_dosya: Path | str) -> Path:
        hedef = Path(hedef_dosya)
        hedef.parent.mkdir(parents=True, exist_ok=True)
        yedek = sqlite3.connect(hedef)
        try:
            with self._baglanti() as kaynak:
                kaynak.backup(yedek)
        finally:
            yedek.close()
        return hedef

    # ------------------------------------------------------------------
    # Veritabanı Görüntüleme ve Tam Yetkili Yönetim
    # ------------------------------------------------------------------
    @staticmethod
    def _tablo_listesi(conn: sqlite3.Connection) -> list[str]:
        """Kullanıcı tablolarını alfabetik olarak döndürür."""
        return [
            str(r[0])
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        ]

    def _gecerli_tablo_adi(self, conn: sqlite3.Connection, tablo_adi: str) -> str:
        """Tablo adının veritabanında gerçekten var olduğunu doğrular."""
        tablolar = set(self._tablo_listesi(conn))
        if tablo_adi not in tablolar:
            raise ValueError(f"Geçersiz veya bulunamayan tablo: {tablo_adi}")
        return tablo_adi

    @staticmethod
    def _tablo_sutunlari(conn: sqlite3.Connection, tablo_adi: str) -> list[str]:
        return [str(r[1]) for r in conn.execute(f'PRAGMA table_info("{tablo_adi}")').fetchall()]

    def veritabani_bilgisi(self) -> dict[str, Any]:
        """Aktif veritabanının yolu, boyutu, sürümü ve tablo satır sayılarını döndürür."""
        boyut = self.db_yolu.stat().st_size if self.db_yolu.exists() else 0
        with self._baglanti() as conn:
            user_version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            journal_mode = str(conn.execute("PRAGMA journal_mode").fetchone()[0])
            tablolar: list[dict[str, Any]] = []
            for ad in self._tablo_listesi(conn):
                sayi = int(conn.execute(f'SELECT COUNT(*) FROM "{ad}"').fetchone()[0])
                tablolar.append({"ad": ad, "satir_sayisi": sayi})
        return {
            "yol": str(self.db_yolu),
            "boyut_bayt": boyut,
            "user_version": user_version,
            "journal_mode": journal_mode,
            "sqlite_version": sqlite3.sqlite_version,
            "tablolar": tablolar,
        }

    def tablo_onizleme(
        self,
        tablo_adi: str,
        limit: int = 250,
        arama: str = "",
    ) -> dict[str, Any]:
        """Seçili tablonun sütunlarını, rowid dahil satırlarını ve toplam sayısını döndürür."""
        limit = max(1, min(int(limit), 5000))
        with self._baglanti() as conn:
            ad = self._gecerli_tablo_adi(conn, tablo_adi)
            sutunlar = self._tablo_sutunlari(conn, ad)
            secim_sutunlari = ", ".join(f'"{s}"' for s in sutunlar)
            toplam = int(conn.execute(f'SELECT COUNT(*) FROM "{ad}"').fetchone()[0])

            parametreler: list[Any] = []
            where_sql = ""
            if arama.strip() and sutunlar:
                desen = f"%{arama.strip()}%"
                kosullar = [f'CAST("{s}" AS TEXT) LIKE ?' for s in sutunlar]
                where_sql = "WHERE " + " OR ".join(kosullar)
                parametreler.extend([desen] * len(sutunlar))

            parametreler.append(limit)
            sorgu = f'SELECT rowid AS _rowid_, {secim_sutunlari} FROM "{ad}" {where_sql} ORDER BY rowid DESC LIMIT ?'
            satirlar = [dict(r) for r in conn.execute(sorgu, parametreler).fetchall()]
            return {
                "tablo": ad,
                "sutunlar": sutunlar,
                "satirlar": satirlar,
                "toplam": toplam,
            }

    def tablo_hucre_guncelle(
        self,
        tablo_adi: str,
        rowid: int,
        sutun_adi: str,
        yeni_deger: Any,
    ) -> None:
        """Seçili tablodaki tek bir hücreyi rowid üzerinden günceller."""
        with self._baglanti() as conn:
            ad = self._gecerli_tablo_adi(conn, tablo_adi)
            sutunlar = self._tablo_sutunlari(conn, ad)
            if sutun_adi not in sutunlar:
                raise ValueError(f"Geçersiz sütun: {sutun_adi}")
            conn.execute(
                f'UPDATE "{ad}" SET "{sutun_adi}" = ? WHERE rowid = ?',
                (yeni_deger, int(rowid)),
            )

    def tablo_satir_ekle(self, tablo_adi: str, degerler: dict[str, Any]) -> int:
        """Seçili tabloya yeni bir satır ekler ve oluşan rowid değerini döndürür."""
        with self._baglanti() as conn:
            ad = self._gecerli_tablo_adi(conn, tablo_adi)
            gecerli_sutunlar = set(self._tablo_sutunlari(conn, ad))
            temiz = {k: v for k, v in degerler.items() if k in gecerli_sutunlar}
            if not temiz:
                cur = conn.execute(f'INSERT INTO "{ad}" DEFAULT VALUES')
                return int(cur.lastrowid or 0)
            sutun_sql = ", ".join(f'"{k}"' for k in temiz)
            yer_sql = ", ".join("?" for _ in temiz)
            cur = conn.execute(
                f'INSERT INTO "{ad}" ({sutun_sql}) VALUES ({yer_sql})',
                list(temiz.values()),
            )
            return int(cur.lastrowid or 0)

    def tablo_satir_sil(self, tablo_adi: str, rowid: int) -> None:
        """Seçili tablodan rowid ile tek satır siler."""
        with self._baglanti() as conn:
            ad = self._gecerli_tablo_adi(conn, tablo_adi)
            conn.execute(f'DELETE FROM "{ad}" WHERE rowid = ?', (int(rowid),))

    def sql_calistir(self, sorgu: str) -> dict[str, Any]:
        """Serbest SQL sorgusunu çalıştırır (tam yetkili)."""
        temiz = sorgu.strip()
        if not temiz:
            raise ValueError("Çalıştırılacak SQL sorgusu boş.")
        ilk_kelime = temiz.split(None, 1)[0].upper()
        okuma_mi = ilk_kelime in {"SELECT", "PRAGMA", "EXPLAIN", "WITH"}
        with self._baglanti() as conn:
            cur = conn.execute(temiz)
            if okuma_mi or cur.description:
                sutunlar = [str(d[0]) for d in (cur.description or [])]
                satirlar = [list(r) for r in cur.fetchall()]
                return {
                    "tip": "sorgu",
                    "sutunlar": sutunlar,
                    "satirlar": satirlar,
                    "etkilenen": len(satirlar),
                }
            return {
                "tip": "komut",
                "sutunlar": [],
                "satirlar": [],
                "etkilenen": int(cur.rowcount if cur.rowcount is not None else 0),
            }
