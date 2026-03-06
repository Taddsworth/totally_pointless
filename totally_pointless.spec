# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

# We use a wildcard to grab everything in the sounds folder
# Format: (Source Folder, Destination Folder inside EXE)
added_files = [
    ('assets/sounds/*.wav', 'assets/sounds'),
]

a = Analysis(
    ['totally_pointless.py'],  # REPLACE with your filename (e.g., game.py)
    pathex=[],
    binaries=[],
    datas=added_files,
    hiddenimports=[],
    hookspath=[],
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
    name='Totally Pointless 3',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    icon='assets/totallyPointless.ico',
)