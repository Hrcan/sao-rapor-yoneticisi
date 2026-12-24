"""Dönem ve rapor verisi yükleme/sorgulama mixin modülü."""

from __future__ import annotations

from typing import Any

from app.veritabani.sabitler import _veri_ozeti_hesapla, simdi_str


class YuklemeMixin:
    """Dönem kontrolü, birebir veri tespiti, hatalı/uzun rapor yükleme ve okuma."""

    def donem_var_mi(self, donem: str, rapor_turu: str) -> bool:
        with self._baglanti() as conn:
            satir = conn.execute(
                "SELECT id FROM rapor_donemleri WHERE donem = ? AND rapor_turu = ?",
                (donem, rapor_turu),
            ).fetchone()
            return satir is not None

    def birebir_ayni_var_mi(
        self,
        donem: str,
        rapor_turu: str,
        kayitlar: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        """Aynı dönem+tür için içerik olarak 1e1 eşit veri zaten yüklüyse dönem kaydını döndürür."""
        yeni_ozet = _veri_ozeti_hesapla(rapor_turu, kayitlar)
        with self._baglanti() as conn:
            mevcut = conn.execute(
                """
                SELECT id, donem, rapor_turu, kaynak_dosya, kayit_sayisi, veri_ozeti, yuklenme_tarihi
                FROM rapor_donemleri
                WHERE donem = ? AND rapor_turu = ?
                """,
                (donem, rapor_turu),
            ).fetchone()
            if not mevcut:
                return None
            mevcut_ozet = str(mevcut["veri_ozeti"] or "")
            if not mevcut_ozet:
                # Eski kayıtlar için anlık hesapla
                if rapor_turu == "HATALI_PROD":
                    eski = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT jcl_adi, hata_sayi, son_hata_trh, hata_sayi_yillik FROM hatali_isler WHERE donem_id = ?",
                            (mevcut["id"],),
                        ).fetchall()
                    ]
                else:
                    eski = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT jcl_adi, calisma_sayisi, sure_dakika FROM uzun_isler WHERE donem_id = ?",
                            (mevcut["id"],),
                        ).fetchall()
                    ]
                mevcut_ozet = _veri_ozeti_hesapla(rapor_turu, eski)
                conn.execute(
                    "UPDATE rapor_donemleri SET veri_ozeti = ? WHERE id = ?",
                    (mevcut_ozet, mevcut["id"]),
                )
            return dict(mevcut) if mevcut_ozet == yeni_ozet else None

    def donem_listele(self, rapor_turu: str | None = None) -> list[dict[str, Any]]:
        sorgu = """
            SELECT id, donem, rapor_turu, kaynak_dosya, kayit_sayisi, yuklenme_tarihi
            FROM rapor_donemleri
        """
        parametreler: list[Any] = []
        if rapor_turu:
            sorgu += " WHERE rapor_turu = ?"
            parametreler.append(rapor_turu)
        sorgu += " ORDER BY donem DESC, rapor_turu"
        with self._baglanti() as conn:
            return [dict(r) for r in conn.execute(sorgu, parametreler).fetchall()]

    def donem_sil(self, donem_id: int) -> None:
        with self._baglanti() as conn:
            conn.execute("DELETE FROM rapor_donemleri WHERE id = ?", (donem_id,))

    def hatali_veri_yukle(
        self,
        donem: str,
        kaynak_dosya: str,
        kayitlar: list[dict[str, Any]],
        uzerine_yaz: bool = True,
    ) -> int:
        ozet = _veri_ozeti_hesapla("HATALI_PROD", kayitlar)
        with self._baglanti() as conn:
            mevcut = conn.execute(
                "SELECT id FROM rapor_donemleri WHERE donem = ? AND rapor_turu = 'HATALI_PROD'",
                (donem,),
            ).fetchone()
            if mevcut:
                if not uzerine_yaz:
                    raise ValueError(f"{donem} dönemi için hatalı işler verisi zaten yüklü.")
                donem_id = int(mevcut["id"])
                conn.execute("DELETE FROM hatali_isler WHERE donem_id = ?", (donem_id,))
                conn.execute(
                    """
                    UPDATE rapor_donemleri
                    SET kaynak_dosya = ?, kayit_sayisi = ?, veri_ozeti = ?, yuklenme_tarihi = ?
                    WHERE id = ?
                    """,
                    (kaynak_dosya, len(kayitlar), ozet, simdi_str(), donem_id),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO rapor_donemleri (donem, rapor_turu, kaynak_dosya, kayit_sayisi, veri_ozeti, yuklenme_tarihi)
                    VALUES (?, 'HATALI_PROD', ?, ?, ?, ?)
                    """,
                    (donem, kaynak_dosya, len(kayitlar), ozet, simdi_str()),
                )
                donem_id = int(cur.lastrowid)

            conn.executemany(
                """
                INSERT INTO hatali_isler (donem_id, jcl_adi, hata_sayi, son_hata_trh, hata_sayi_yillik)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        donem_id,
                        str(k["jcl_adi"]).strip().upper(),
                        int(k["hata_sayi"]),
                        str(k.get("son_hata_trh", "")).strip(),
                        int(k.get("hata_sayi_yillik", 0)),
                    )
                    for k in kayitlar
                ],
            )
            return donem_id

    def uzun_veri_yukle(
        self,
        donem: str,
        rapor_turu: str,
        kaynak_dosya: str,
        kayitlar: list[dict[str, Any]],
        uzerine_yaz: bool = True,
    ) -> int:
        if rapor_turu not in ("UZUN_GUNICI", "UZUN_TUM_GUN"):
            raise ValueError(f"Geçersiz uzun iş rapor türü: {rapor_turu}")
        ozet = _veri_ozeti_hesapla(rapor_turu, kayitlar)
        with self._baglanti() as conn:
            mevcut = conn.execute(
                "SELECT id FROM rapor_donemleri WHERE donem = ? AND rapor_turu = ?",
                (donem, rapor_turu),
            ).fetchone()
            if mevcut:
                if not uzerine_yaz:
                    raise ValueError(f"{donem} dönemi için {RAPOR_TURLERI[rapor_turu]} zaten yüklü.")
                donem_id = int(mevcut["id"])
                conn.execute("DELETE FROM uzun_isler WHERE donem_id = ?", (donem_id,))
                conn.execute(
                    """
                    UPDATE rapor_donemleri
                    SET kaynak_dosya = ?, kayit_sayisi = ?, veri_ozeti = ?, yuklenme_tarihi = ?
                    WHERE id = ?
                    """,
                    (kaynak_dosya, len(kayitlar), ozet, simdi_str(), donem_id),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO rapor_donemleri (donem, rapor_turu, kaynak_dosya, kayit_sayisi, veri_ozeti, yuklenme_tarihi)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (donem, rapor_turu, kaynak_dosya, len(kayitlar), ozet, simdi_str()),
                )
                donem_id = int(cur.lastrowid)

            conn.executemany(
                """
                INSERT INTO uzun_isler (donem_id, jcl_adi, calisma_sayisi, sure_dakika)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (
                        donem_id,
                        str(k["jcl_adi"]).strip().upper(),
                        int(k["calisma_sayisi"]),
                        int(k["sure_dakika"]),
                    )
                    for k in kayitlar
                ],
            )
            return donem_id

    # ------------------------------------------------------------------
    # Rapor Sorgulama
    # ------------------------------------------------------------------
    def hatali_rapor_getir(
        self,
        donem_id: int,
        kategoriler: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        sorgu = """
            SELECT jcl_adi, hata_sayi, son_hata_trh, hata_sayi_yillik
            FROM hatali_isler
            WHERE donem_id = ?
            ORDER BY hata_sayi DESC, jcl_adi
        """
        with self._baglanti() as conn:
            env_map = self._envanter_haritasi(conn)
            satirlar: list[dict[str, Any]] = []
            for r in conn.execute(sorgu, (donem_id,)).fetchall():
                jcl = str(r["jcl_adi"])
                ekip, kat = env_map.get(jcl.upper(), ("Eşleşmemiş", "Eşleşmemiş"))
                if ekip == "Eşleşmemiş":
                    kat = "Eşleşmemiş"
                satirlar.append(
                    {
                        "jcl_adi": jcl,
                        "hata_sayi": r["hata_sayi"],
                        "son_hata_trh": r["son_hata_trh"],
                        "hata_sayi_yillik": r["hata_sayi_yillik"],
                        "ekip_adi": ekip,
                        "kategori": kat,
                    }
                )
        if kategoriler:
            secili = {k.strip().lower() for k in kategoriler}
            satirlar = [s for s in satirlar if s["kategori"].strip().lower() in secili]
        return satirlar

    def uzun_rapor_getir(
        self,
        donem_id: int,
        kategoriler: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        sorgu = """
            SELECT jcl_adi, calisma_sayisi, sure_dakika
            FROM uzun_isler
            WHERE donem_id = ?
            ORDER BY sure_dakika DESC, jcl_adi
        """
        with self._baglanti() as conn:
            env_map = self._envanter_haritasi(conn)
            satirlar: list[dict[str, Any]] = []
            for r in conn.execute(sorgu, (donem_id,)).fetchall():
                jcl = str(r["jcl_adi"])
                ekip, kat = env_map.get(jcl.upper(), ("Eşleşmemiş", "Eşleşmemiş"))
                if ekip == "Eşleşmemiş":
                    kat = "Eşleşmemiş"
                satirlar.append(
                    {
                        "jcl_adi": jcl,
                        "calisma_sayisi": r["calisma_sayisi"],
                        "sure_dakika": r["sure_dakika"],
                        "ekip_adi": ekip,
                        "kategori": kat,
                    }
                )
        if kategoriler:
            secili = {k.strip().lower() for k in kategoriler}
            satirlar = [s for s in satirlar if s["kategori"].strip().lower() in secili]
        return satirlar

