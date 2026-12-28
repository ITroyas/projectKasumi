# -*- mode: python ; coding: utf-8 -*-

import subprocess
import sys
import tomllib
from pathlib import Path

is_macos = sys.platform == "darwin"

a = Analysis(
    ['kasumi/__main__.py'],
    pathex=[],
    binaries=[],
    datas=[('assets', 'assets'), ('config.toml', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

if sys.platform.startswith("linux"):
    excluded_libs = {"libxkbcommon.so.0", "libfontconfig.so.1"}
    a.binaries = [entry for entry in a.binaries if entry[0] not in excluded_libs]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Kasumi',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=not is_macos,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch="arm64" if is_macos else None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Kasumi',
)

if is_macos:
    with (Path(SPECPATH) / "pyproject.toml").open("rb") as stream:
        version = tomllib.load(stream)["project"]["version"]

    source = Path(SPECPATH) / "assets/sprites/idle/00.png"
    iconset = Path(workpath) / "Kasumi.iconset"
    iconset.mkdir(exist_ok=True)
    for size in (16, 32, 128, 256, 512):
        for scale, suffix in ((1, ""), (2, "@2x")):
            pixels = str(size * scale)
            output = iconset / f"icon_{size}x{size}{suffix}.png"
            subprocess.run(
                ["sips", "-z", pixels, pixels, source, "--out", output],
                check=True,
            )
    icon = Path(workpath) / "Kasumi.icns"
    subprocess.run(["iconutil", "-c", "icns", iconset, "-o", icon], check=True)

    app = BUNDLE(
        coll,
        name="Kasumi.app",
        icon=str(icon),
        bundle_identifier="com.itroyas.kasumi",
        version=version,
        info_plist={"LSUIElement": True, "CFBundleVersion": version},
    )
