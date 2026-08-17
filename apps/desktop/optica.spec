# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec — builds a copyable OpticaStudio.app (same pattern as OpticMask)."""

from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules

block_cipher = None
root = Path(SPECPATH).resolve().parents[1]

datas = [
    (str(root / "apps" / "studio" / "static"), "apps/studio/static"),
    (str(root / "validation"), "validation"),
]

binaries = []
hidden = []

for pkg in (
    "optiland",
    "matplotlib",
    "scipy",
    "numpy",
    "sklearn",
    "prysm",
    "numba",
    "llvmlite",
    "uvicorn",
    "fastapi",
    "starlette",
    "anyio",
    "pydantic",
    "webview",
    "vtk",
):
    try:
        collected = collect_all(pkg)
        datas += collected[0]
        binaries += list(collected[1])
        hidden += collected[2]
    except Exception:
        hidden += collect_submodules(pkg)

hidden += collect_submodules("optical_core")
hidden += collect_submodules("adapters")
hidden += collect_submodules("ml")
hidden += collect_submodules("apps")

a = Analysis(
    [str(root / "apps" / "desktop" / "run_app.py")],
    pathex=[str(root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden
    + [
        "apps.studio.api",
        "apps.desktop.run_app",
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        "pkg_resources",
        "setuptools",
        "yaml",
        "joblib",
        "vtk",
        "vtkmodules",
        "vtkmodules.all",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["torch", "IPython", "notebook", "pytest", "tkinter"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="OpticaStudio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=True,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="OpticaStudio",
)

icon = root / "apps" / "desktop" / "AppIcon.icns"
if not icon.is_file():
    icon = None

app = BUNDLE(
    coll,
    name="OpticaStudio.app",
    icon=str(icon) if icon else None,
    bundle_identifier="ai.optica.studio",
    info_plist={
        "CFBundleName": "Optica Studio",
        "CFBundleDisplayName": "Optica Studio",
        "CFBundleShortVersionString": "0.2.0",
        "CFBundleVersion": "0.2.0",
        "NSHighResolutionCapable": True,
        "LSUIElement": False,
        "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True},
    },
)
