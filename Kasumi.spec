# -*- mode: python ; coding: utf-8 -*-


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

excluded_libs = {
    "libxkbcommon.so.0",
    "libfontconfig.so.1",
}

a.binaries = [
    entry
    for entry in a.binaries
    if entry[0] not in excluded_libs
]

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
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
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
