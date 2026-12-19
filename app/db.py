"""SAO Rapor ve Envanter Yöneticisi - SQLite veritabanı katmanı."""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.veritabani.analiz import AnalizMixin
from app.veritabani.envanter import EnvanterMixin
from app.veritabani.sabitler import (
    PROJE_KOKU,
    RAPOR_TURLERI,
    VARSAYILAN_DB_YOLU,
    VARSAYILAN_KATEGORILER,
    _veri_ozeti_hesapla,
    simdi_str,
)
from app.veritabani.sistem import SistemMixin
from app.veritabani.yukleme import YuklemeMixin

__all__ = [
    "PROJE_KOKU",
    "RAPOR_TURLERI",
    "VARSAYILAN_DB_YOLU",
    "VARSAYILAN_KATEGORILER",
    "Veritabani",
    "simdi_str",
]


class Veritabani(EnvanterMixin, YuklemeMixin, AnalizMixin, SistemMixin):
    """SQLite veritabanı bağlantısı ve CRUD işlemleri."""

    def __init__(self, db_yolu: Path | str | None = None) -> None:
        self.db_yolu = Path(db_yolu) if db_yolu else VARSAYILAN_DB_YOLU
        self.db_yolu.parent.mkdir(parents=True, exist_ok=True)
        self._kilit = threading.RLock()
        self.sema_olustur()

    @contextmanager
    def _baglanti(self) -> Iterator[sqlite3.Connection]:
        with self._kilit:
            conn = sqlite3.connect(self.db_yolu, timeout=10.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA trusted_schema = OFF")
            conn.execute("PRAGMA synchronous = NORMAL")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def sema_olustur(self) -> None:
        """Gerekli tabloları ve indeksleri oluşturur."""
        with self._baglanti() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS ekipler (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ad TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    kategori TEXT NOT NULL DEFAULT 'Yazılım',
                    aktif INTEGER NOT NULL DEFAULT 1,
                    olusturma_tarihi TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS jcl_envanter (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    jcl_adi TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    ekip_id INTEGER,
                    aciklama TEXT NOT NULL DEFAULT '',
                    guncelleme_tarihi TEXT NOT NULL,
                    FOREIGN KEY (ekip_id) REFERENCES ekipler(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS rapor_donemleri (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    donem TEXT NOT NULL,
                    rapor_turu TEXT NOT NULL,
                    kaynak_dosya TEXT NOT NULL,
                    kayit_sayisi INTEGER NOT NULL DEFAULT 0,
                    veri_ozeti TEXT NOT NULL DEFAULT '',
                    yuklenme_tarihi TEXT NOT NULL,
                    UNIQUE(donem, rapor_turu)
                );

                CREATE TABLE IF NOT EXISTS hatali_isler (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    donem_id INTEGER NOT NULL,
                    jcl_adi TEXT NOT NULL,
                    hata_sayi INTEGER NOT NULL DEFAULT 0,
                    son_hata_trh TEXT NOT NULL DEFAULT '',
                    hata_sayi_yillik INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (donem_id) REFERENCES rapor_donemleri(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS uzun_isler (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    donem_id INTEGER NOT NULL,
                    jcl_adi TEXT NOT NULL,
                    calisma_sayisi INTEGER NOT NULL DEFAULT 0,
                    sure_dakika INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (donem_id) REFERENCES rapor_donemleri(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS islem_loglari (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    zaman TEXT NOT NULL,
                    seviye TEXT NOT NULL DEFAULT 'BILGI',
                    islem TEXT NOT NULL,
                    detay TEXT NOT NULL DEFAULT '',
                    kaynak TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS ayarlar (
                    anahtar TEXT PRIMARY KEY,
                    deger TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS jcl_ekip_cakismalari (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    jcl_adi TEXT NOT NULL,
                    mevcut_ekip TEXT NOT NULL,
                    yeni_ekip TEXT NOT NULL,
                    kaynak_dosya TEXT NOT NULL DEFAULT '',
                    tespit_tarihi TEXT NOT NULL,
                    UNIQUE(jcl_adi, mevcut_ekip, yeni_ekip)
                );

                CREATE INDEX IF NOT EXISTS idx_hatali_donem ON hatali_isler(donem_id);
                CREATE INDEX IF NOT EXISTS idx_hatali_jcl ON hatali_isler(jcl_adi);
                CREATE INDEX IF NOT EXISTS idx_hatali_donem_jcl ON hatali_isler(donem_id, jcl_adi);
                CREATE INDEX IF NOT EXISTS idx_uzun_donem ON uzun_isler(donem_id);
                CREATE INDEX IF NOT EXISTS idx_uzun_jcl ON uzun_isler(jcl_adi);
                CREATE INDEX IF NOT EXISTS idx_uzun_donem_jcl ON uzun_isler(donem_id, jcl_adi);
                CREATE INDEX IF NOT EXISTS idx_donem_tur_donem ON rapor_donemleri(rapor_turu, donem);
                CREATE INDEX IF NOT EXISTS idx_cakisma_jcl ON jcl_ekip_cakismalari(jcl_adi);
                CREATE INDEX IF NOT EXISTS idx_log_zaman ON islem_loglari(zaman DESC);
                """
            )
            # Eşzamanlı okuma/yazma kararlılığı için WAL modu
            conn.execute("PRAGMA journal_mode = WAL")
            # Eski DB şemaları için veri_ozeti sütun migrasyonu
            sutunlar = {
                r["name"]
                for r in conn.execute("PRAGMA table_info(rapor_donemleri)").fetchall()
            }
            if "veri_ozeti" not in sutunlar:
                conn.execute(
                    "ALTER TABLE rapor_donemleri ADD COLUMN veri_ozeti TEXT NOT NULL DEFAULT ''"
                )
            # Şema sürümünü takip et
            if conn.execute("PRAGMA user_version").fetchone()[0] < 2:
                conn.execute("PRAGMA user_version = 2")

    # ------------------------------------------------------------------
    # Ekip İşlemleri
    # ------------------------------------------------------------------
