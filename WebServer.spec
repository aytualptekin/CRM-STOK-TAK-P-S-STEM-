# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['C:\\Users\\aytu\\Desktop\\School\\kodlama\\Cursor Yeni\\proje\\web_server.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\Users\\aytu\\Desktop\\School\\kodlama\\Cursor Yeni\\proje\\templates', 'templates'), ('C:\\Users\\aytu\\Desktop\\School\\kodlama\\Cursor Yeni\\proje\\static', 'static')],
    hiddenimports=['flask', 'werkzeug', 'jinja2', 'markupsafe', 'itsdangerous', 'click', 'blinker'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='WebServer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
