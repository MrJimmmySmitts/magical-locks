# PyInstaller spec for Magical Locks on the desktop: one folder, windowed; on macOS, that
# folder made into an app (Magical Locks.app).
#
# Build with tools/build_desktop.py (it runs this, then packs the folder).

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(SPECPATH).parent  # noqa: F821 - PyInstaller defines SPECPATH
NAME = "MagicalLocks"
APP_NAME = "Magical Locks"

# The phone's screen and the build tools never run on the desktop.
EXCLUDES = ["magicallocks.phone", "flet", "flet_desktop", "PIL", "tkinter", "unittest", "pydoc"]
WINDOWS = sys.platform == "win32"
if WINDOWS:  # (the game is offline: nothing in it needs OpenSSL, and hashlib does without)
    EXCLUDES += ["ssl", "_ssl", "_hashlib", "PySide6.QtNetwork"]

# What Qt brings that the game doesn't use, on Windows, where the download is to be small
# enough to send to a friend (Discord takes 20 MB): networking and its encryption, SVG and
# PDF, the picture formats the game has none of (PNG is built in), other ways to draw a
# window, and the C runtime that Windows 10 and later have themselves.
UNUSED = re.compile(
    r"(^|/)(libcrypto|libssl|Qt6Network|QtNetwork|Qt6Svg|Qt6Pdf|ucrtbase|api-ms-win-)"
    r"|/plugins/(tls|networkinformation|generic|iconengines)/"
    r"|/platforms/(qdirect2d|qminimal)"
    r"|/imageformats/(?!qico)",
    re.IGNORECASE,
)

analysis = Analysis(  # noqa: F821
    [str(ROOT / "MagicalLocks.pyw")],
    pathex=[str(ROOT / "src")],
    datas=[(str(ROOT / "src" / "magicallocks" / "tester-form.html"), "magicallocks")],
    excludes=EXCLUDES,
    noarchive=False,
)


def needed(entry) -> bool:
    """Leave out Qt's software OpenGL (widgets don't use OpenGL), its translations, and
    on Windows the rest that's unused.
    """
    destination = entry[0].replace("\\", "/")
    if WINDOWS and UNUSED.search(destination):
        return False
    return "opengl32sw" not in destination and "/translations/" not in destination


analysis.binaries = [entry for entry in analysis.binaries if needed(entry)]
analysis.datas = [entry for entry in analysis.datas if needed(entry)]
pyz = PYZ(analysis.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name=NAME,
    console=False,
    upx=False,  # UPX-packed files upset antivirus programs
)
collected = COLLECT(  # noqa: F821
    exe,
    analysis.binaries,
    analysis.datas,
    name=NAME,
    upx=False,
)

if sys.platform == "darwin":
    with (ROOT / "pyproject.toml").open("rb") as stream:
        VERSION = tomllib.load(stream)["project"]["version"]
    BUNDLE(  # noqa: F821
        collected,
        name=f"{APP_NAME}.app",
        bundle_identifier="com.alloworld.magicallocks",
        version=VERSION,
        info_plist={
            "CFBundleName": APP_NAME,
            "CFBundleDisplayName": APP_NAME,
            "CFBundleShortVersionString": VERSION,
            "CFBundleVersion": VERSION,
            "LSApplicationCategoryType": "public.app-category.puzzle-games",
            "LSMinimumSystemVersion": "12.0",  # Qt 6.8's oldest macOS
            "NSHighResolutionCapable": True,
            "NSRequiresAquaSystemAppearance": False,  # dark mode's title bar too
            "NSHumanReadableCopyright": "Copyright (C) 2026 AlloWorld",
        },
    )
