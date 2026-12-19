"""SAO Rapor ve Envanter Yöneticisi giriş noktası."""

from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from app.db import Veritabani
from app.veritabani.sabitler import PROJE_KOKU
from app.ui.main_window import AnaPencere


def logo_yolu() -> Path:
    """Logo dosyasını kaynak veya paketlenmiş (.exe) ortamda bulur."""
    taban = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return taban / "assets" / "logo.png"


def main() -> int:
    if getattr(sys, "frozen", False):
        # Paketlenmiş sürümde çıktı klasörleri (cikti_raporlar vb.) veri köküne yazılsın.
        PROJE_KOKU.mkdir(parents=True, exist_ok=True)
        os.chdir(PROJE_KOKU)
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Hrcan.SAORaporYoneticisi")
        except Exception:
            pass
    app = QApplication(sys.argv)
    logo = logo_yolu()
    if logo.exists():
        app.setWindowIcon(QIcon(str(logo)))
    db = Veritabani()
    pencere = AnaPencere(db)
    pencere.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
