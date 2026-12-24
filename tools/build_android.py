"""Build Magical Locks' Android APK: ``python tools/build_android.py [--release] [--aab] [arch...]``.

It copies the game and its libraries (wherever they're installed: the pinned tag, or
editable from alloworld-kits) into ``mobile/src`` beside ``main.py``, less any Qt, then
runs ``flet build``. ``--copy-only`` stops after copying (``task phone`` runs the
phone's screen on the desktop from there). ``--release`` signs it with the upload key
named by the ``FLET_ANDROID_SIGNING_*`` settings; without it the APK is debug-signed,
which a phone installs all the same. On Windows, run it in an administrator's
PowerShell: Flutter makes symlinks.
"""

import importlib.util
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOBILE = ROOT / "mobile"
PACKAGES = (
    "magicallocks",
    "arcadekit",
    "sketchkit",
    "settingskit",
    "menukit",
    "hudkit",
    "arcadeshell",
    "savekit",
    "recordkit",
)
LEFT_OUT = shutil.ignore_patterns("__pycache__", "*.pyc", "qt", "desktop")
ARCHES = {"arm64-v8a", "armeabi-v7a", "x86_64"}
RELEASE, AAB, COPY_ONLY = "--release", "--aab", "--copy-only"
OWN_FLAGS = {RELEASE, AAB, COPY_ONLY}
SIGNING_SETTINGS = (
    "FLET_ANDROID_SIGNING_KEY_STORE",
    "FLET_ANDROID_SIGNING_KEY_ALIAS",
    "FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD",
    "FLET_ANDROID_SIGNING_KEY_PASSWORD",
)


def project_version() -> str:
    """Return the version in pyproject.toml, such as ``0.1.0``."""
    with (ROOT / "pyproject.toml").open("rb") as stream:
        return str(tomllib.load(stream)["project"]["version"])


def build_number(version: str) -> int:
    """Return Android's whole-number version for ``x.y.z``: it must grow with each release."""
    major, minor, patch = (int(part) for part in version.split(".")[:3])
    return major * 10000 + minor * 100 + patch


def signing_problem(environ: dict[str, str]) -> str:
    """Return what's missing for a release build ('' if nothing)."""
    missing = [name for name in SIGNING_SETTINGS if not environ.get(name)]
    if missing:
        return "Set " + ", ".join(missing) + " first."
    if not Path(environ["FLET_ANDROID_SIGNING_KEY_STORE"]).is_file():
        return "FLET_ANDROID_SIGNING_KEY_STORE doesn't point at a keystore file."
    return ""


def copy_packages() -> None:
    """Copy the game and its libraries into mobile/src, as installed, less any Qt."""
    for name in PACKAGES:
        spec = importlib.util.find_spec(name)
        if spec is None or not spec.submodule_search_locations:
            raise SystemExit(f"{name} isn't installed: run task setup first.")
        source = Path(next(iter(spec.submodule_search_locations)))
        target = MOBILE / "src" / name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source, target, ignore=LEFT_OUT)


def main(arguments: list[str]) -> int:
    copy_packages()
    if COPY_ONLY in arguments:
        return 0
    release = RELEASE in arguments
    if release:
        problem = signing_problem(dict(os.environ))
        if problem:
            print(problem, file=sys.stderr)
            return 2
    target = "aab" if AAB in arguments else "apk"
    arches = [a for a in arguments if a in ARCHES]
    extra = [a for a in arguments if a not in ARCHES and a not in OWN_FLAGS]
    version = project_version()
    command = [
        "flet", "build", target, str(MOBILE), "--yes",
        "--build-version", version, "--build-number", str(build_number(version)),
        *extra,
    ]  # fmt: skip
    if arches:
        command += ["--arch", *arches]
    print(" ".join(command), "(release-signed)" if release else "(debug-signed)", flush=True)
    return subprocess.call(command, cwd=MOBILE)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
