# PyInstaller spec: `pyinstaller daily-dutch.spec` builds dist/Daily Dutch(.app).
# The curriculum is bundled read-only; learner data lives in the per-user data directory.
# -*- mode: python ; coding: utf-8 -*-

import os
import sys
from runpy import run_path

a = Analysis(
    ["main.py"],
    datas=[(os.path.join(SPECPATH, "..", "curriculum"), "curriculum")],
    hiddenimports=["yaml"],
    excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.Qt3DCore"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Daily Dutch",
    console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Daily Dutch")

if sys.platform == "darwin":
    app_version = run_path(os.path.join(SPECPATH, "src", "__init__.py"))["__version__"]
    app = BUNDLE(
        coll,
        name="Daily Dutch.app",
        bundle_identifier="com.kurareo.dailydutch",
        version=app_version,
        info_plist={"NSHighResolutionCapable": True},
    )
