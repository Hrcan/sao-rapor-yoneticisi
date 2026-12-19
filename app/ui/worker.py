"""Uzun süren işlemler için genel amaçlı PySide6 QThread worker yardımcısı."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QThread, Signal


class IsParcacigi(QThread):
    """Arayüzü dondurmadan arka planda tek bir Python fonksiyonunu çalıştırır."""

    tamamlandi = Signal(object)
    hata_olustu = Signal(str)

    def __init__(
        self,
        fn: Callable[..., Any],
        *args: Any,
        parent: Any = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(parent)
        self._fn = fn
        self._args = args
        self._kwargs = kwargs

    def run(self) -> None:
        try:
            sonuc = self._fn(*self._args, **self._kwargs)
            self.tamamlandi.emit(sonuc)
        except Exception as exc:
            self.hata_olustu.emit(str(exc))
