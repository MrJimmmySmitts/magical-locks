# PyInstaller spec for Magical Locks on the desktop: one folder, windowed.
#
# Build with tools/build_desktop.py (it runs this, then packs the folder).

from pathlib import Path

ROOT = Path(SPECPATH).parent  # noqa: F821 - PyInstaller defines SPECPATH
NAME = "MagicalLocks"

# The phone's screen and the build tools never run on the desktop.
EXCLUDES = ["magicallocks.phone", "flet", "flet_desktop", "PIL", "tkinter", "unittest", "pydoc"]

analysis = Analysis(  # noqa: F821
    [str(ROOT / "MagicalLocks.pyw")],
    pathex=[str(ROOT / "src")],
    excludes=EXCLUDES,
    noarchive=False,
)


def needed(entry) -> bool:
    """Leave out Qt's software OpenGL (widgets don't use OpenGL) and its translations."""
    destination = entry[0].replace("\\", "/")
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
