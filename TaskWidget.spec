# -*- mode: python ; coding: utf-8 -*-

EXCLUDED_MODULES = [
    # Build/packaging tools not needed at runtime
    'setuptools',
    'distutils',
    'wheel',
    'tomli',
    'jaraco',
    'more_itertools',
    # Unused PyQt6 modules
    'PyQt6.QtNetwork',
    'PyQt6.QtSvg',
    'PyQt6.QtSvgWidgets',
    'PyQt6.QtOpenGL',
    'PyQt6.QtOpenGLWidgets',
    'PyQt6.QtMultimedia',
    'PyQt6.QtMultimediaWidgets',
    'PyQt6.QtQml',
    'PyQt6.QtQuick',
    'PyQt6.QtQuickWidgets',
    'PyQt6.QtSql',
    'PyQt6.QtXml',
    'PyQt6.QtPrintSupport',
    'PyQt6.QtDBus',
    'PyQt6.QtTest',
    # Unused stdlib modules
    'tkinter',
    'unittest',
    'pydoc',
    'doctest',
    'pdb',
    'bdb',
    'turtle',
    'ftplib',
    'imaplib',
    'poplib',
    'smtplib',
    'xmlrpc',
    # Unused optional APScheduler backends
    'twisted',
    'tornado',
    'gevent',
    'sqlalchemy',
    'redis',
    'pymongo',
    'kazoo',
    'rethinkdb',
    'etcd3',
]

# Qt binaries/plugins unused by this 2D QWidget app
EXCLUDED_BINARY_SUBSTRINGS = (
    'opengl32sw.dll',
    'qt6network.dll',
    'qt6svg.dll',
    'qsvgicon.dll',
    'qsvg.dll',
    'qtiff.dll',
    'qjpeg.dll',
    'qwebp.dll',
    'qicns.dll',
    'qtga.dll',
    'qwbmp.dll',
    'qgif.dll',
    'qoffscreen.dll',
    'qminimal.dll',
    'qtuiotouchplugin.dll',
    'plugins/networkinformation/',
    'plugins/tls/',
)

# Duplicate VC++ runtime DLL filenames sometimes shipped in both root and PyQt6/Qt6/bin
DEDUP_VC_DLLS = {
    'msvcp140.dll',
    'msvcp140_1.dll',
    'msvcp140_2.dll',
    'vcruntime140.dll',
    'vcruntime140_1.dll',
}


def _norm(path: str) -> str:
    return path.replace('\\', '/').lower()


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['winotify'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDED_MODULES,
    noarchive=False,
    optimize=0,
)

# Identify root-level VC++ DLLs so we only drop duplicate copies inside PyQt6/Qt6/bin/
root_vc_dlls = {
    _norm(entry[0])
    for entry in a.binaries
    if '/' not in _norm(entry[0]) and _norm(entry[0]) in DEDUP_VC_DLLS
}

a.binaries = [
    entry for entry in a.binaries
    if not any(s in _norm(entry[0]) for s in EXCLUDED_BINARY_SUBSTRINGS)
    and not (
        'pyqt6/qt6/bin/' in _norm(entry[0])
        and _norm(entry[0]).rsplit('/', 1)[-1] in root_vc_dlls
    )
]

# Drop bundled Qt translation .qm files (keep tzdata for APScheduler/zoneinfo)
a.datas = [
    entry for entry in a.datas
    if 'pyqt6/qt6/translations/' not in _norm(entry[0])
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='TaskWidget',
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
