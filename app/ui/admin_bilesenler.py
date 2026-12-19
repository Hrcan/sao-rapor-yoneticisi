"""Admin Dashboard V30 tarzı özel QPainter görsel bileşenleri (Gauge ve Alan Grafiği)."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import QWidget

from app.themes import koyu_tema_mi


def _tema_renkleri(tema: str) -> dict[str, QColor]:
    """4 temaya uyumlu vurgu ve yüzey renklerini döndürür."""
    if tema == "arctic":
        return {
            "vurgu": QColor("#4DB6D6"),
            "vurgu2": QColor("#1E7EA0"),
            "metin": QColor("#E6F8FF"),
            "ikincil": QColor("#A9E4F7"),
            "iz": QColor("#104E6F"),
            "kutu": QColor("#0B2A3D"),
            "sinir": QColor("#1E7EA0"),
            "uyari": QColor("#F59E0B"),
        }
    if tema == "lime":
        return {
            "vurgu": QColor("#8FD728"),
            "vurgu2": QColor("#4A7C0E"),
            "metin": QColor("#EAFED6"),
            "ikincil": QColor("#C7F45B"),
            "iz": QColor("#1F3D0D"),
            "kutu": QColor("#132508"),
            "sinir": QColor("#4A7C0E"),
            "uyari": QColor("#FACC15"),
        }
    if koyu_tema_mi(tema):
        return {
            "vurgu": QColor("#60A5FA"),
            "vurgu2": QColor("#2563EB"),
            "metin": QColor("#F8FAFC"),
            "ikincil": QColor("#94A3B8"),
            "iz": QColor("#1E293B"),
            "kutu": QColor("#0F172A"),
            "sinir": QColor("#334155"),
            "uyari": QColor("#F59E0B"),
        }
    return {
        "vurgu": QColor("#2563EB"),
        "vurgu2": QColor("#06B6D4"),
        "metin": QColor("#0F172A"),
        "ikincil": QColor("#64748B"),
        "iz": QColor("#E2E8F0"),
        "kutu": QColor("#FFFFFF"),
        "sinir": QColor("#CBD5E1"),
        "uyari": QColor("#D97706"),
    }


class YarimGaugeWidget(QWidget):
    """V30 tarzı yarım daire hedef/oran göstergesi."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._oran = 0.0
        self._baslik = "JCL Sahiplik Oranı"
        self._alt_yazi = ""
        self._tema = "acik"
        self.setMinimumHeight(155)

    def guncelle(self, oran: float, alt_yazi: str, tema: str) -> None:
        self._oran = max(0.0, min(100.0, float(oran)))
        self._alt_yazi = alt_yazi
        self._tema = tema
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = _tema_renkleri(self._tema)

        w = self.width()
        h = self.height()
        cap = min(w - 40, (h - 24) * 1.9)
        if cap < 60:
            return
        x = (w - cap) / 2.0
        y = 14.0
        alan = QRectF(x, y, cap, cap)
        kalinlik = 16.0

        # Arka yay (180 derece)
        pen_iz = QPen(r["iz"], kalinlik, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.setPen(pen_iz)
        p.drawArc(alan, 180 * 16, -180 * 16)

        # Değer yayı (gradient)
        grad = QLinearGradient(x, y, x + cap, y)
        grad.setColorAt(0.0, r["vurgu2"])
        grad.setColorAt(1.0, r["vurgu"])
        pen_val = QPen(grad, kalinlik, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.setPen(pen_val)
        aci = int(round((self._oran / 100.0) * 180 * 16))
        if aci > 0:
            p.drawArc(alan, 180 * 16, -aci)

        # Merkez yüzde değeri
        f_deger = QFont()
        f_deger.setPointSize(20)
        f_deger.setBold(True)
        p.setFont(f_deger)
        p.setPen(r["metin"])
        p.drawText(
            QRectF(0, y + cap * 0.24, w, 38),
            Qt.AlignmentFlag.AlignCenter,
            f"%{self._oran:.1f}",
        )

        # Alt açıklama
        f_alt = QFont()
        f_alt.setPointSize(8)
        p.setFont(f_alt)
        p.setPen(r["ikincil"])
        p.drawText(
            QRectF(0, y + cap * 0.24 + 34, w, 22),
            Qt.AlignmentFlag.AlignCenter,
            self._alt_yazi,
        )


class MiniAlanTrendWidget(QWidget):
    """V30 tarzı gradient dolgulu pürüzsüz alan/çizgi trend grafiği."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._noktalar: list[tuple[str, float]] = []
        self._tema = "acik"
        self.setMinimumHeight(145)

    def guncelle(self, noktalar: list[tuple[str, float]], tema: str) -> None:
        self._noktalar = noktalar
        self._tema = tema
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = _tema_renkleri(self._tema)

        w = self.width()
        h = self.height()
        if len(self._noktalar) < 2:
            p.setPen(r["ikincil"])
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Trend için en az 2 dönem verisi gerekli")
            return

        sol, sag, ust, alt = 38.0, 14.0, 12.0, 26.0
        gx = sol
        gy = ust
        gw = max(40.0, w - sol - sag)
        gh = max(40.0, h - ust - alt)

        degerler = [float(v) for _, v in self._noktalar]
        maks = max(degerler) or 1.0
        min_v = min(degerler)
        aralik = max(1.0, maks - min_v * 0.7)
        taban = max(0.0, min_v * 0.7)

        # Yatay ızgara çizgileri
        pen_grid = QPen(r["iz"], 1, Qt.PenStyle.DashLine)
        f_kucuk = QFont()
        f_kucuk.setPointSize(7)
        p.setFont(f_kucuk)
        for i in range(3):
            yy = gy + (gh / 2.0) * i
            p.setPen(pen_grid)
            p.drawLine(QPointF(gx, yy), QPointF(gx + gw, yy))
            val_etiket = int(round(maks - (aralik / 2.0) * i))
            p.setPen(r["ikincil"])
            p.drawText(QRectF(2, yy - 8, sol - 6, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(val_etiket))

        # Koordinatlar
        n = len(self._noktalar)
        pts: list[QPointF] = []
        for idx, (_, val) in enumerate(self._noktalar):
            px = gx + (gw / max(1, n - 1)) * idx
            py = gy + gh - ((float(val) - taban) / aralik) * gh
            pts.append(QPointF(px, max(gy, min(gy + gh, py))))

        # Pürüzsüz eğri (cubic bezier)
        cizgi = QPainterPath(pts[0])
        for i in range(1, len(pts)):
            p0 = pts[i - 1]
            p1 = pts[i]
            cx = (p0.x() + p1.x()) / 2.0
            cizgi.cubicTo(cx, p0.y(), cx, p1.y(), p1.x(), p1.y())

        # Alan dolgusu (gradient)
        alan_yol = QPainterPath(cizgi)
        alan_yol.lineTo(pts[-1].x(), gy + gh)
        alan_yol.lineTo(pts[0].x(), gy + gh)
        alan_yol.closeSubpath()

        c_ust = QColor(r["vurgu"])
        c_ust.setAlpha(95)
        c_alt = QColor(r["vurgu"])
        c_alt.setAlpha(6)
        grad = QLinearGradient(0, gy, 0, gy + gh)
        grad.setColorAt(0.0, c_ust)
        grad.setColorAt(1.0, c_alt)
        p.fillPath(alan_yol, grad)

        # Üst çizgi
        p.setPen(QPen(r["vurgu"], 2.4))
        p.drawPath(cizgi)

        # Noktalar + alt dönem etiketleri (seyreltilmiş)
        adim = max(1, n // 6)
        for idx, pt in enumerate(pts):
            p.setBrush(r["vurgu"])
            p.setPen(QPen(r["kutu"], 1.5))
            p.drawEllipse(pt, 3.3, 3.3)
            if idx % adim == 0 or idx == n - 1:
                etiket = self._noktalar[idx][0]
                p.setPen(r["ikincil"])
                p.drawText(
                    QRectF(pt.x() - 28, gy + gh + 4, 56, 18),
                    Qt.AlignmentFlag.AlignCenter,
                    etiket,
                )
