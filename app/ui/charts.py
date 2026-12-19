"""Grafana tarzı hafif yatay çubuk ve aylık trend grafiği bileşenleri (PySide6 QPainter)."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QFrame, QLabel, QToolTip, QVBoxLayout, QWidget


def _kisa_donem_etiketi(etiket: str) -> str:
    """'OCAK 2025' -> 'Oca 25' biçimine kısaltır."""
    parcalar = etiket.strip().split()
    if len(parcalar) == 2 and len(parcalar[1]) == 4 and parcalar[1].isdigit():
        ay = parcalar[0][:3].capitalize()
        return f"{ay} {parcalar[1][2:]}"
    return etiket if len(etiket) <= 8 else etiket[:7]


def _sayi_bicimle(deger: float) -> str:
    if isinstance(deger, float) and not deger.is_integer():
        return f"{deger:,.1f}".replace(",", ".")
    return f"{int(round(deger)):,}".replace(",", ".")


class _BarCanvas(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._veriler: list[tuple[str, float]] = []
        self._birim = ""
        self._renk_bas = QColor("#3B82F6")
        self._renk_son = QColor("#06B6D4")
        self._koyu_tema = False
        self._satir_alanlari: list[tuple[QRectF, str, float, float]] = []
        self._aktif_indeks = -1
        self.setMouseTracking(True)
        self.setMinimumHeight(210)

    def guncelle(
        self,
        veriler: list[tuple[str, float]],
        birim: str,
        renk_bas: str,
        renk_son: str,
        koyu_tema: bool,
    ) -> None:
        self._veriler = veriler
        self._birim = birim
        self._renk_bas = QColor(renk_bas)
        self._renk_son = QColor(renk_son)
        self._koyu_tema = koyu_tema
        self._aktif_indeks = -1
        self.update()

    def leaveEvent(self, _event) -> None:  # noqa: N802
        if self._aktif_indeks != -1:
            self._aktif_indeks = -1
            QToolTip.hideText()
            self.update()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        konum = event.position()
        bulunan = -1
        for i, (alan, etiket, deger, pay) in enumerate(self._satir_alanlari):
            if alan.contains(konum):
                bulunan = i
                birim_ek = f" {self._birim}" if self._birim else ""
                ipucu = f"{etiket}\nDeğer: {_sayi_bicimle(deger)}{birim_ek}\nGrafik içi pay: %{pay:.1f}"
                QToolTip.showText(event.globalPosition().toPoint(), ipucu, self)
                break
        if bulunan == -1:
            QToolTip.hideText()
        if bulunan != self._aktif_indeks:
            self._aktif_indeks = bulunan
            self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        metin_renk = QColor("#E2E8F0") if self._koyu_tema else QColor("#0F172A")
        ikincil_renk = QColor("#94A3B8") if self._koyu_tema else QColor("#64748B")
        iz_renk = QColor("#1E293B") if self._koyu_tema else QColor("#E2E8F0")
        vurgu_renk = QColor(255, 255, 255, 16) if self._koyu_tema else QColor(15, 23, 42, 12)

        self._satir_alanlari = []
        if not self._veriler:
            p.setPen(ikincil_renk)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Henüz görüntülenecek veri yok")
            return

        w = self.width()
        h = self.height()
        ust_bosluk = 6
        alt_bosluk = 6
        etiket_genislik = min(130, int(w * 0.34))
        deger_genislik = 82
        bar_x = etiket_genislik + 8
        bar_max_w = max(40, w - bar_x - deger_genislik - 8)

        n = len(self._veriler)
        satir_h = max(20.0, (h - ust_bosluk - alt_bosluk) / n)
        bar_h = min(18.0, satir_h * 0.62)
        maks = max(v for _, v in self._veriler) or 1.0
        toplam = sum(v for _, v in self._veriler) or 1.0

        font_etiket = QFont("Segoe UI", 9)
        font_deger = QFont("Segoe UI", 9, QFont.Weight.DemiBold)

        for i, (etiket, deger) in enumerate(self._veriler):
            cy = ust_bosluk + i * satir_h + satir_h / 2
            by = cy - bar_h / 2
            satir_alan = QRectF(0, cy - satir_h / 2, w, satir_h)
            pay = (float(deger) / float(toplam)) * 100.0
            self._satir_alanlari.append((satir_alan, etiket, float(deger), pay))

            if i == self._aktif_indeks:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(vurgu_renk)
                p.drawRoundedRect(satir_alan.adjusted(0, 1, 0, -1), 4, 4)

            p.setFont(font_etiket)
            p.setPen(metin_renk)
            kisa_etiket = etiket if len(etiket) <= 16 else etiket[:15] + "…"
            p.drawText(
                QRectF(0, cy - satir_h / 2, etiket_genislik, satir_h),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                kisa_etiket,
            )

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(iz_renk)
            p.drawRoundedRect(QRectF(bar_x, by, bar_max_w, bar_h), 4, 4)

            oran = max(0.03, min(1.0, float(deger) / float(maks)))
            bw = bar_max_w * oran
            grad = QLinearGradient(bar_x, by, bar_x + bw, by)
            grad.setColorAt(0.0, self._renk_bas)
            grad.setColorAt(1.0, self._renk_son)
            p.setBrush(grad)
            p.drawRoundedRect(QRectF(bar_x, by, bw, bar_h), 4, 4)

            p.setFont(font_deger)
            p.setPen(metin_renk)
            deger_yazi = _sayi_bicimle(deger)
            if self._birim:
                deger_yazi = f"{deger_yazi} {self._birim}"
            p.drawText(
                QRectF(bar_x + bar_max_w + 8, cy - satir_h / 2, deger_genislik, satir_h),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                deger_yazi,
            )

        p.setPen(QPen(iz_renk, 1))
        p.drawLine(bar_x, h - 2, bar_x + bar_max_w, h - 2)


class GrafanaBarPanel(QFrame):
    """Başlık, alt başlık ve yatay çubuk grafikten oluşan dashboard paneli."""

    def __init__(self, baslik: str, alt_baslik: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("istatistikKart")
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(14, 12, 14, 12)
        duzen.setSpacing(4)

        self.lbl_baslik = QLabel(baslik)
        self.lbl_baslik.setObjectName("panelBaslik")
        self.lbl_alt = QLabel(alt_baslik)
        self.lbl_alt.setObjectName("kartEtiket")
        self.canvas = _BarCanvas()

        duzen.addWidget(self.lbl_baslik)
        duzen.addWidget(self.lbl_alt)
        duzen.addWidget(self.canvas, 1)

    def veri_ayarla(
        self,
        veriler: list[tuple[str, float]],
        alt_baslik: str,
        birim: str = "",
        renk_bas: str = "#3B82F6",
        renk_son: str = "#06B6D4",
        koyu_tema: bool = False,
    ) -> None:
        self.lbl_alt.setText(alt_baslik)
        self.canvas.guncelle(veriler, birim, renk_bas, renk_son, koyu_tema)


class _LineCanvas(QWidget):
    """Alan dolgulu, ortalama çizgili ve etkileşimli ipuçlu zaman serisi grafiği."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._veriler: list[tuple[str, float]] = []
        self._birim = ""
        self._renk = QColor("#3B82F6")
        self._koyu_tema = False
        self._noktalar: list[tuple[QPointF, str, float]] = []
        self._aktif_indeks = -1
        self.setMouseTracking(True)
        self.setMinimumHeight(200)

    def guncelle(
        self,
        veriler: list[tuple[str, float]],
        birim: str,
        renk: str,
        koyu_tema: bool,
    ) -> None:
        self._veriler = veriler
        self._birim = birim
        self._renk = QColor(renk)
        self._koyu_tema = koyu_tema
        self._aktif_indeks = -1
        self.update()

    def leaveEvent(self, _event) -> None:  # noqa: N802
        if self._aktif_indeks != -1:
            self._aktif_indeks = -1
            QToolTip.hideText()
            self.update()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if not self._noktalar:
            return
        x = event.position().x()
        en_yakin = min(range(len(self._noktalar)), key=lambda i: abs(self._noktalar[i][0].x() - x))
        nokta, etiket, deger = self._noktalar[en_yakin]
        if abs(nokta.x() - x) <= 36:
            birim_ek = f" {self._birim}" if self._birim else ""
            QToolTip.showText(
                event.globalPosition().toPoint(),
                f"{etiket}\nDeğer: {_sayi_bicimle(deger)}{birim_ek}",
                self,
            )
            if en_yakin != self._aktif_indeks:
                self._aktif_indeks = en_yakin
                self.update()
        elif self._aktif_indeks != -1:
            self._aktif_indeks = -1
            QToolTip.hideText()
            self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        metin_renk = QColor("#E2E8F0") if self._koyu_tema else QColor("#0F172A")
        ikincil_renk = QColor("#94A3B8") if self._koyu_tema else QColor("#64748B")
        izgara_renk = QColor("#1E293B") if self._koyu_tema else QColor("#E2E8F0")

        self._noktalar = []
        if not self._veriler:
            p.setPen(ikincil_renk)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Henüz trend verisi yok")
            return

        sol = 56
        sag = 18
        ust = 14
        alt = 28
        gw = max(60, self.width() - sol - sag)
        gh = max(60, self.height() - ust - alt)

        degerler = [float(v) for _, v in self._veriler]
        maks = max(degerler) or 1.0
        maks_tavan = maks * 1.15
        ort = sum(degerler) / len(degerler)

        font_eksen = QFont("Segoe UI", 8)
        p.setFont(font_eksen)

        # Yatay ızgara çizgileri ve Y ekseni değerleri
        for k in range(5):
            oran = k / 4.0
            y = ust + gh * (1.0 - oran)
            p.setPen(QPen(izgara_renk, 1))
            p.drawLine(sol, int(y), sol + gw, int(y))
            p.setPen(ikincil_renk)
            etiket_y = _sayi_bicimle(maks_tavan * oran)
            p.drawText(
                QRectF(0, y - 9, sol - 8, 18),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                etiket_y,
            )

        # Veri noktalarını hesapla
        n = len(self._veriler)
        for i, (etiket, deger) in enumerate(self._veriler):
            x = sol + (gw * i / (n - 1)) if n > 1 else sol + gw / 2
            y = ust + gh * (1.0 - (float(deger) / maks_tavan))
            self._noktalar.append((QPointF(x, y), etiket, float(deger)))

        # Gradyan alan dolgusu
        if n > 1:
            alan_yolu = QPainterPath()
            alan_yolu.moveTo(self._noktalar[0][0].x(), ust + gh)
            for nokta, _, _ in self._noktalar:
                alan_yolu.lineTo(nokta.x(), nokta.y())
            alan_yolu.lineTo(self._noktalar[-1][0].x(), ust + gh)
            alan_yolu.closeSubpath()

            grad = QLinearGradient(0, ust, 0, ust + gh)
            ust_renk = QColor(self._renk)
            ust_renk.setAlpha(95)
            alt_renk = QColor(self._renk)
            alt_renk.setAlpha(8)
            grad.setColorAt(0.0, ust_renk)
            grad.setColorAt(1.0, alt_renk)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(grad)
            p.drawPath(alan_yolu)

        # Kesikli ortalama çizgisi
        ort_y = ust + gh * (1.0 - (ort / maks_tavan))
        ort_pen = QPen(ikincil_renk, 1, Qt.PenStyle.DashLine)
        p.setPen(ort_pen)
        p.drawLine(sol, int(ort_y), sol + gw, int(ort_y))

        # Ana çizgi
        if n > 1:
            cizgi = QPainterPath()
            cizgi.moveTo(self._noktalar[0][0])
            for nokta, _, _ in self._noktalar[1:]:
                cizgi.lineTo(nokta)
            p.setPen(QPen(self._renk, 2.2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(cizgi)

        # Veri noktaları
        for i, (nokta, _, _) in enumerate(self._noktalar):
            aktif = i == self._aktif_indeks
            yaricap = 5.5 if aktif else 3.2
            p.setPen(QPen(metin_renk if aktif else self._renk, 1.5))
            p.setBrush(self._renk if not aktif else metin_renk)
            p.drawEllipse(nokta, yaricap, yaricap)

        # X ekseni etiketleri (çakışmayı önlemek için seyrelterek yaz)
        adim = max(1, (n + 5) // 6)
        p.setPen(ikincil_renk)
        son_yazilan_x = -999.0
        for i in range(0, n, adim):
            nokta, etiket, _ = self._noktalar[i]
            if nokta.x() - son_yazilan_x < 48:
                continue
            kisa = _kisa_donem_etiketi(etiket)
            p.drawText(
                QRectF(nokta.x() - 32, ust + gh + 6, 64, 18),
                Qt.AlignmentFlag.AlignCenter,
                kisa,
            )
            son_yazilan_x = nokta.x()
        if n > 1 and (self._noktalar[-1][0].x() - son_yazilan_x >= 48):
            nokta, etiket, _ = self._noktalar[-1]
            kisa = _kisa_donem_etiketi(etiket)
            p.drawText(
                QRectF(nokta.x() - 38, ust + gh + 6, 64, 18),
                Qt.AlignmentFlag.AlignCenter,
                kisa,
            )


class GrafanaLinePanel(QFrame):
    """Başlık, alt başlık ve aylık alan/çizgi trend grafiğinden oluşan dashboard paneli."""

    def __init__(self, baslik: str, alt_baslik: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("istatistikKart")
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(14, 12, 14, 12)
        duzen.setSpacing(4)

        self.lbl_baslik = QLabel(baslik)
        self.lbl_baslik.setObjectName("panelBaslik")
        self.lbl_alt = QLabel(alt_baslik)
        self.lbl_alt.setObjectName("kartEtiket")
        self.canvas = _LineCanvas()

        duzen.addWidget(self.lbl_baslik)
        duzen.addWidget(self.lbl_alt)
        duzen.addWidget(self.canvas, 1)

    def veri_ayarla(
        self,
        veriler: list[tuple[str, float]],
        alt_baslik: str,
        birim: str = "",
        renk: str = "#3B82F6",
        koyu_tema: bool = False,
    ) -> None:
        self.lbl_alt.setText(alt_baslik)
        self.canvas.guncelle(veriler, birim, renk, koyu_tema)
