# -*- mode: python ; coding: utf-8 -*-
# Spec di PyInstaller per il listener del microfono (equivale al vecchio comando
# "--onefile --name listener-linux --collect-all RealtimeSTT/faster_whisper/openwakeword").
import os

from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []
for package in ("RealtimeSTT", "faster_whisper", "openwakeword"):
    pkg_datas, pkg_binaries, pkg_hiddenimports = collect_all(package)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hiddenimports

a = Analysis(
    ["listener.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

# NON impacchettare libasound: la copia del runner di build (Ubuntu) cerca i plugin ALSA in
# /usr/lib/x86_64-linux-gnu/alsa-lib, percorso che su Arch/CachyOS non esiste (li' sono in
# /usr/lib/alsa-lib). Senza i plugin "pipewire"/"pulse", PortAudio non vede nessun microfono.
# Usando la libasound di sistema, i plugin giusti vengono trovati.
EXCLUDED_BINARIES = ("libasound.so",)
a.binaries = [
    entry for entry in a.binaries
    if not os.path.basename(entry[0]).startswith(EXCLUDED_BINARIES)
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="listener-linux",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=True,
)
