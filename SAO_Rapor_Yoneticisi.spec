# -*- mode: python ; coding: utf-8 -*-
# PyInstaller tanımı (onedir, konsolsuz). Derleme: build_exe.bat
HARIC = [
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
    "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuick3D", "PySide6.Qt3DCore",
    "PySide6.QtMultimedia", "PySide6.QtCharts", "PySide6.QtDataVisualization",
    "PySide6.QtPdf", "PySide6.QtPdfWidgets", "PySide6.QtDesigner", "PySide6.QtBluetooth",
    "tkinter",
]

a = Analysis(
    ["app/main.py"],
    pathex=["."],
    datas=[("assets/logo.png", "assets")],
    excludes=HARIC,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SAO_Rapor_Yoneticisi",
    console=False,
    icon="assets/logo.ico",
)
coll = COLLECT(exe, a.binaries, a.datas, name="SAO_Rapor_Yoneticisi")
