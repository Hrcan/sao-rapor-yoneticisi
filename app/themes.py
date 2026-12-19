"""Açık ve Koyu tema QSS tanımları."""

from __future__ import annotations

ACIK_TEMA_QSS = """
QWidget {
    font-family: "Segoe UI", "Calibri", sans-serif;
    font-size: 10pt;
    color: #0F172A;
    background-color: transparent;
}
QMainWindow, QDialog, QMessageBox {
    background-color: #F8FAFC;
    color: #0F172A;
}
QMessageBox QLabel, QDialog QLabel {
    color: #0F172A;
    background-color: transparent;
}
#yanPanel {
    background-color: #0F172A;
    border-right: 1px solid #1E293B;
}
#uygulamaBaslik {
    color: #FFFFFF;
    font-size: 15pt;
    font-weight: 700;
    padding: 4px 6px 0px 6px;
}
#uygulamaAlt {
    color: #94A3B8;
    font-size: 8.5pt;
    padding: 0px 6px 8px 6px;
}
#yanMenu {
    background-color: transparent;
    border: none;
    outline: none;
}
#yanMenu::item {
    color: #CBD5E1;
    padding: 10px 12px;
    border-radius: 6px;
    margin-bottom: 4px;
}
#yanMenu::item:hover {
    background-color: #1E293B;
    color: #FFFFFF;
}
#yanMenu::item:selected {
    background-color: #2563EB;
    color: #FFFFFF;
    font-weight: 600;
}
#sayfaBaslik {
    font-size: 16pt;
    font-weight: 700;
    color: #0F172A;
}
#istatistikKart {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
}
#kartDeger {
    font-size: 20pt;
    font-weight: 700;
    color: #1D4ED8;
}
#kartEtiket {
    color: #475569;
    font-size: 9pt;
}
#panelBaslik {
    color: #0F172A;
    font-size: 11pt;
    font-weight: 700;
}
#bilgiMetin {
    color: #475569;
    font-size: 9pt;
}
#surukleAlan {
    background-color: #EFF6FF;
    border: 2px dashed #3B82F6;
    border-radius: 10px;
}
#surukleAlan:hover {
    background-color: #DBEAFE;
    border-color: #1D4ED8;
}
#surukleBaslik {
    color: #1E3A8A;
    font-size: 11.5pt;
    font-weight: 700;
}
#surukleAlt {
    color: #3B82F6;
    font-size: 9pt;
}
QGroupBox {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    margin-top: 10px;
    padding: 12px;
    font-weight: 600;
    color: #0F172A;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 4px;
    color: #0F172A;
}
QPushButton {
    background-color: #E2E8F0;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #CBD5E1;
}
QPushButton:disabled {
    background-color: #F1F5F9;
    color: #94A3B8;
    border-color: #E2E8F0;
}
#birincilButon {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #1D4ED8;
    font-weight: 600;
}
#birincilButon:hover {
    background-color: #1D4ED8;
}
#birincilButon:disabled {
    background-color: #93C5FD;
    border-color: #93C5FD;
    color: #FFFFFF;
}
#tehlikeButon {
    background-color: #FEE2E2;
    color: #991B1B;
    border: 1px solid #FCA5A5;
}
#tehlikeButon:hover {
    background-color: #FECACA;
}
#yanButon {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1px solid #334155;
}
#yanButon:hover {
    background-color: #334155;
}
QLineEdit, QComboBox, QSpinBox, QPlainTextEdit {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 5px 8px;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    outline: none;
}
QTabWidget::pane {
    border: 1px solid #CBD5E1;
    background-color: #FFFFFF;
    border-radius: 6px;
}
QTabBar::tab {
    background-color: #E2E8F0;
    color: #334155;
    padding: 7px 14px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 4px;
    font-weight: 500;
}
QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #1D4ED8;
    font-weight: 700;
    border: 1px solid #CBD5E1;
    border-bottom: none;
}
QTableWidget {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    gridline-color: #E2E8F0;
    alternate-background-color: #F8FAFC;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}
QTableWidget::item:selected {
    background-color: #2563EB;
    color: #FFFFFF;
}
QHeaderView::section {
    background-color: #1E293B;
    color: #FFFFFF;
    padding: 7px 8px;
    border: none;
    border-right: 1px solid #334155;
    font-weight: 600;
}
QSplitter::handle {
    background-color: #CBD5E1;
}
"""

KOYU_TEMA_QSS = """
QWidget {
    font-family: "Segoe UI", "Calibri", sans-serif;
    font-size: 10pt;
    color: #E2E8F0;
    background-color: transparent;
}
QMainWindow, QDialog, QMessageBox {
    background-color: #0F172A;
    color: #E2E8F0;
}
QMessageBox QLabel, QDialog QLabel {
    color: #F1F5F9;
    background-color: transparent;
}
#yanPanel {
    background-color: #020617;
    border-right: 1px solid #1E293B;
}
#uygulamaBaslik {
    color: #F8FAFC;
    font-size: 15pt;
    font-weight: 700;
    padding: 4px 6px 0px 6px;
}
#uygulamaAlt {
    color: #94A3B8;
    font-size: 8.5pt;
    padding: 0px 6px 8px 6px;
}
#yanMenu {
    background-color: transparent;
    border: none;
    outline: none;
}
#yanMenu::item {
    color: #CBD5E1;
    padding: 10px 12px;
    border-radius: 6px;
    margin-bottom: 4px;
}
#yanMenu::item:hover {
    background-color: #1E293B;
    color: #FFFFFF;
}
#yanMenu::item:selected {
    background-color: #2563EB;
    color: #FFFFFF;
    font-weight: 600;
}
#sayfaBaslik {
    font-size: 16pt;
    font-weight: 700;
    color: #F8FAFC;
}
#istatistikKart {
    background-color: #1E293B;
    border: 1px solid #334155;
    border-radius: 10px;
}
#kartDeger {
    font-size: 20pt;
    font-weight: 700;
    color: #60A5FA;
}
#kartEtiket {
    color: #94A3B8;
    font-size: 9pt;
}
#panelBaslik {
    color: #F8FAFC;
    font-size: 11pt;
    font-weight: 700;
}
#bilgiMetin {
    color: #94A3B8;
    font-size: 9pt;
}
#surukleAlan {
    background-color: #172554;
    border: 2px dashed #60A5FA;
    border-radius: 10px;
}
#surukleAlan:hover {
    background-color: #1E3A8A;
    border-color: #93C5FD;
}
#surukleBaslik {
    color: #EFF6FF;
    font-size: 11.5pt;
    font-weight: 700;
}
#surukleAlt {
    color: #BFDBFE;
    font-size: 9pt;
}
QGroupBox {
    background-color: #1E293B;
    border: 1px solid #334155;
    border-radius: 8px;
    margin-top: 10px;
    padding: 12px;
    font-weight: 600;
    color: #F8FAFC;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 4px;
    color: #F8FAFC;
}
QPushButton {
    background-color: #334155;
    color: #F8FAFC;
    border: 1px solid #475569;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #475569;
}
QPushButton:disabled {
    background-color: #1E293B;
    color: #64748B;
    border-color: #334155;
}
#birincilButon {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #3B82F6;
    font-weight: 600;
}
#birincilButon:hover {
    background-color: #1D4ED8;
}
#birincilButon:disabled {
    background-color: #1E3A8A;
    border-color: #1E3A8A;
    color: #93C5FD;
}
#tehlikeButon {
    background-color: #450A0A;
    color: #FECACA;
    border: 1px solid #991B1B;
}
#tehlikeButon:hover {
    background-color: #7F1D1D;
}
#yanButon {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1px solid #334155;
}
#yanButon:hover {
    background-color: #334155;
}
QLineEdit, QComboBox, QSpinBox, QPlainTextEdit {
    background-color: #0F172A;
    color: #F8FAFC;
    border: 1px solid #475569;
    border-radius: 6px;
    padding: 5px 8px;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1px solid #475569;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    outline: none;
}
QTabWidget::pane {
    border: 1px solid #334155;
    background-color: #1E293B;
    border-radius: 6px;
}
QTabBar::tab {
    background-color: #0F172A;
    color: #94A3B8;
    padding: 7px 14px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 4px;
    font-weight: 500;
}
QTabBar::tab:selected {
    background-color: #1E293B;
    color: #60A5FA;
    font-weight: 700;
    border: 1px solid #334155;
    border-bottom: none;
}
QTableWidget {
    background-color: #0F172A;
    color: #E2E8F0;
    border: 1px solid #334155;
    border-radius: 6px;
    gridline-color: #1E293B;
    alternate-background-color: #162033;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}
QTableWidget::item:selected {
    background-color: #2563EB;
    color: #FFFFFF;
}
QHeaderView::section {
    background-color: #020617;
    color: #F8FAFC;
    padding: 7px 8px;
    border: none;
    border-right: 1px solid #1E293B;
    font-weight: 600;
}
QSplitter::handle {
    background-color: #334155;
}
"""


TEMALAR: list[tuple[str, str]] = [
    ("acik", "Açık"),
    ("koyu", "Koyu"),
    ("arctic", "Arctic Ice"),
    ("lime", "Cyber Lime"),
]


def koyu_tema_mi(tema: str) -> bool:
    """Verilen tema koyu tabanlıysa True döndürür."""
    return tema in {"koyu", "arctic", "lime"}


def _palet_qss(
    *,
    ana_arka: str,
    yan_arka: str,
    yan_sinir: str,
    yuzey: str,
    yuzey_alt: str,
    sinir: str,
    vurgu: str,
    vurgu_hover: str,
    vurgu_yazi: str,
    metin: str,
    metin_ikincil: str,
    baslik_arka: str,
    surukle_arka: str,
) -> str:
    """Verilen renk paletine göre KOYU_TEMA_QSS türevi QSS üretir."""
    return (
        KOYU_TEMA_QSS
        .replace("#0B1120", ana_arka)
        .replace("#020617", baslik_arka)
        .replace("#0F172A", yuzey)
        .replace("#162033", yuzey_alt)
        .replace("#1E293B", yan_sinir)
        .replace("#334155", sinir)
        .replace("#2563EB", vurgu)
        .replace("#1D4ED8", vurgu_hover)
        .replace("#60A5FA", vurgu_yazi)
        .replace("#E2E8F0", metin)
        .replace("#94A3B8", metin_ikincil)
        .replace("#172554", surukle_arka)
    )


ARCTIC_ICE_QSS = _palet_qss(
    ana_arka="#071B28",
    yan_arka="#0B2A3D",
    yan_sinir="#104E6F",
    yuzey="#0B2A3D",
    yuzey_alt="#0F3A54",
    sinir="#1E7EA0",
    vurgu="#1E7EA0",
    vurgu_hover="#4DB6D6",
    vurgu_yazi="#A9E4F7",
    metin="#E6F8FF",
    metin_ikincil="#A9E4F7",
    baslik_arka="#061620",
    surukle_arka="#104E6F",
)

CYBER_LIME_QSS = _palet_qss(
    ana_arka="#0B1405",
    yan_arka="#112207",
    yan_sinir="#1F3D0D",
    yuzey="#132508",
    yuzey_alt="#1F3D0D",
    sinir="#4A7C0E",
    vurgu="#4A7C0E",
    vurgu_hover="#8FD728",
    vurgu_yazi="#C7F45B",
    metin="#EAFED6",
    metin_ikincil="#C7F45B",
    baslik_arka="#080F03",
    surukle_arka="#1F3D0D",
)


SIDEBAR_EK_QSS = """
#yanArama {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 6px 8px;
    font-size: 9pt;
    margin: 4px 0px 4px 0px;
}
#yanGrupBaslik {
    color: #64748B;
    font-size: 7.5pt;
    font-weight: 700;
    padding: 9px 6px 2px 6px;
    letter-spacing: 0.8px;
}
#yanMenuBtn {
    text-align: left;
    background-color: transparent;
    color: #CBD5E1;
    border: none;
    border-left: 3px solid transparent;
    border-radius: 5px;
    padding: 6px 8px;
    font-size: 9.5pt;
    font-weight: 500;
}
#yanMenuBtn:hover {
    background-color: #1E293B;
    color: #FFFFFF;
}
#yanMenuBtn[aktif="true"] {
    background-color: #1E293B;
    color: #FFFFFF;
    border-left: 3px solid #2563EB;
    font-weight: 600;
}
#yanRozet {
    background-color: #334155;
    color: #F8FAFC;
    border-radius: 9px;
    font-size: 7.5pt;
    font-weight: 700;
    padding: 1px 6px;
}
#yanRozet[uyari="true"] {
    background-color: #D97706;
    color: #FFFFFF;
}
#yanDurumKart {
    background-color: #1E293B;
    border: 1px solid #334155;
    border-radius: 8px;
    margin-bottom: 4px;
}
#yanDurumMetin {
    color: #E2E8F0;
    font-size: 8pt;
}
#yanDurumAlt {
    color: #94A3B8;
    font-size: 7.5pt;
    padding-top: 2px;
}
"""


def tema_qss_getir(tema: str) -> str:
    """'acik', 'koyu', 'arctic' veya 'lime' temaya karşılık gelen QSS metnini döndürür."""
    if tema == "koyu":
        return KOYU_TEMA_QSS + SIDEBAR_EK_QSS
    if tema == "arctic":
        ek = SIDEBAR_EK_QSS.replace("#1E293B", "#104E6F").replace("#2563EB", "#1E7EA0").replace("#334155", "#1E7EA0").replace("#64748B", "#A9E4F7")
        return ARCTIC_ICE_QSS + ek
    if tema == "lime":
        ek = SIDEBAR_EK_QSS.replace("#1E293B", "#1F3D0D").replace("#2563EB", "#4A7C0E").replace("#334155", "#4A7C0E").replace("#64748B", "#C7F45B")
        return CYBER_LIME_QSS + ek
    return ACIK_TEMA_QSS + SIDEBAR_EK_QSS
