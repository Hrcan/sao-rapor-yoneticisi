"""Standart kütüphane ve Windows API ile kullanıcı, CPU, bellek ve I/O izleme yardımcıları."""

from __future__ import annotations

import ctypes
import getpass
import os
import platform
import time
from ctypes import wintypes


def kullanici_bilgisi() -> str:
    """Uygulamayı açan kullanıcı ve bilgisayar adını döndürür."""
    try:
        kullanici = os.environ.get("USERNAME") or os.environ.get("USER") or getpass.getuser()
    except Exception:
        kullanici = "bilinmiyor"
    bilgisayar = os.environ.get("COMPUTERNAME") or platform.node() or "bilinmiyor"
    return f"{kullanici}@{bilgisayar}"


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


class _IO_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_ulonglong),
        ("WriteOperationCount", ctypes.c_ulonglong),
        ("OtherOperationCount", ctypes.c_ulonglong),
        ("ReadTransferCount", ctypes.c_ulonglong),
        ("WriteTransferCount", ctypes.c_ulonglong),
        ("OtherTransferCount", ctypes.c_ulonglong),
    ]


def kaynak_metrikleri() -> dict[str, float]:
    """Mevcut sürecin RAM (MB), CPU süresi (sn) ve I/O okuma/yazma (MB) değerlerini döndürür."""
    sonuc = {
        "ram_mb": 0.0,
        "cpu_sn": round(time.process_time(), 2),
        "io_okuma_mb": 0.0,
        "io_yazma_mb": 0.0,
    }
    if os.name != "nt":
        return sonuc
    try:
        kernel32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        h_proc = kernel32.GetCurrentProcess()

        pmc = _PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        if psapi.GetProcessMemoryInfo(h_proc, ctypes.byref(pmc), pmc.cb):
            sonuc["ram_mb"] = round(pmc.WorkingSetSize / (1024 * 1024), 1)

        ioc = _IO_COUNTERS()
        kernel32.GetProcessIoCounters.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(_IO_COUNTERS),
        ]
        kernel32.GetProcessIoCounters.restype = wintypes.BOOL
        if kernel32.GetProcessIoCounters(h_proc, ctypes.byref(ioc)):
            sonuc["io_okuma_mb"] = round(ioc.ReadTransferCount / (1024 * 1024), 2)
            sonuc["io_yazma_mb"] = round(ioc.WriteTransferCount / (1024 * 1024), 2)
    except (OSError, AttributeError, ValueError, ctypes.ArgumentError):
        return sonuc
    return sonuc


def kaynak_ozet_metni() -> str:
    """Log kayıtlarında kullanılmak üzere kısa CPU / RAM / I/O özeti üretir."""
    m = kaynak_metrikleri()
    return (
        f"Kullanıcı: {kullanici_bilgisi()} | "
        f"CPU: {m['cpu_sn']:.2f}s | "
        f"RAM: {m['ram_mb']:.1f} MB | "
        f"I/O R/W: {m['io_okuma_mb']:.2f}/{m['io_yazma_mb']:.2f} MB"
    )
