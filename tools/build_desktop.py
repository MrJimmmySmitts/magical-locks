"""Build Magical Locks' desktop download for this machine: ``python tools/build_desktop.py``.

PyInstaller makes ``dist/MagicalLocks/`` (packaging/magicallocks.spec), and this packs it as
``dist/MagicalLocks-<version>-windows.zip`` on Windows, or ``-linux.tar.gz`` on Linux:
unpack anywhere and run ``MagicalLocks`` inside. No installer: the save is kept in the
user's own data folder, not beside the program.
"""

import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"


def project_version() -> str:
    """Return the version in pyproject.toml, such as ``0.1.0``."""
    with (ROOT / "pyproject.toml").open("rb") as stream:
        return str(tomllib.load(stream)["project"]["version"])


def main() -> int:
    spec = ROOT / "packaging" / "magicallocks.spec"
    built = subprocess.call(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(spec)], cwd=ROOT
    )
    if built:
        return built
    windows = sys.platform == "win32"
    name = f"MagicalLocks-{project_version()}-{'windows' if windows else 'linux'}"
    archive = shutil.make_archive(
        str(DIST / name), "zip" if windows else "gztar", root_dir=DIST, base_dir="MagicalLocks"
    )
    print(f"Built {archive}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
