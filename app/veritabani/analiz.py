"""Dashboard, trend, darboğaz, karşılaştırma ve anomali analizi mixin modülü."""

from __future__ import annotations

import sqlite3
from typing import Any


class AnalizMixin:
    """Analitik sorgular ve Genel Bakış özet hesaplamaları."""

    def dashboard_verileri(
        self,
        secili_donem: str | None = None,
        son_ay: int | None = None,
    ) -> dict[str, Any]:
        """Genel Bakış Grafana tarzı grafik ve istatistikleri için özet verileri döndürür."""
        with self._baglanti() as conn:
            kategori_dagilim = self._dashboard_kategori_dagilimi(conn)
            if son_ay and son_ay > 0:
                return self._dashboard_coklu_ay(conn, son_ay, kategori_dagilim)

            en_guncel_hatali, en_guncel_uzun = self._dashboard_donem_sec(conn, secili_donem)
            hatali_ozet = self._dashboard_tek_hatali(conn, en_guncel_hatali)
            uzun_ozet = self._dashboard_tek_uzun(conn, en_guncel_uzun)
            return {
                **hatali_ozet,
                **uzun_ozet,
                "kategori_dagilim": kategori_dagilim,
            }

    @staticmethod
    def _dashboard_kategori_dagilimi(conn: sqlite3.Connection) -> list[dict[str, Any]]:
        """JCL envanterinin ekip kategorilerine göre dağılımını döndürür."""
        return [
            dict(r)
            for r in conn.execute(
                """
                SELECT COALESCE(e.kategori, 'Atanmamış') AS etiket, COUNT(*) AS deger
                FROM jcl_envanter j
                LEFT JOIN ekipler e ON e.id = j.ekip_id
                GROUP BY COALESCE(e.kategori, 'Atanmamış')
                ORDER BY deger DESC, etiket
                """
            ).fetchall()
        ]

    def _dashboard_coklu_ay(
        self,
        conn: sqlite3.Connection,
        son_ay: int,
        kategori_dagilim: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Çoklu ay aralığı (Son 3/6/9/12/24 Ay) için toplu özet döndürür."""
        env_map = self._envanter_haritasi(conn)
        h_donemler = conn.execute(
            "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = 'HATALI_PROD' ORDER BY donem DESC LIMIT ?",
            (int(son_ay),),
        ).fetchall()
        u_donemler = conn.execute(
            "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = 'UZUN_TUM_GUN' ORDER BY donem DESC LIMIT ?",
            (int(son_ay),),
        ).fetchall()
        uzun_tur = "UZUN_TUM_GUN"
        if not u_donemler:
            u_donemler = conn.execute(
                "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = 'UZUN_GUNICI' ORDER BY donem DESC LIMIT ?",
                (int(son_ay),),
            ).fetchall()
            uzun_tur = "UZUN_GUNICI"

        top_hatali: list[dict[str, Any]] = []
        ekip_hatali: list[dict[str, Any]] = []
        toplam_hata = 0
        eslesme_orani = 0.0
        hatali_donem = ""
        if h_donemler:
            idler = [int(r["id"]) for r in h_donemler]
            yer = ",".join("?" for _ in idler)
            hatali_donem = f"Son {len(h_donemler)} Ay"
            top_hatali = [
                dict(r)
                for r in conn.execute(
                    f"""
                    SELECT h.jcl_adi, SUM(h.hata_sayi) AS deger
                    FROM hatali_isler h
                    WHERE h.donem_id IN ({yer})
                    GROUP BY h.jcl_adi
                    ORDER BY deger DESC, h.jcl_adi
                    LIMIT 8
                    """,
                    idler,
                ).fetchall()
            ]
            toplam_hata = int(
                conn.execute(
                    f"SELECT COALESCE(SUM(hata_sayi), 0) FROM hatali_isler WHERE donem_id IN ({yer})",
                    idler,
                ).fetchone()[0]
            )
            ekip_sayac: dict[str, int] = {}
            tekil_jcller = [
                str(r["jcl_adi"])
                for r in conn.execute(
                    f"SELECT DISTINCT jcl_adi FROM hatali_isler WHERE donem_id IN ({yer})",
                    idler,
                ).fetchall()
            ]
            eslesen = 0
            for jcl in tekil_jcller:
                ekip, _ = env_map.get(jcl.upper(), ("Eşleşmemiş", "Atanmamış"))
                ekip_sayac[ekip] = ekip_sayac.get(ekip, 0) + 1
                if ekip != "Eşleşmemiş":
                    eslesen += 1
            if tekil_jcller:
                eslesme_orani = round((eslesen / len(tekil_jcller)) * 100.0, 1)
            ekip_hatali = [
                {"etiket": k, "deger": v}
                for k, v in sorted(ekip_sayac.items(), key=lambda x: (-x[1], x[0]))[:8]
            ]

        top_uzun: list[dict[str, Any]] = []
        toplam_sure_dk = 0
        uzun_donem = ""
        if u_donemler:
            uidler = [int(r["id"]) for r in u_donemler]
            uyer = ",".join("?" for _ in uidler)
            uzun_donem = f"Son {len(u_donemler)} Ay"
            top_uzun = [
                dict(r)
                for r in conn.execute(
                    f"""
                    SELECT u.jcl_adi, SUM(u.sure_dakika) AS deger
                    FROM uzun_isler u
                    WHERE u.donem_id IN ({uyer})
                    GROUP BY u.jcl_adi
                    ORDER BY deger DESC, u.jcl_adi
                    LIMIT 8
                    """,
                    uidler,
                ).fetchall()
            ]
            toplam_sure_dk = int(
                conn.execute(
                    f"SELECT COALESCE(SUM(sure_dakika), 0) FROM uzun_isler WHERE donem_id IN ({uyer})",
                    uidler,
                ).fetchone()[0]
            )

        return {
            "hatali_donem": hatali_donem,
            "toplam_hata": toplam_hata,
            "onceki_hatali_donem": "",
            "onceki_toplam_hata": 0,
            "eslesme_orani": eslesme_orani,
            "top_hatali": top_hatali,
            "ekip_hatali": ekip_hatali,
            "uzun_donem": uzun_donem,
            "uzun_tur": uzun_tur,
            "toplam_sure_saat": round(toplam_sure_dk / 60, 1),
            "onceki_uzun_donem": "",
            "onceki_toplam_sure_saat": 0.0,
            "top_uzun": top_uzun,
            "kategori_dagilim": kategori_dagilim,
        }

    @staticmethod
    def _dashboard_donem_sec(
        conn: sqlite3.Connection,
        secili_donem: str | None,
    ) -> tuple[sqlite3.Row | None, sqlite3.Row | None]:
        """Seçili veya en güncel hatalı ve uzun rapor dönem kayıtlarını döndürür."""
        if secili_donem:
            en_guncel_hatali = conn.execute(
                """
                SELECT id, donem FROM rapor_donemleri
                WHERE rapor_turu = 'HATALI_PROD' AND donem = ?
                LIMIT 1
                """,
                (secili_donem,),
            ).fetchone()
            en_guncel_uzun = conn.execute(
                """
                SELECT id, donem, rapor_turu FROM rapor_donemleri
                WHERE rapor_turu IN ('UZUN_TUM_GUN', 'UZUN_GUNICI') AND donem = ?
                ORDER BY CASE WHEN rapor_turu = 'UZUN_TUM_GUN' THEN 0 ELSE 1 END
                LIMIT 1
                """,
                (secili_donem,),
            ).fetchone()
            return en_guncel_hatali, en_guncel_uzun

        en_guncel_hatali = conn.execute(
            """
            SELECT id, donem FROM rapor_donemleri
            WHERE rapor_turu = 'HATALI_PROD'
            ORDER BY donem DESC LIMIT 1
            """
        ).fetchone()
        en_guncel_uzun = conn.execute(
            """
            SELECT id, donem, rapor_turu FROM rapor_donemleri
            WHERE rapor_turu IN ('UZUN_TUM_GUN', 'UZUN_GUNICI')
            ORDER BY donem DESC, CASE WHEN rapor_turu = 'UZUN_TUM_GUN' THEN 0 ELSE 1 END
            LIMIT 1
            """
        ).fetchone()
        return en_guncel_hatali, en_guncel_uzun

    @staticmethod
    def _dashboard_tek_hatali(
        conn: sqlite3.Connection,
        en_guncel_hatali: sqlite3.Row | None,
    ) -> dict[str, Any]:
        """Tek dönem için hatalı iş özetini, ekip dağılımını ve önceki dönem farkını hesaplar."""
        if not en_guncel_hatali:
            return {
                "hatali_donem": "",
                "toplam_hata": 0,
                "onceki_hatali_donem": "",
                "onceki_toplam_hata": 0,
                "eslesme_orani": 0.0,
                "top_hatali": [],
                "ekip_hatali": [],
            }

        hatali_donem = str(en_guncel_hatali["donem"])
        did = int(en_guncel_hatali["id"])
        top_hatali = [
            dict(r)
            for r in conn.execute(
                """
                SELECT h.jcl_adi, h.hata_sayi AS deger
                FROM hatali_isler h
                WHERE h.donem_id = ?
                ORDER BY h.hata_sayi DESC, h.jcl_adi
                LIMIT 8
                """,
                (did,),
            ).fetchall()
        ]
        toplam_hata = int(
            conn.execute(
                "SELECT COALESCE(SUM(hata_sayi), 0) FROM hatali_isler WHERE donem_id = ?",
                (did,),
            ).fetchone()[0]
        )
        ekip_hatali = [
            dict(r)
            for r in conn.execute(
                """
                SELECT COALESCE(e.ad, 'Eşleşmemiş') AS etiket, COUNT(*) AS deger
                FROM hatali_isler h
                LEFT JOIN jcl_envanter j ON UPPER(j.jcl_adi) = UPPER(h.jcl_adi)
                LEFT JOIN ekipler e ON e.id = j.ekip_id
                WHERE h.donem_id = ?
                GROUP BY COALESCE(e.ad, 'Eşleşmemiş')
                ORDER BY deger DESC, etiket
                LIMIT 8
                """,
                (did,),
            ).fetchall()
        ]

        eslesme_orani = 0.0
        toplam_jcl_satir = int(
            conn.execute(
                "SELECT COUNT(*) FROM hatali_isler WHERE donem_id = ?", (did,)
            ).fetchone()[0]
        )
        eslesen_jcl_satir = int(
            conn.execute(
                """
                SELECT COUNT(*) FROM hatali_isler h
                JOIN jcl_envanter j ON UPPER(j.jcl_adi) = UPPER(h.jcl_adi)
                WHERE h.donem_id = ? AND j.ekip_id IS NOT NULL
                """,
                (did,),
            ).fetchone()[0]
        )
        if toplam_jcl_satir > 0:
            eslesme_orani = round((eslesen_jcl_satir / toplam_jcl_satir) * 100.0, 1)

        onceki_hatali_donem = ""
        onceki_toplam_hata = 0
        onceki_h = conn.execute(
            """
            SELECT id, donem FROM rapor_donemleri
            WHERE rapor_turu = 'HATALI_PROD' AND donem < ?
            ORDER BY donem DESC LIMIT 1
            """,
            (hatali_donem,),
        ).fetchone()
        if onceki_h:
            onceki_hatali_donem = str(onceki_h["donem"])
            onceki_toplam_hata = int(
                conn.execute(
                    "SELECT COALESCE(SUM(hata_sayi), 0) FROM hatali_isler WHERE donem_id = ?",
                    (int(onceki_h["id"]),),
                ).fetchone()[0]
            )

        return {
            "hatali_donem": hatali_donem,
            "toplam_hata": toplam_hata,
            "onceki_hatali_donem": onceki_hatali_donem,
            "onceki_toplam_hata": onceki_toplam_hata,
            "eslesme_orani": eslesme_orani,
            "top_hatali": top_hatali,
            "ekip_hatali": ekip_hatali,
        }

    @staticmethod
    def _dashboard_tek_uzun(
        conn: sqlite3.Connection,
        en_guncel_uzun: sqlite3.Row | None,
    ) -> dict[str, Any]:
        """Tek dönem için uzun süren iş özetini ve önceki dönem farkını hesaplar."""
        if not en_guncel_uzun:
            return {
                "uzun_donem": "",
                "uzun_tur": "",
                "toplam_sure_saat": 0.0,
                "onceki_uzun_donem": "",
                "onceki_toplam_sure_saat": 0.0,
                "top_uzun": [],
            }

        uzun_donem = str(en_guncel_uzun["donem"])
        uzun_tur = str(en_guncel_uzun["rapor_turu"])
        uid = int(en_guncel_uzun["id"])
        top_uzun = [
            dict(r)
            for r in conn.execute(
                """
                SELECT u.jcl_adi, u.sure_dakika AS deger
                FROM uzun_isler u
                WHERE u.donem_id = ?
                ORDER BY u.sure_dakika DESC, u.jcl_adi
                LIMIT 8
                """,
                (uid,),
            ).fetchall()
        ]
        toplam_sure_dk = int(
            conn.execute(
                "SELECT COALESCE(SUM(sure_dakika), 0) FROM uzun_isler WHERE donem_id = ?",
                (uid,),
            ).fetchone()[0]
        )

        onceki_uzun_donem = ""
        onceki_toplam_sure_saat = 0.0
        onceki_u = conn.execute(
            """
            SELECT id, donem FROM rapor_donemleri
            WHERE rapor_turu = ? AND donem < ?
            ORDER BY donem DESC LIMIT 1
            """,
            (uzun_tur, uzun_donem),
        ).fetchone()
        if onceki_u:
            onceki_uzun_donem = str(onceki_u["donem"])
            onceki_dk = int(
                conn.execute(
                    "SELECT COALESCE(SUM(sure_dakika), 0) FROM uzun_isler WHERE donem_id = ?",
                    (int(onceki_u["id"]),),
                ).fetchone()[0]
            )
            onceki_toplam_sure_saat = round(onceki_dk / 60, 1)

        return {
            "uzun_donem": uzun_donem,
            "uzun_tur": uzun_tur,
            "toplam_sure_saat": round(toplam_sure_dk / 60, 1),
            "onceki_uzun_donem": onceki_uzun_donem,
            "onceki_toplam_sure_saat": onceki_toplam_sure_saat,
            "top_uzun": top_uzun,
        }

    @staticmethod
    def _envanter_haritasi(conn: sqlite3.Connection) -> dict[str, tuple[str, str]]:
        """Yavaş UPPER(...) JOIN yerine bellek içi hızlı JCL -> (ekip, kategori) sözlüğü döndürür."""
        harita: dict[str, tuple[str, str]] = {}
        for r in conn.execute(
            """
            SELECT j.jcl_adi, COALESCE(e.ad, 'Eşleşmemiş') AS ekip_adi,
                   COALESCE(e.kategori, 'Atanmamış') AS kategori
            FROM jcl_envanter j
            LEFT JOIN ekipler e ON e.id = j.ekip_id
            """
        ).fetchall():
            harita[str(r["jcl_adi"]).upper()] = (str(r["ekip_adi"]), str(r["kategori"]))
        return harita

    def trend_verileri(
        self,
        baslangic_donem: str | None = None,
        bitis_donem: str | None = None,
    ) -> dict[str, list[dict[str, Any]]]:
        """Yüklü dönemlerin kronolojik toplam hata ve çalışma süresi (saat) trendini döndürür."""
        filtreler: list[str] = []
        parametreler: list[str] = []
        if baslangic_donem:
            filtreler.append("d.donem >= ?")
            parametreler.append(baslangic_donem)
        if bitis_donem:
            filtreler.append("d.donem <= ?")
            parametreler.append(bitis_donem)
        ek_where = (" AND " + " AND ".join(filtreler)) if filtreler else ""

        with self._baglanti() as conn:
            hatali_trend = [
                dict(r)
                for r in conn.execute(
                    f"""
                    SELECT d.donem, COALESCE(SUM(h.hata_sayi), 0) AS deger
                    FROM rapor_donemleri d
                    LEFT JOIN hatali_isler h ON h.donem_id = d.id
                    WHERE d.rapor_turu = 'HATALI_PROD'{ek_where}
                    GROUP BY d.id, d.donem
                    ORDER BY d.donem ASC
                    """,
                    parametreler,
                ).fetchall()
            ]
            uzun_trend = [
                dict(r)
                for r in conn.execute(
                    f"""
                    SELECT d.donem, ROUND(COALESCE(SUM(u.sure_dakika), 0) / 60.0, 1) AS deger
                    FROM rapor_donemleri d
                    LEFT JOIN uzun_isler u ON u.donem_id = d.id
                    WHERE d.rapor_turu = 'UZUN_TUM_GUN'{ek_where}
                    GROUP BY d.id, d.donem
                    ORDER BY d.donem ASC
                    """,
                    parametreler,
                ).fetchall()
            ]
            if not uzun_trend:
                uzun_trend = [
                    dict(r)
                    for r in conn.execute(
                        f"""
                        SELECT d.donem, ROUND(COALESCE(SUM(u.sure_dakika), 0) / 60.0, 1) AS deger
                        FROM rapor_donemleri d
                        LEFT JOIN uzun_isler u ON u.donem_id = d.id
                        WHERE d.rapor_turu = 'UZUN_GUNICI'{ek_where}
                        GROUP BY d.id, d.donem
                        ORDER BY d.donem ASC
                        """,
                        parametreler,
                    ).fetchall()
                ]
            return {"hatali_trend": hatali_trend, "uzun_trend": uzun_trend}

    def tum_rapor_jclleri(self) -> list[str]:
        """Raporlarda veya envanterde geçen tüm tekil JCL adlarını döndürür."""
        with self._baglanti() as conn:
            kume: set[str] = set()
            for sorgu in (
                "SELECT DISTINCT jcl_adi FROM hatali_isler",
                "SELECT DISTINCT jcl_adi FROM uzun_isler",
                "SELECT DISTINCT jcl_adi FROM jcl_envanter",
            ):
                for r in conn.execute(sorgu).fetchall():
                    ad = str(r["jcl_adi"]).strip().upper()
                    if ad:
                        kume.add(ad)
            return sorted(kume)

    def secili_trend_verileri(
        self,
        jcl_listesi: list[str] | None = None,
        ekip_listesi: list[str] | None = None,
        son_ay: int | None = None,
    ) -> dict[str, list[dict[str, Any]]]:
        """Çoklu JCL veya ekip seçimine göre aylık hata ve çalışma süresi (saat) trendini döndürür."""
        hedef_jcller: set[str] | None = None
        if jcl_listesi:
            hedef_jcller = {j.strip().upper() for j in jcl_listesi if j.strip()}
        with self._baglanti() as conn:
            if ekip_listesi:
                env_map = self._envanter_haritasi(conn)
                ekip_kume = {e.strip() for e in ekip_listesi if e.strip()}
                ekip_jclleri = {
                    jcl for jcl, (ekip, _) in env_map.items() if ekip in ekip_kume
                }
                if hedef_jcller is None:
                    hedef_jcller = ekip_jclleri
                else:
                    hedef_jcller &= ekip_jclleri

            h_donemler = conn.execute(
                "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = 'HATALI_PROD' ORDER BY donem DESC"
            ).fetchall()
            u_donemler = conn.execute(
                "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = 'UZUN_TUM_GUN' ORDER BY donem DESC"
            ).fetchall()
            if not u_donemler:
                u_donemler = conn.execute(
                    "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = 'UZUN_GUNICI' ORDER BY donem DESC"
                ).fetchall()

            if son_ay and son_ay > 0:
                h_donemler = h_donemler[:son_ay]
                u_donemler = u_donemler[:son_ay]

            h_donemler = list(reversed(h_donemler))
            u_donemler = list(reversed(u_donemler))

            if hedef_jcller is not None and not hedef_jcller:
                return {
                    "hatali_trend": [{"donem": str(d["donem"]), "deger": 0} for d in h_donemler],
                    "uzun_trend": [{"donem": str(d["donem"]), "deger": 0.0} for d in u_donemler],
                }

            jcl_filtre_sql = ""
            jcl_param: list[str] = []
            if hedef_jcller is not None:
                jcl_param = sorted(hedef_jcller)
                yer = ",".join("?" for _ in jcl_param)
                jcl_filtre_sql = f" AND UPPER(jcl_adi) IN ({yer})"

            hatali_trend: list[dict[str, Any]] = []
            for d in h_donemler:
                toplam = int(
                    conn.execute(
                        f"SELECT COALESCE(SUM(hata_sayi), 0) FROM hatali_isler WHERE donem_id = ?{jcl_filtre_sql}",
                        [int(d["id"]), *jcl_param],
                    ).fetchone()[0]
                )
                hatali_trend.append({"donem": str(d["donem"]), "deger": toplam})

            uzun_trend: list[dict[str, Any]] = []
            for d in u_donemler:
                toplam_dk = int(
                    conn.execute(
                        f"SELECT COALESCE(SUM(sure_dakika), 0) FROM uzun_isler WHERE donem_id = ?{jcl_filtre_sql}",
                        [int(d["id"]), *jcl_param],
                    ).fetchone()[0]
                )
                uzun_trend.append({"donem": str(d["donem"]), "deger": round(toplam_dk / 60.0, 1)})

            return {"hatali_trend": hatali_trend, "uzun_trend": uzun_trend}

    def kronik_hatali_isler(self, son_ay: int | None = None, min_tekrar: int = 2) -> list[dict[str, Any]]:
        """Birden fazla dönemde hatalı listesine giren kronik (problem adayı) JCL'leri listeler."""
        with self._baglanti() as conn:
            donem_satirlari = conn.execute(
                "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = 'HATALI_PROD' ORDER BY donem DESC"
            ).fetchall()
            if son_ay and son_ay > 0:
                donem_satirlari = donem_satirlari[:son_ay]
            if not donem_satirlari:
                return []

            env_map = self._envanter_haritasi(conn)
            idler = [int(r["id"]) for r in donem_satirlari]
            yer_tutucu = ",".join("?" for _ in idler)
            sorgu = f"""
                SELECT
                    h.jcl_adi,
                    COUNT(DISTINCT h.donem_id) AS donem_sayisi,
                    SUM(h.hata_sayi) AS toplam_hata,
                    ROUND(AVG(h.hata_sayi), 1) AS ort_hata,
                    MAX(d.donem) AS son_donem,
                    MAX(h.son_hata_trh) AS son_hata_trh
                FROM hatali_isler h
                JOIN rapor_donemleri d ON d.id = h.donem_id
                WHERE h.donem_id IN ({yer_tutucu})
                GROUP BY h.jcl_adi
                HAVING COUNT(DISTINCT h.donem_id) >= ?
                ORDER BY donem_sayisi DESC, toplam_hata DESC, h.jcl_adi
            """
            sonuc: list[dict[str, Any]] = []
            for r in conn.execute(sorgu, (*idler, max(1, int(min_tekrar)))).fetchall():
                kayit = dict(r)
                ekip, kategori = env_map.get(str(kayit["jcl_adi"]).upper(), ("Eşleşmemiş", "Atanmamış"))
                kayit["ekip_adi"] = ekip
                kayit["kategori"] = kategori
                sonuc.append(kayit)
            return sonuc

    def ortalama_sure_darbogazlari(
        self,
        donem: str | None = None,
        rapor_turu: str = "UZUN_TUM_GUN",
        limit: int = 100,
        son_ay: int | None = None,
    ) -> list[dict[str, Any]]:
        """Çalışma başına ortalama süreye göre (sure_dakika / calisma_sayisi) darboğaz JCL'leri listeler."""
        with self._baglanti() as conn:
            env_map = self._envanter_haritasi(conn)
            if son_ay is not None:
                satir_donem = conn.execute(
                    "SELECT id FROM rapor_donemleri WHERE rapor_turu = ? ORDER BY donem DESC",
                    (rapor_turu,),
                ).fetchall()
                if son_ay > 0:
                    satir_donem = satir_donem[:son_ay]
                if not satir_donem:
                    return []
                idler = [int(r["id"]) for r in satir_donem]
                yer = ",".join("?" for _ in idler)
                sonuc_coklu: list[dict[str, Any]] = []
                for r in conn.execute(
                    f"""
                    SELECT
                        u.jcl_adi,
                        SUM(u.calisma_sayisi) AS calisma_sayisi,
                        SUM(u.sure_dakika) AS sure_dakika,
                        CASE
                            WHEN SUM(u.calisma_sayisi) > 0 THEN ROUND(CAST(SUM(u.sure_dakika) AS REAL) / SUM(u.calisma_sayisi), 1)
                            ELSE SUM(u.sure_dakika)
                        END AS ort_sure_dk
                    FROM uzun_isler u
                    WHERE u.donem_id IN ({yer})
                    GROUP BY u.jcl_adi
                    ORDER BY ort_sure_dk DESC, sure_dakika DESC
                    LIMIT ?
                    """,
                    (*idler, int(limit)),
                ).fetchall():
                    kayit = dict(r)
                    ekip, kategori = env_map.get(str(kayit["jcl_adi"]).upper(), ("Eşleşmemiş", "Atanmamış"))
                    kayit["ekip_adi"] = ekip
                    kayit["kategori"] = kategori
                    sonuc_coklu.append(kayit)
                return sonuc_coklu

            if donem:
                hedef = conn.execute(
                    "SELECT id, donem FROM rapor_donemleri WHERE donem = ? AND rapor_turu = ? LIMIT 1",
                    (donem, rapor_turu),
                ).fetchone()
            else:
                hedef = conn.execute(
                    "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = ? ORDER BY donem DESC LIMIT 1",
                    (rapor_turu,),
                ).fetchone()
            if not hedef:
                return []

            sonuc: list[dict[str, Any]] = []
            for r in conn.execute(
                """
                SELECT
                    u.jcl_adi,
                    u.calisma_sayisi,
                    u.sure_dakika,
                    CASE
                        WHEN u.calisma_sayisi > 0 THEN ROUND(CAST(u.sure_dakika AS REAL) / u.calisma_sayisi, 1)
                        ELSE u.sure_dakika
                    END AS ort_sure_dk
                FROM uzun_isler u
                WHERE u.donem_id = ?
                ORDER BY ort_sure_dk DESC, u.sure_dakika DESC
                LIMIT ?
                """,
                (int(hedef["id"]), int(limit)),
            ).fetchall():
                kayit = dict(r)
                ekip, kategori = env_map.get(str(kayit["jcl_adi"]).upper(), ("Eşleşmemiş", "Atanmamış"))
                kayit["ekip_adi"] = ekip
                kayit["kategori"] = kategori
                sonuc.append(kayit)
            return sonuc

    def donem_karsilastirma(self, secili_donem: str) -> dict[str, Any]:
        """Seçili HATALI_PROD dönemini bir önceki dönemle karşılaştırır (yeni/iyileşen/artan/azalan)."""
        with self._baglanti() as conn:
            mevcut = conn.execute(
                "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = 'HATALI_PROD' AND donem = ? LIMIT 1",
                (secili_donem,),
            ).fetchone()
            if not mevcut:
                return {"onceki_donem": "", "satirlar": [], "ozet": {}}

            onceki = conn.execute(
                """
                SELECT id, donem FROM rapor_donemleri
                WHERE rapor_turu = 'HATALI_PROD' AND donem < ?
                ORDER BY donem DESC LIMIT 1
                """,
                (secili_donem,),
            ).fetchone()
            if not onceki:
                return {"onceki_donem": "", "satirlar": [], "ozet": {}}

            env_map = self._envanter_haritasi(conn)
            yeni_veri = {
                str(r["jcl_adi"]): {
                    "hata_sayi": int(r["hata_sayi"]),
                    "ekip_adi": env_map.get(str(r["jcl_adi"]).upper(), ("Eşleşmemiş", "Atanmamış"))[0],
                }
                for r in conn.execute(
                    "SELECT jcl_adi, hata_sayi FROM hatali_isler WHERE donem_id = ?",
                    (int(mevcut["id"]),),
                ).fetchall()
            }
            eski_veri = {
                str(r["jcl_adi"]): {
                    "hata_sayi": int(r["hata_sayi"]),
                    "ekip_adi": env_map.get(str(r["jcl_adi"]).upper(), ("Eşleşmemiş", "Atanmamış"))[0],
                }
                for r in conn.execute(
                    "SELECT jcl_adi, hata_sayi FROM hatali_isler WHERE donem_id = ?",
                    (int(onceki["id"]),),
                ).fetchall()
            }

            tum_jcller = sorted(set(yeni_veri.keys()) | set(eski_veri.keys()))
            satirlar: list[dict[str, Any]] = []
            sayac = {"Yeni Giren": 0, "İyileşen": 0, "Artan": 0, "Azalan": 0, "Aynı": 0}
            for jcl in tum_jcller:
                e_kayit = eski_veri.get(jcl)
                y_kayit = yeni_veri.get(jcl)
                onceki_hata = int(e_kayit["hata_sayi"]) if e_kayit else 0
                yeni_hata = int(y_kayit["hata_sayi"]) if y_kayit else 0
                fark = yeni_hata - onceki_hata
                if e_kayit is None and y_kayit is not None:
                    durum = "Yeni Giren"
                elif y_kayit is None and e_kayit is not None:
                    durum = "İyileşen"
                elif fark > 0:
                    durum = "Artan"
                elif fark < 0:
                    durum = "Azalan"
                else:
                    durum = "Aynı"
                sayac[durum] += 1
                satirlar.append(
                    {
                        "jcl_adi": jcl,
                        "ekip_adi": (y_kayit or e_kayit)["ekip_adi"],
                        "onceki_hata": onceki_hata,
                        "yeni_hata": yeni_hata,
                        "fark": fark,
                        "durum": durum,
                    }
                )

            satirlar.sort(key=lambda r: (r["durum"] != "Yeni Giren", -abs(r["fark"]), r["jcl_adi"]))
            return {
                "onceki_donem": str(onceki["donem"]),
                "satirlar": satirlar,
                "ozet": sayac,
            }

    # ------------------------------------------------------------------
    # Rapor Dönemi ve Yükleme İşlemleri
    # ------------------------------------------------------------------

    def anomali_ozeti(self, esik_yuzde: float = 50.0) -> dict[str, Any]:
        """Önceki aya göre hata sayısı veya süresi eşik değer (%) ve üzeri artan işleri listeler."""
        hatali_artislari: list[dict[str, Any]] = []
        sure_artislari: list[dict[str, Any]] = []
        h_donem_etiket = ""
        h_onceki_etiket = ""
        u_donem_etiket = ""
        u_onceki_etiket = ""

        with self._baglanti() as conn:
            h_donemler = conn.execute(
                "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = 'HATALI_PROD' ORDER BY donem DESC LIMIT 2"
            ).fetchall()
            if len(h_donemler) == 2:
                h_donem_etiket = h_donemler[0]["donem"]
                h_onceki_etiket = h_donemler[1]["donem"]
                yeni_map = {
                    r["jcl_adi"]: int(r["toplam"])
                    for r in conn.execute(
                        "SELECT jcl_adi, SUM(hata_sayi) AS toplam FROM hatali_isler WHERE donem_id = ? GROUP BY jcl_adi",
                        (h_donemler[0]["id"],),
                    ).fetchall()
                }
                eski_map = {
                    r["jcl_adi"]: int(r["toplam"])
                    for r in conn.execute(
                        "SELECT jcl_adi, SUM(hata_sayi) AS toplam FROM hatali_isler WHERE donem_id = ? GROUP BY jcl_adi",
                        (h_donemler[1]["id"],),
                    ).fetchall()
                }
                for jcl, yeni_val in yeni_map.items():
                    eski_val = eski_map.get(jcl, 0)
                    if eski_val > 0 and yeni_val > eski_val:
                        artis = ((yeni_val - eski_val) / eski_val) * 100.0
                        if artis >= esik_yuzde:
                            hatali_artislari.append(
                                {
                                    "jcl_adi": jcl,
                                    "eski": eski_val,
                                    "yeni": yeni_val,
                                    "artis_yuzde": round(artis, 1),
                                }
                            )
                hatali_artislari.sort(key=lambda x: x["artis_yuzde"], reverse=True)

            u_donemler = conn.execute(
                "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = 'UZUN_TUM_GUN' ORDER BY donem DESC LIMIT 2"
            ).fetchall()
            if len(u_donemler) < 2:
                u_donemler = conn.execute(
                    "SELECT id, donem FROM rapor_donemleri WHERE rapor_turu = 'UZUN_GUNICI' ORDER BY donem DESC LIMIT 2"
                ).fetchall()
            if len(u_donemler) == 2:
                u_donem_etiket = u_donemler[0]["donem"]
                u_onceki_etiket = u_donemler[1]["donem"]
                yeni_s = {
                    r["jcl_adi"]: int(r["toplam"])
                    for r in conn.execute(
                        "SELECT jcl_adi, SUM(sure_dakika) AS toplam FROM uzun_isler WHERE donem_id = ? GROUP BY jcl_adi",
                        (u_donemler[0]["id"],),
                    ).fetchall()
                }
                eski_s = {
                    r["jcl_adi"]: int(r["toplam"])
                    for r in conn.execute(
                        "SELECT jcl_adi, SUM(sure_dakika) AS toplam FROM uzun_isler WHERE donem_id = ? GROUP BY jcl_adi",
                        (u_donemler[1]["id"],),
                    ).fetchall()
                }
                for jcl, yeni_val in yeni_s.items():
                    eski_val = eski_s.get(jcl, 0)
                    if eski_val > 0 and yeni_val > eski_val:
                        artis = ((yeni_val - eski_val) / eski_val) * 100.0
                        if artis >= esik_yuzde:
                            sure_artislari.append(
                                {
                                    "jcl_adi": jcl,
                                    "eski": eski_val,
                                    "yeni": yeni_val,
                                    "artis_yuzde": round(artis, 1),
                                }
                            )
                sure_artislari.sort(key=lambda x: x["artis_yuzde"], reverse=True)

        return {
            "esik_yuzde": esik_yuzde,
            "hatali_donem": h_donem_etiket,
            "hatali_onceki": h_onceki_etiket,
            "uzun_donem": u_donem_etiket,
            "uzun_onceki": u_onceki_etiket,
            "hatali_artislari": hatali_artislari,
            "sure_artislari": sure_artislari,
            "toplam": len(hatali_artislari) + len(sure_artislari),
        }

    # ------------------------------------------------------------------
    # Yedekleme
    # ------------------------------------------------------------------
