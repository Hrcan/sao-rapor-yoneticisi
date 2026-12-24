"""Ekip, JCL envanteri, eşleşme ve çakışma yönetimi mixin modülü."""

from __future__ import annotations

import fnmatch
import sqlite3
from pathlib import Path
from typing import Any, Iterable

from app.veritabani.sabitler import simdi_str


class EnvanterMixin:
    """Ekip, JCL envanteri, desen atama ve çakışma işlemleri."""

    def ekip_listele(self, sadece_aktif: bool = False) -> list[dict[str, Any]]:
        sorgu = "SELECT id, ad, kategori, aktif, olusturma_tarihi FROM ekipler"
        if sadece_aktif:
            sorgu += " WHERE aktif = 1"
        sorgu += " ORDER BY kategori, ad"
        with self._baglanti() as conn:
            return [dict(r) for r in conn.execute(sorgu).fetchall()]

    def ekip_getir_veya_olustur(self, ad: str, kategori: str = "Yazılım") -> int:
        ad_temiz = ad.strip()
        if not ad_temiz:
            raise ValueError("Ekip adı boş olamaz.")
        kategori_temiz = kategori.strip() or "Yazılım"
        with self._baglanti() as conn:
            satir = conn.execute(
                "SELECT id FROM ekipler WHERE ad = ? COLLATE NOCASE", (ad_temiz,)
            ).fetchone()
            if satir:
                return int(satir["id"])
            cur = conn.execute(
                "INSERT INTO ekipler (ad, kategori, aktif, olusturma_tarihi) VALUES (?, ?, 1, ?)",
                (ad_temiz, kategori_temiz, simdi_str()),
            )
            return int(cur.lastrowid)

    def ekip_kaydet(
        self,
        ad: str,
        kategori: str,
        ekip_id: int | None = None,
        aktif: bool = True,
    ) -> int:
        ad_temiz = ad.strip()
        if not ad_temiz:
            raise ValueError("Ekip adı boş olamaz.")
        kategori_temiz = kategori.strip() or "Yazılım"
        with self._baglanti() as conn:
            if ekip_id is None:
                cur = conn.execute(
                    "INSERT INTO ekipler (ad, kategori, aktif, olusturma_tarihi) VALUES (?, ?, ?, ?)",
                    (ad_temiz, kategori_temiz, int(aktif), simdi_str()),
                )
                return int(cur.lastrowid)
            conn.execute(
                "UPDATE ekipler SET ad = ?, kategori = ?, aktif = ? WHERE id = ?",
                (ad_temiz, kategori_temiz, int(aktif), ekip_id),
            )
            return ekip_id

    def ekip_sil(self, ekip_id: int) -> None:
        with self._baglanti() as conn:
            conn.execute("DELETE FROM ekipler WHERE id = ?", (ekip_id,))

    # ------------------------------------------------------------------
    # JCL Envanter İşlemleri
    # ------------------------------------------------------------------
    def envanter_listele(
        self,
        arama: str = "",
        ekip_id: int | None = None,
        sadece_eslesmemis: bool = False,
    ) -> list[dict[str, Any]]:
        kosullar = []
        parametreler: list[Any] = []
        if arama.strip():
            desen = f"%{arama.strip()}%"
            kosullar.append("(j.jcl_adi LIKE ? OR COALESCE(e.ad, '') LIKE ? OR j.aciklama LIKE ?)")
            parametreler.extend([desen, desen, desen])
        if ekip_id is not None:
            kosullar.append("j.ekip_id = ?")
            parametreler.append(ekip_id)
        if sadece_eslesmemis:
            kosullar.append("j.ekip_id IS NULL")

        where_sql = f"WHERE {' AND '.join(kosullar)}" if kosullar else ""
        sorgu = f"""
            SELECT
                j.id,
                j.jcl_adi,
                j.ekip_id,
                COALESCE(e.ad, '') AS ekip_adi,
                COALESCE(e.kategori, '') AS kategori,
                j.aciklama,
                j.guncelleme_tarihi
            FROM jcl_envanter j
            LEFT JOIN ekipler e ON e.id = j.ekip_id
            {where_sql}
            ORDER BY j.jcl_adi
        """
        with self._baglanti() as conn:
            return [dict(r) for r in conn.execute(sorgu, parametreler).fetchall()]

    def envanter_kaydet(
        self,
        jcl_adi: str,
        ekip_id: int | None,
        aciklama: str = "",
    ) -> None:
        jcl_temiz = jcl_adi.strip().upper()
        if not jcl_temiz:
            raise ValueError("JCL adı boş olamaz.")
        with self._baglanti() as conn:
            conn.execute(
                """
                INSERT INTO jcl_envanter (jcl_adi, ekip_id, aciklama, guncelleme_tarihi)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(jcl_adi) DO UPDATE SET
                    ekip_id = excluded.ekip_id,
                    aciklama = excluded.aciklama,
                    guncelleme_tarihi = excluded.guncelleme_tarihi
                """,
                (jcl_temiz, ekip_id, aciklama.strip(), simdi_str()),
            )

    def envanter_toplu_aktar(self, kayitlar: Iterable[dict[str, str]]) -> dict[str, int]:
        """Toplu JCL -> Ekip envanter kayıtlarını ekler/günceller."""
        eklenen = 0
        guncellenen = 0
        yeni_ekip = 0
        zaman = simdi_str()

        with self._baglanti() as conn:
            mevcut_ekipler = {
                r["ad"].strip().lower(): int(r["id"])
                for r in conn.execute("SELECT id, ad FROM ekipler").fetchall()
            }
            mevcut_env = {
                str(r["jcl_adi"]).upper(): int(r["id"])
                for r in conn.execute("SELECT id, jcl_adi FROM jcl_envanter").fetchall()
            }
            guncellenecekler: list[tuple[Any, ...]] = []
            eklenecekler: dict[str, tuple[Any, ...]] = {}

            for kayit in kayitlar:
                jcl_adi = str(kayit.get("jcl_adi", "")).strip().upper()
                if not jcl_adi:
                    continue
                ekip_adi = str(kayit.get("ekip_adi", "")).strip()
                kategori = str(kayit.get("kategori", "")).strip() or "Yazılım"
                aciklama = str(kayit.get("aciklama", "")).strip()

                ekip_id: int | None = None
                if ekip_adi:
                    anahtar = ekip_adi.lower()
                    if anahtar not in mevcut_ekipler:
                        cur = conn.execute(
                            "INSERT INTO ekipler (ad, kategori, aktif, olusturma_tarihi) VALUES (?, ?, 1, ?)",
                            (ekip_adi, kategori, zaman),
                        )
                        mevcut_ekipler[anahtar] = int(cur.lastrowid)
                        yeni_ekip += 1
                    ekip_id = mevcut_ekipler[anahtar]

                mevcut_id = mevcut_env.get(jcl_adi)
                if mevcut_id is not None:
                    guncellenecekler.append((ekip_id, aciklama, zaman, mevcut_id))
                    guncellenen += 1
                else:
                    if jcl_adi not in eklenecekler:
                        eklenen += 1
                    else:
                        guncellenen += 1
                    eklenecekler[jcl_adi] = (jcl_adi, ekip_id, aciklama, zaman)

            if guncellenecekler:
                conn.executemany(
                    """
                    UPDATE jcl_envanter
                    SET ekip_id = ?, aciklama = ?, guncelleme_tarihi = ?
                    WHERE id = ?
                    """,
                    guncellenecekler,
                )
            if eklenecekler:
                conn.executemany(
                    """
                    INSERT INTO jcl_envanter (jcl_adi, ekip_id, aciklama, guncelleme_tarihi)
                    VALUES (?, ?, ?, ?)
                    """,
                    list(eklenecekler.values()),
                )

        return {"eklenen": eklenen, "guncellenen": guncellenen, "yeni_ekip": yeni_ekip}

    def envanter_sil(self, envanter_id: int) -> None:
        with self._baglanti() as conn:
            conn.execute("DELETE FROM jcl_envanter WHERE id = ?", (envanter_id,))

    def eslesmemis_jcller(self) -> list[dict[str, Any]]:
        """Raporlarda geçen ancak envanterde ekip ataması olmayan tekil JCL adlarını döndürür."""
        with self._baglanti() as conn:
            atanmis = {
                str(r[0]).upper()
                for r in conn.execute(
                    "SELECT jcl_adi FROM jcl_envanter WHERE ekip_id IS NOT NULL"
                ).fetchall()
            }
            tum_jcller: set[str] = set()
            for r in conn.execute("SELECT DISTINCT jcl_adi FROM hatali_isler").fetchall():
                tum_jcller.add(str(r[0]).upper())
            for r in conn.execute("SELECT DISTINCT jcl_adi FROM uzun_isler").fetchall():
                tum_jcller.add(str(r[0]).upper())
            return [{"jcl_adi": jcl} for jcl in sorted(tum_jcller - atanmis)]

    def desen_ile_ekip_ata(
        self,
        desen: str,
        ekip_adi: str,
        kategori: str = "Yazılım",
        sadece_eslesmemis: bool = True,
    ) -> dict[str, int]:
        """Joker karakterli (*, ?) JCL desenine uyan işleri toplu olarak ekibe atar."""
        desen_temiz = desen.strip().upper()
        ekip_temiz = ekip_adi.strip()
        if not desen_temiz or not ekip_temiz:
            raise ValueError("JCL deseni ve ekip adı boş olamaz.")

        if sadece_eslesmemis:
            adaylar = [r["jcl_adi"] for r in self.eslesmemis_jcller()]
        else:
            with self._baglanti() as conn:
                satirlar = conn.execute(
                    """
                    SELECT DISTINCT UPPER(jcl_adi) AS jcl_adi FROM hatali_isler
                    UNION
                    SELECT DISTINCT UPPER(jcl_adi) AS jcl_adi FROM uzun_isler
                    UNION
                    SELECT DISTINCT UPPER(jcl_adi) AS jcl_adi FROM jcl_envanter
                    """
                ).fetchall()
                adaylar = [str(r["jcl_adi"]) for r in satirlar]

        eslesenler = [jcl for jcl in adaylar if fnmatch.fnmatchcase(jcl.upper(), desen_temiz)]
        if not eslesenler:
            return {"eslesen": 0, "yeni_ekip": 0}

        sonuc = self.envanter_toplu_aktar(
            [
                {
                    "jcl_adi": jcl,
                    "ekip_adi": ekip_temiz,
                    "kategori": kategori.strip() or "Yazılım",
                    "aciklama": f"Desen kuralı: {desen_temiz}",
                }
                for jcl in eslesenler
            ]
        )
        return {"eslesen": len(eslesenler), "yeni_ekip": sonuc["yeni_ekip"]}


    def ekip_cakismasi_tespit_et(
        self,
        kayitlar: list[dict[str, Any]],
        kaynak_dosya: str,
    ) -> list[dict[str, str]]:
        """Mevcut envanterde farklı ekibe atanmış JCL'leri tespit edip çakışma tablosuna kaydeder."""
        zaman = simdi_str()
        cakismalar: list[dict[str, str]] = []
        with self._baglanti() as conn:
            env_map = self._envanter_haritasi(conn)
            for k in kayitlar:
                jcl = str(k.get("jcl_adi", "")).strip().upper()
                yeni_ekip = str(k.get("ekip_adi", "")).strip()
                if not jcl or not yeni_ekip or jcl not in env_map:
                    continue
                mevcut_ekip, _ = env_map[jcl]
                if mevcut_ekip == "Eşleşmemiş":
                    continue
                if mevcut_ekip.casefold() != yeni_ekip.casefold():
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO jcl_ekip_cakismalari
                            (jcl_adi, mevcut_ekip, yeni_ekip, kaynak_dosya, tespit_tarihi)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (jcl, mevcut_ekip, yeni_ekip, Path(kaynak_dosya).name, zaman),
                    )
                    cakismalar.append(
                        {
                            "jcl_adi": jcl,
                            "mevcut_ekip": mevcut_ekip,
                            "yeni_ekip": yeni_ekip,
                        }
                    )
        return cakismalar

    def cakismalari_listele(self) -> list[dict[str, Any]]:
        """Birden fazla ekip bilgisi tespit edilen JCL çakışmalarını döndürür."""
        with self._baglanti() as conn:
            return [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT id, jcl_adi, mevcut_ekip, yeni_ekip, kaynak_dosya, tespit_tarihi
                    FROM jcl_ekip_cakismalari
                    ORDER BY tespit_tarihi DESC, jcl_adi
                    """
                ).fetchall()
            ]

    def cakisma_coz(self, cakisma_id: int, yeni_ekibi_uygula: bool) -> None:
        """Seçili çakışmayı çözer: mevcut ekibi korur veya yeni ekibi envantere yazar."""
        with self._baglanti() as conn:
            satir = conn.execute(
                "SELECT jcl_adi, yeni_ekip FROM jcl_ekip_cakismalari WHERE id = ?",
                (cakisma_id,),
            ).fetchone()
            if not satir:
                return
            jcl = str(satir["jcl_adi"]).upper()
            yeni_ekip = str(satir["yeni_ekip"]).strip()
            if yeni_ekibi_uygula:
                ekip_row = conn.execute(
                    "SELECT id FROM ekipler WHERE ad = ? COLLATE NOCASE", (yeni_ekip,)
                ).fetchone()
                if ekip_row:
                    ekip_id = int(ekip_row["id"])
                else:
                    cur = conn.execute(
                        "INSERT INTO ekipler (ad, kategori, aktif, olusturma_tarihi) VALUES (?, ?, 1, ?)",
                        (yeni_ekip, "Yazılım", simdi_str()),
                    )
                    ekip_id = int(cur.lastrowid)
                conn.execute(
                    "UPDATE jcl_envanter SET ekip_id = ?, guncelleme_tarihi = ? WHERE UPPER(jcl_adi) = ?",
                    (ekip_id, simdi_str(), jcl),
                )
            conn.execute("DELETE FROM jcl_ekip_cakismalari WHERE id = ?", (cakisma_id,))

