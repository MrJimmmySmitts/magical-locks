"""Build Magical Locks' desktop downloads for this machine: ``python tools/build_desktop.py``.

PyInstaller makes ``dist/MagicalLocks/`` (packaging/magicallocks.spec), the built game checks
itself (``--smoke-test``: :mod:`magicallocks.desktop.smoke`), and this packs it:

- Windows: ``MagicalLocks-<version>-setup.exe``, the installer (Inno Setup;
  packaging/windows/magicallocks.iss), and ``-windows.zip``.
- Linux: ``-linux.tar.gz``.

The archives are to unpack anywhere, and run ``MagicalLocks`` inside. The save is kept in the
user's own data folder, not beside the program.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
BUNDLE = DIST / "MagicalLocks"
WINDOWS = sys.platform == "win32"
SMOKE_SECONDS = 120


def project_version() -> str:
    """Return the version in pyproject.toml, such as ``0.1.0``."""
    with (ROOT / "pyproject.toml").open("rb") as stream:
        return str(tomllib.load(stream)["project"]["version"])


def find_iscc() -> str | None:
    """Return Inno Setup's compiler: on PATH, or where its installer puts it."""
    found = shutil.which("iscc")
    if found:
        return found
    for variable, inside in (("ProgramFiles(x86)", ""), ("LOCALAPPDATA", "Programs")):
        program = Path(os.environ.get(variable, "")) / inside / "Inno Setup 6" / "ISCC.exe"
        if program.is_file():
            return str(program)
    return None


def smoke_test() -> None:
    """Have the built game check itself; stop the build if it can't."""
    program = BUNDLE / ("MagicalLocks.exe" if WINDOWS else "MagicalLocks")
    with tempfile.TemporaryDirectory() as folder:
        environ = {**os.environ, "MAGICALLOCKS_HOME": folder}
        if not WINDOWS:  # (GitHub's Linux machines have no screen)
            environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        report = Path(folder) / "smoke.txt"
        status = subprocess.run(
            [str(program), "--smoke-test", str(report)],
            env=environ,
            timeout=SMOKE_SECONDS,
            check=False,
        ).returncode
        said = report.read_text(encoding="utf-8") if report.exists() else "it wrote no report"
    if status:
        raise SystemExit(f"The built game failed its smoke test ({status}):\n{said}")
    print("The built game passed its smoke test.")


def main() -> int:
    iscc = find_iscc() if WINDOWS else None
    if WINDOWS and iscc is None:
        print("Inno Setup makes the installer: winget install JRSoftware.InnoSetup")
        return 1
    spec = ROOT / "packaging" / "magicallocks.spec"
    built = subprocess.call(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(spec)], cwd=ROOT
    )
    if built:
        return built
    smoke_test()
    version = project_version()
    name = f"MagicalLocks-{version}-{'windows' if WINDOWS else 'linux'}"
    archive = shutil.make_archive(
        str(DIST / name), "zip" if WINDOWS else "gztar", root_dir=DIST, base_dir=BUNDLE.name
    )
    print(f"Built {archive}")
    if iscc:
        script = ROOT / "packaging" / "windows" / "magicallocks.iss"
        folders = [f"/DSourceDir={BUNDLE}", f"/DOutputDir={DIST}"]
        subprocess.run([iscc, "/Q", f"/DAppVersion={version}", *folders, str(script)], check=True)
        print(f"Built {DIST / f'MagicalLocks-{version}-setup.exe'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
