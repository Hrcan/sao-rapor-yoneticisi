"""IBM CA-7 iş akışı için QGraphicsView tabanlı görsel akış şeması (flowchart) bileşeni."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGraphicsItem,
    QGraphicsPathItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.ca7.graf import beraber_calismaz_mi

KART_G = 214
KART_Y = 82
YATAY_ARALIK = 72
DIKEY_ARALIK = 24
OTO_DERINLIK_ESIK = 80
OTO_VARSAYILAN_SEVIYE = 3


def _renk_paleti(
    rol: str,
    tur: str,
    dongu: bool,
    beraber_calismaz: bool = False,
) -> tuple[QColor, QColor, QColor]:
    """(arka_plan, kenarlik, vurgu_yazi) renklerini döndürür."""
    if dongu:
        return QColor("#FEF2F2"), QColor("#DC2626"), QColor("#991B1B")
    if beraber_calismaz:
        return QColor("#FDF2F8"), QColor("#DB2777"), QColor("#9D174D")
    if rol == "secili":
        return QColor("#EFF6FF"), QColor("#2563EB"), QColor("#1D4ED8")
    if tur == "REF":
        return QColor("#F3F4F6"), QColor("#9CA3AF"), QColor("#4B5563")
    if tur == "XPJ":
        return QColor("#F5F3FF"), QColor("#7C3AED"), QColor("#5B21B6")
    if rol == "on":
        return QColor("#FFFBEB"), QColor("#D97706"), QColor("#92400E")
    return QColor("#ECFDF5"), QColor("#059669"), QColor("#065F46")


def _agac_katmanla(
    agac_veri: dict[str, Any],
    isaret: int,
    maks_seviye: int | None = None,
    beraber_calismaz_goster: bool = True,
) -> tuple[dict[str, dict[str, Any]], list[tuple[str, str, bool, bool]]]:
    """
    Ağacı benzersiz düğümlere ve (kaynak, hedef, dongu, beraber_calismaz) kenarlarına dönüştürür.
    isaret = -1 (ön şart, sola doğru), +1 (devam, sağa doğru).
    Her düğüme 'katman' (kökten maksimum uzaklık) atanır ki oklar hep ileri aksın.
    seviye > 0 olan '/' düğümleri yan önekiyle ('on:' / 'dev:') anahtarlanır.
    maks_seviye verilirse yalnızca o seviyeye kadar olan düğümler alınır.
    """
    dugumler: dict[str, dict[str, Any]] = {}
    kenarlar: set[tuple[str, str, bool, bool]] = set()
    yan_onek = "on:" if isaret < 0 else "dev:"

    def _gez(
        d: dict[str, Any],
        seviye: int,
        ebeveyn_key: str | None,
        ebeveyn_bc: bool = False,
    ) -> None:
        if maks_seviye is not None and seviye > maks_seviye:
            return
        ad = str(d["job_adi"])
        dongu = bool(d.get("dongu", False))
        bc = bool(d.get("beraber_calismaz", beraber_calismaz_mi(ad)))
        if not beraber_calismaz_goster and seviye > 0 and bc:
            return
        anahtar = f"{yan_onek}{ad}" if (seviye > 0 and bc) else ad
        onceki = dugumler.get(anahtar)
        if onceki is None or seviye > onceki["seviye"]:
            dugumler[anahtar] = {
                "job_adi": ad,
                "seviye": seviye,
                "katman": seviye * isaret,
                "zaman_ozeti": str(d.get("zaman_ozeti", "") or "-"),
                "tur": str(d.get("tur", "") or "-"),
                "aktif": bool(d.get("aktif", True)),
                "dongu": dongu or (bool(onceki["dongu"]) if onceki else False),
                "beraber_calismaz": bc or (bool(onceki.get("beraber_calismaz", False)) if onceki else False),
            }
        else:
            onceki["dongu"] = bool(onceki["dongu"]) or dongu
            onceki["beraber_calismaz"] = bool(onceki.get("beraber_calismaz", False)) or bc
        if ebeveyn_key is not None:
            kenar_bc = bc or ebeveyn_bc
            if isaret < 0:
                kenarlar.add((anahtar, ebeveyn_key, dongu, kenar_bc))
            else:
                kenarlar.add((ebeveyn_key, anahtar, dongu, kenar_bc))
        if not dongu and (maks_seviye is None or seviye < maks_seviye):
            for c in d.get("cocuklar", []):
                _gez(c, seviye + 1, anahtar, bc)

    _gez(agac_veri["kok"], 0, None, False)
    return dugumler, sorted(kenarlar)


class _IsKartiItem(QGraphicsRectItem):
    """Tıklanabilir / çift tıklanabilir, tek nesnede hafif çizilen akış şeması job kartı."""

    _FONT_AD: QFont | None = None
    _FONT_SAAT: QFont | None = None
    _FONT_ALT: QFont | None = None

    @classmethod
    def _fontlar(cls) -> tuple[QFont, QFont, QFont]:
        if cls._FONT_AD is None:
            f_ad = QFont()
            f_ad.setPointSize(10)
            f_ad.setBold(True)
            f_saat = QFont()
            f_saat.setPointSize(9)
            f_alt = QFont()
            f_alt.setPointSize(8)
            f_alt.setBold(True)
            cls._FONT_AD, cls._FONT_SAAT, cls._FONT_ALT = f_ad, f_saat, f_alt
        return cls._FONT_AD, cls._FONT_SAAT, cls._FONT_ALT  # type: ignore[return-value]

    def __init__(
        self,
        job_adi: str,
        x: float,
        y: float,
        veri: dict[str, Any],
        rol: str,
        cift_tik_cb: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(0, 0, KART_G, KART_Y)
        self.job_adi = job_adi
        self._cift_tik_cb = cift_tik_cb
        self.setPos(x, y)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setCacheMode(QGraphicsItem.CacheMode.DeviceCoordinateCache)

        tur = veri.get("tur", "-")
        dongu = bool(veri.get("dongu", False))
        beraber_calismaz = bool(veri.get("beraber_calismaz", beraber_calismaz_mi(job_adi)))
        seviye = veri.get("seviye", 0)
        arka, kenar, vurgu = _renk_paleti(
            rol, tur, dongu, beraber_calismaz=beraber_calismaz
        )
        self._kenar_renk = kenar
        self._vurgu_renk = vurgu

        self.setBrush(QBrush(arka))
        kalinlik = 3.0 if rol == "secili" else (1.8 if beraber_calismaz else 1.6)
        kalem = QPen(kenar, kalinlik)
        if beraber_calismaz:
            kalem.setStyle(Qt.PenStyle.DashLine)
        self.setPen(kalem)
        self.setZValue(2)

        ham_saat = str(veri.get("zaman_ozeti", "-") or "-")
        saat = ham_saat
        if beraber_calismaz and saat in ("-", "", "Zamanlama yok"):
            saat = "Alt akış gösterilmez"
        if len(saat) > 24:
            saat = saat[:23] + "…"
        self._saat_metin = saat

        if dongu:
            rozet = "DÖNGÜ"
        elif beraber_calismaz:
            if rol == "secili":
                rozet = "SEÇİLİ · BERABER ÇALIŞMAZ"
            else:
                rozet = f"BERABER ÇALIŞMAZ · S{seviye}"
        elif rol == "secili":
            rozet = f"SEÇİLİ · {tur}"
        elif tur == "REF":
            rozet = "DIŞ / REF"
        else:
            durum = "Aktif" if veri.get("aktif", True) else "Pasif"
            rozet = f"{tur} · {durum} · S{seviye}"
        self._rozet_metin = rozet

        if beraber_calismaz:
            asil_ad = job_adi.lstrip("/") or job_adi
            self.setToolTip(
                f"{job_adi} — Beraber Çalışmama (Mutual Exclusion) Kuralı\n"
                f"Bu kayıt '{asil_ad}' işiyle aynı anda çalışmamayı ifade eder.\n"
                "Akışı patlatmamak için bu düğümün alt ön şart ve devam dalları açılmaz.\n"
                "İlgili işe gitmek için çift tıklayın."
            )
        else:
            durum_yazi = "Aktif" if veri.get("aktif", True) else "Pasif"
            self.setToolTip(
                f"{job_adi}\n"
                f"Tür: {tur}  •  Durum: {durum_yazi}  •  Seviye: S{seviye}\n"
                f"Çalışma Saati: {ham_saat}\n"
                "Bu işe odaklanmak için çift tıklayın."
            )

    def paint(self, painter: QPainter, option: Any, widget: Any = None) -> None:
        r = self.rect()
        kart_path = QPainterPath()
        kart_path.addRoundedRect(r, 8, 8)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillPath(kart_path, self.brush())
        # Üst vurgu şeridi (pahalı subtracted() yerine clipPath ile hızlı çizim)
        painter.save()
        painter.setClipPath(kart_path)
        painter.fillRect(QRectF(0, 0, KART_G, 7), self._kenar_renk)
        painter.restore()
        painter.setPen(self.pen())
        painter.drawPath(kart_path)

        f_ad, f_saat, f_alt = self._fontlar()
        painter.setFont(f_ad)
        painter.setPen(QColor("#111827"))
        painter.drawText(QRectF(12, 13, KART_G - 24, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.job_adi)

        painter.setFont(f_saat)
        painter.setPen(QColor("#374151"))
        painter.drawText(QRectF(12, 36, KART_G - 24, 20), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._saat_metin)

        painter.setFont(f_alt)
        painter.setPen(self._vurgu_renk)
        painter.drawText(QRectF(12, 57, KART_G - 24, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._rozet_metin)
        painter.restore()

    def mouseDoubleClickEvent(self, event: Any) -> None:
        if self._cift_tik_cb:
            job = self.job_adi
            QTimer.singleShot(0, lambda: self._cift_tik_cb(job))
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


class _ZoomGraphicsView(QGraphicsView):
    """Mouse tekerleği ile imleç merkezli yakınlaştırma/uzaklaştırma destekli görünüm."""

    def __init__(
        self,
        scene: QGraphicsScene,
        parent: QWidget | None = None,
        cift_tik_cb: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(scene, parent)
        self._cift_tik_cb = cift_tik_cb
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.MinimalViewportUpdate)
        self.setOptimizationFlag(QGraphicsView.OptimizationFlag.DontAdjustForAntialiasing, True)

    def _kart_bul(self, pos: Any) -> _IsKartiItem | None:
        nokta = pos.toPoint() if hasattr(pos, "toPoint") else pos
        for item in self.items(nokta):
            cur: QGraphicsItem | None = item
            while cur is not None:
                if isinstance(cur, _IsKartiItem):
                    return cur
                cur = cur.parentItem()
        return None

    def mouseDoubleClickEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._cift_tik_cb:
            kart = self._kart_bul(event.position())
            if kart is not None:
                job = kart.job_adi
                QTimer.singleShot(0, lambda: self._cift_tik_cb(job))
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event: Any) -> None:
        if event.angleDelta().y() > 0:
            self.scale(1.18, 1.18)
        elif event.angleDelta().y() < 0:
            self.scale(1 / 1.18, 1 / 1.18)
        event.accept()


class CA7AkisSemasiWidget(QWidget):
    """Ön şart → Seçili İş → Devamındaki İşler soldan sağa görsel akış şeması."""

    def __init__(
        self,
        parent: QWidget | None = None,
        cift_tik_cb: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self._cift_tik_cb = cift_tik_cb
        self._son_job = ""
        self._secili_kart: _IsKartiItem | None = None
        self._ilk_kart: _IsKartiItem | None = None
        self._son_kart: _IsKartiItem | None = None
        self._tema = "acik"
        self._son_detay: dict[str, Any] | None = None

        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(0, 0, 0, 0)
        duzen.setSpacing(6)

        arac = QHBoxLayout()
        self.lbl_baslik = QLabel("Ön şart ve devam akışını görmek için soldan bir job seçin.")
        self.lbl_baslik.setObjectName("bilgiMetin")
        self.lbl_baslik.setWordWrap(True)
        arac.addWidget(self.lbl_baslik, 1)

        self.chk_sema_bc = QCheckBox("/ Göster")
        self.chk_sema_bc.setChecked(True)
        self.chk_sema_bc.setToolTip("Beraber çalışmaz (/JCL) kartlarını ve pembe okları göster/gizle")
        self.chk_sema_bc.stateChanged.connect(self._gorunum_ayari_degisti)

        self.cmb_derinlik = QComboBox()
        self.cmb_derinlik.setMinimumWidth(104)
        self.cmb_derinlik.setToolTip(
            "Büyük akışlarda (80+ iş) Otomatik mod ±3 seviye gösterir; dilerseniz buradan genişletebilirsiniz."
        )
        for etiket, deger in (
            ("Derinlik: Oto", "oto"),
            ("±2 Seviye", 2),
            ("±3 Seviye", 3),
            ("±5 Seviye", 5),
            ("±10 Seviye", 10),
            ("Tümü", 0),
        ):
            self.cmb_derinlik.addItem(etiket, deger)
        self.cmb_derinlik.currentIndexChanged.connect(self._gorunum_ayari_degisti)

        btn_arti = QPushButton("+")
        btn_arti.setMinimumWidth(36)
        btn_arti.setToolTip("Yakınlaştır (veya fare tekerleği)")
        btn_arti.clicked.connect(lambda: self._view.scale(1.18, 1.18))

        btn_eksi = QPushButton("−")
        btn_eksi.setMinimumWidth(36)
        btn_eksi.setToolTip("Uzaklaştır (veya fare tekerleği)")
        btn_eksi.clicked.connect(lambda: self._view.scale(1 / 1.18, 1 / 1.18))

        self.btn_ilk_is = QPushButton("İlk İş")
        self.btn_ilk_is.setToolTip("Akışın en başındaki (en sol) işe odaklan")
        self.btn_ilk_is.clicked.connect(self.ilk_ise_odakla)

        btn_odak = QPushButton("Seçiliye Odaklan")
        btn_odak.clicked.connect(self.secili_odakla)

        self.btn_son_is = QPushButton("Son İş")
        self.btn_son_is.setToolTip("Akışın en sonundaki (en sağ) işe odaklan")
        self.btn_son_is.clicked.connect(self.son_ise_odakla)

        btn_sigdir = QPushButton("Sığdır")
        btn_sigdir.clicked.connect(self.sigdir)

        btn_100 = QPushButton("%100")
        btn_100.clicked.connect(lambda: self._view.resetTransform())

        arac.addWidget(self.chk_sema_bc)
        arac.addWidget(self.cmb_derinlik)
        arac.addWidget(btn_eksi)
        arac.addWidget(btn_arti)
        arac.addWidget(btn_100)
        arac.addWidget(self.btn_ilk_is)
        arac.addWidget(btn_odak)
        arac.addWidget(self.btn_son_is)
        arac.addWidget(btn_sigdir)
        duzen.addLayout(arac)

        self._scene = QGraphicsScene(self)
        self._scene.setItemIndexMethod(QGraphicsScene.ItemIndexMethod.NoIndex)
        self._scene.setBackgroundBrush(QBrush(QColor("#F8FAFC")))
        self._view = _ZoomGraphicsView(self._scene, self, cift_tik_cb=self._cift_tik_cb)
        duzen.addWidget(self._view, 1)

        # Renk açıklaması (legend)
        alt = QHBoxLayout()
        for renk, metin in (
            ("#D97706", "Ön Şart"),
            ("#2563EB", "Seçili İş"),
            ("#059669", "Devam İşi"),
            ("#DB2777", "Beraber Çalışmaz (/)"),
            ("#7C3AED", "XPJ"),
            ("#9CA3AF", "Dış / REF"),
            ("#DC2626", "Döngü"),
        ):
            lbl = QLabel(f"<span style='color:{renk}; font-weight:bold;'>■</span> {metin}")
            alt.addWidget(lbl)
        alt.addStretch(1)
        alt.addWidget(QLabel("<i>İpucu: Tekerlek ile yakınlaştır/uzaklaştır, sürükleyerek gezin, karta çift tıklayarak odaklanın.</i>"))
        duzen.addLayout(alt)

    def _gorunum_ayari_degisti(self) -> None:
        if self._son_detay is not None:
            self.ciz(self._son_detay)

    def _etkin_maks_seviye(self, toplam_bagli: int) -> tuple[int | None, bool]:
        """(maks_seviye, oto_kisitlandi_mi) döndürür."""
        secim = self.cmb_derinlik.currentData()
        if secim == "oto":
            if toplam_bagli > OTO_DERINLIK_ESIK:
                return OTO_VARSAYILAN_SEVIYE, True
            return None, False
        if isinstance(secim, int) and secim > 0:
            return secim, False
        return None, False

    def _sahne_arka_plan(self) -> QColor:
        if self._tema == "koyu":
            return QColor("#0F172A")
        if self._tema == "arctic":
            return QColor("#071B28")
        if self._tema == "lime":
            return QColor("#0B1405")
        return QColor("#F8FAFC")

    def tema_ayarla(self, tema: str) -> None:
        self._tema = tema
        self._scene.setBackgroundBrush(QBrush(self._sahne_arka_plan()))
        if self._son_detay is not None:
            self.ciz(self._son_detay)

    def temizle(self) -> None:
        self._scene.clear()
        self._son_job = ""
        self._secili_kart = None
        self._ilk_kart = None
        self._son_kart = None
        self._son_detay = None
        self.btn_ilk_is.setToolTip("Akışın en başındaki (en sol) işe odaklan")
        self.btn_son_is.setToolTip("Akışın en sonundaki (en sağ) işe odaklan")

    def ilk_ise_odakla(self) -> None:
        """Görünümü %100 yakınlıkta akışın en solundaki (ilk) normal iş kartına ortalar."""
        hedef = self._ilk_kart or self._secili_kart
        if hedef is None:
            self.sigdir()
            return
        self._view.resetTransform()
        self._view.centerOn(hedef)

    def son_ise_odakla(self) -> None:
        """Görünümü %100 yakınlıkta akışın en sağındaki (son) normal iş kartına ortalar."""
        hedef = self._son_kart or self._secili_kart
        if hedef is None:
            self.sigdir()
            return
        self._view.resetTransform()
        self._view.centerOn(hedef)

    def secili_odakla(self) -> None:
        """Görünümü %100 yakınlıkta doğrudan seçili işin kartına ortalar."""
        if self._secili_kart is None:
            self.sigdir()
            return
        self._view.resetTransform()
        self._view.centerOn(self._secili_kart)

    def sigdir(self) -> None:
        rect = self._scene.itemsBoundingRect()
        if not rect.isEmpty():
            self._view.fitInView(rect.adjusted(-24, -24, 24, 24), Qt.AspectRatioMode.KeepAspectRatio)

    def png_kaydet(self, hedef_yol: Path | str) -> Path:
        yol = Path(hedef_yol)
        yol.parent.mkdir(parents=True, exist_ok=True)
        rect = self._scene.itemsBoundingRect().adjusted(-28, -28, 28, 28)
        if rect.isEmpty():
            rect = QRectF(0, 0, 800, 400)
        # Dev şemalarda bellek taşmasını önlemek için üst boyut sınırı
        maks_kenar = 10000.0
        olcek = min(1.0, maks_kenar / max(rect.width(), 1.0), maks_kenar / max(rect.height(), 1.0))
        w = max(1, int(rect.width() * olcek))
        h = max(1, int(rect.height() * olcek))
        img = QImage(w, h, QImage.Format.Format_ARGB32)
        img.fill(self._sahne_arka_plan())
        painter = QPainter(img)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._scene.render(painter, QRectF(img.rect()), rect)
        painter.end()
        img.save(str(yol), "PNG")
        return yol

    def ciz(self, detay: dict[str, Any]) -> None:
        """Seçili job detayından soldan sağa görsel akış şemasını yüksek performansla çizer."""
        self._view.setUpdatesEnabled(False)
        try:
            self._scene.clear()
            self._secili_kart = None
            self._ilk_kart = None
            self._son_kart = None
            self._son_detay = detay
            self._scene.setBackgroundBrush(QBrush(self._sahne_arka_plan()))
            is_b = detay["is"]
            secili_job = str(is_b["job_adi"])
            self._son_job = secili_job

            on_n = int(detay["on_sart_agaci"]["toplam_bagli_is"])
            dev_n = int(detay["devam_agaci"]["toplam_bagli_is"])
            on_bc = int(detay["on_sart_agaci"].get("beraber_calismaz_sayisi", 0))
            dev_bc = int(detay["devam_agaci"].get("beraber_calismaz_sayisi", 0))
            toplam_bagli = on_n + dev_n + on_bc + dev_bc
            maks_seviye, oto_kisitlandi = self._etkin_maks_seviye(toplam_bagli)
            bc_goster = self.chk_sema_bc.isChecked()

            on_dugum, on_kenar = _agac_katmanla(
                detay["on_sart_agaci"],
                -1,
                maks_seviye=maks_seviye,
                beraber_calismaz_goster=bc_goster,
            )
            dev_dugum, dev_kenar = _agac_katmanla(
                detay["devam_agaci"],
                1,
                maks_seviye=maks_seviye,
                beraber_calismaz_goster=bc_goster,
            )

            # Düğümleri ve rolleri birleştir
            tum_dugum: dict[str, dict[str, Any]] = {}
            roller: dict[str, str] = {}
            for anahtar, v in on_dugum.items():
                tum_dugum[anahtar] = v
                roller[anahtar] = "on"
            for anahtar, v in dev_dugum.items():
                if anahtar not in tum_dugum or anahtar == secili_job:
                    tum_dugum[anahtar] = v
                    roller[anahtar] = "devam"
            tum_dugum[secili_job] = {
                "job_adi": secili_job,
                "seviye": 0,
                "katman": 0,
                "zaman_ozeti": str(is_b.get("zaman_ozeti", "-") or "-"),
                "tur": str(is_b.get("tur", "-") or "-"),
                "aktif": bool(is_b.get("aktif", True)),
                "dongu": False,
                "beraber_calismaz": beraber_calismaz_mi(secili_job),
            }
            roller[secili_job] = "secili"

            tum_kenar = sorted({*on_kenar, *dev_kenar})

            # Katmanlara göre dikey yerleşim (normal işler üstte, '/' işler altta)
            katman_gruplari: dict[int, list[str]] = defaultdict(list)
            for anahtar, v in tum_dugum.items():
                katman_gruplari[int(v["katman"])].append(anahtar)
            for anahtarlar in katman_gruplari.values():
                anahtarlar.sort(
                    key=lambda k: (
                        1 if tum_dugum[k].get("beraber_calismaz") else 0,
                        str(tum_dugum[k].get("job_adi", k)),
                    )
                )

            kartlar: dict[str, _IsKartiItem] = {}
            normal_adaylar: list[tuple[int, int, _IsKartiItem]] = []
            koyu = self._tema in {"koyu", "arctic", "lime"}
            f_kb = QFont("Segoe UI", 8)
            f_kb.setBold(True)
            for katman, anahtarlar in sorted(katman_gruplari.items()):
                toplam_y = len(anahtarlar) * KART_Y + (len(anahtarlar) - 1) * DIKEY_ARALIK
                bas_y = -toplam_y / 2.0
                x = katman * (KART_G + YATAY_ARALIK)

                if katman == 0:
                    k_baslik = "SEÇİLİ İŞ"
                    k_renk = QColor("#60A5FA") if koyu else QColor("#1D4ED8")
                elif katman < 0:
                    k_baslik = f"ÖN ŞART  S{abs(katman)}"
                    k_renk = QColor("#FBBF24") if koyu else QColor("#92400E")
                else:
                    k_baslik = f"DEVAM  S{katman}"
                    k_renk = QColor("#34D399") if koyu else QColor("#065F46")
                txt_kb = QGraphicsSimpleTextItem(k_baslik)
                txt_kb.setFont(f_kb)
                txt_kb.setBrush(QBrush(k_renk))
                txt_kb.setPos(x + 6, bas_y - 24)
                self._scene.addItem(txt_kb)

                for idx, anahtar in enumerate(anahtarlar):
                    y = bas_y + idx * (KART_Y + DIKEY_ARALIK)
                    dugum_v = tum_dugum[anahtar]
                    gercek_ad = str(dugum_v["job_adi"])
                    kart = _IsKartiItem(
                        gercek_ad,
                        x,
                        y,
                        dugum_v,
                        roller[anahtar],
                        cift_tik_cb=self._cift_tik_cb,
                    )
                    self._scene.addItem(kart)
                    kartlar[anahtar] = kart
                    if anahtar == secili_job:
                        self._secili_kart = kart
                    if not dugum_v.get("beraber_calismaz"):
                        normal_adaylar.append((katman, idx, kart))

            if normal_adaylar:
                self._ilk_kart = min(normal_adaylar, key=lambda t: (t[0], t[1]))[2]
                self._son_kart = min(normal_adaylar, key=lambda t: (-t[0], t[1]))[2]
            else:
                self._ilk_kart = self._secili_kart
                self._son_kart = self._secili_kart

            if self._ilk_kart is not None:
                self.btn_ilk_is.setToolTip(f"Akışın ilk işine odaklan: {self._ilk_kart.job_adi}")
            else:
                self.btn_ilk_is.setToolTip("Akışın en başındaki (en sol) işe odaklan")

            if self._son_kart is not None:
                self.btn_son_is.setToolTip(f"Akışın son işine odaklan: {self._son_kart.job_adi}")
            else:
                self.btn_son_is.setToolTip("Akışın en sonundaki (en sağ) işe odaklan")

            # Okları 3 birleşik katmanda çiz (binlerce QGraphicsItem yerine en fazla 6 nesne)
            cizgi_yollari = {
                "normal": QPainterPath(),
                "bc": QPainterPath(),
                "dongu": QPainterPath(),
            }
            uc_yollari = {
                "normal": QPainterPath(),
                "bc": QPainterPath(),
                "dongu": QPainterPath(),
            }
            for kaynak, hedef, dongu, kenar_bc in tum_kenar:
                k_kart = kartlar.get(kaynak)
                h_kart = kartlar.get(hedef)
                if not k_kart or not h_kart:
                    continue
                p1 = QPointF(k_kart.pos().x() + KART_G, k_kart.pos().y() + KART_Y / 2.0)
                p2 = QPointF(h_kart.pos().x(), h_kart.pos().y() + KART_Y / 2.0)
                grup = "dongu" if dongu else ("bc" if kenar_bc else "normal")

                cy = cizgi_yollari[grup]
                cy.moveTo(p1)
                if p2.x() > p1.x() + 10:
                    dx = (p2.x() - p1.x()) * 0.45
                    cy.cubicTo(p1.x() + dx, p1.y(), p2.x() - dx, p2.y(), p2.x(), p2.y())
                else:
                    ust_y = min(p1.y(), p2.y()) - 65
                    cy.cubicTo(p1.x() + 40, ust_y, p2.x() - 40, ust_y, p2.x(), p2.y())

                uc_yollari[grup].addPolygon(
                    QPolygonF(
                        [
                            p2,
                            QPointF(p2.x() - 8, p2.y() - 4.5),
                            QPointF(p2.x() - 8, p2.y() + 4.5),
                            p2,
                        ]
                    )
                )

            stil_tanimlari = (
                ("normal", QColor("#64748B"), 1.6, False),
                ("bc", QColor("#DB2777"), 1.6, True),
                ("dongu", QColor("#DC2626"), 2.0, True),
            )
            for grup, renk, kalinlik, kesikli in stil_tanimlari:
                if not cizgi_yollari[grup].isEmpty():
                    kalem = QPen(renk, kalinlik)
                    if kesikli:
                        kalem.setStyle(Qt.PenStyle.DashLine)
                    yol_item = QGraphicsPathItem(cizgi_yollari[grup])
                    yol_item.setPen(kalem)
                    yol_item.setZValue(1)
                    self._scene.addItem(yol_item)

                    uc_item = QGraphicsPathItem(uc_yollari[grup])
                    uc_item.setPen(QPen(renk, 1))
                    uc_item.setBrush(QBrush(renk))
                    uc_item.setZValue(1)
                    self._scene.addItem(uc_item)

            bc_ek = f"  •  Beraber Çalışmaz (/): {on_bc + dev_bc}" if (on_bc + dev_bc) > 0 else ""
            gosterim_ek = ""
            if maks_seviye is not None:
                if oto_kisitlandi:
                    gosterim_ek = (
                        f"  •  <span style='color:#D97706;'><b>Büyük akış: ±{maks_seviye} seviye "
                        f"({len(kartlar)} kart) gösteriliyor</b></span>"
                    )
                else:
                    gosterim_ek = f"  •  Görünüm: ±{maks_seviye} seviye ({len(kartlar)} kart)"
            self.lbl_baslik.setText(
                f"<b>{secili_job}</b>  •  Ön Şart: {on_n} iş  →  <b>Seçili İş</b>  →  "
                f"Devam: {dev_n} iş{bc_ek}{gosterim_ek}"
            )
            self._scene.setSceneRect(self._scene.itemsBoundingRect().adjusted(-40, -40, 40, 40))
        finally:
            self._view.setUpdatesEnabled(True)

        # Büyük zincirlerde (8+ kart) okunabilir olması için doğrudan seçili işe yaklaş
        if len(kartlar) > 8:
            self.secili_odakla()
        else:
            self.sigdir()
