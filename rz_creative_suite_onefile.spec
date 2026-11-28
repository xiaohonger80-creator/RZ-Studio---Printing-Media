# -*- mode: python ; coding: utf-8 -*-
# Single-File (Onefile) Spec for RZ Creative & Media Studio
# Produces a self-contained RZ_Studio_Portable.exe (safe to send over Telegram / USB)

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

added_files = [
    ('version.json', '.'),
    ('rz_creative_suite/shared/theme.qss', 'rz_creative_suite/shared'),
    ('rz_creative_suite/assets/outfits/*', 'rz_creative_suite/assets/outfits'),
    ('rz_creative_suite/assets/stickers/*', 'rz_creative_suite/assets/stickers'),
    ('rz_creative_suite/assets/branding/*', 'rz_creative_suite/assets/branding'),
    ('rz_creative_suite/assets/templates/*', 'rz_creative_suite/assets/templates'),
    ('rz_creative_suite/assets/fonts/*', 'rz_creative_suite/assets/fonts'),
]

hidden_imports = [
    'PyQt5',
    'PyQt5.QtCore',
    'PyQt5.QtGui',
    'PyQt5.QtWidgets',
    'PIL',
    'PIL.Image',
    'PIL.ImageDraw',
    'PIL.ImageFilter',
    'PIL.ImageEnhance',
    'cv2',
    'numpy',
    'reportlab',
    'pypdf',
    'qrcode',
    'barcode',
    'pandas',
    'openpyxl',
    'yt_dlp',
    'psutil',
    'requests',
    'rz_creative_suite.shared.updater',
    'rz_creative_suite.shared.offline_engines',
    'rz_creative_suite.shared.enhance_worker',
    'rz_creative_suite.modules.picsart_editor.fx_engine',
]

a = Analysis(
    ['rz_creative_suite/main.py'],
    pathex=['.'],
    binaries=[],
    datas=added_files,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='RZ_Studio_Portable',
    icon='rz_creative_suite/assets/branding/rz_logo.png',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
