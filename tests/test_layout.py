"""Tests for how the game is put together: no toolkit in its core, and the builds' versions."""

from __future__ import annotations

import ast
import importlib.util
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "src" / "magicallocks"
TOOLKITS = {"desktop": ("PySide6", "arcadeshell.qt", "sketchkit.qt"),
            "phone": ("flet", "arcadeshell.flet", "sketchkit.flet")}  # fmt: skip


def imports(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
        elif isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
    return found


def tool(name: str) -> object:
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LayoutTests(unittest.TestCase):
    def test_only_the_apps_use_a_toolkit(self) -> None:
        for path in sorted(PACKAGE.rglob("*.py")):
            part = path.relative_to(PACKAGE).parts[0]
            for name in imports(path):
                for home, toolkits in TOOLKITS.items():
                    if name.startswith(toolkits):
                        self.assertEqual(part, home, f"{path.name} imports {name}")

    def test_it_stands_alone(self) -> None:
        for path in sorted(PACKAGE.rglob("*.py")):
            self.assertFalse(
                any(name.startswith("numbergoup") for name in imports(path)), path.name
            )

    def test_the_versions_agree(self) -> None:
        def version(path: Path) -> str:
            with path.open("rb") as stream:
                return str(tomllib.load(stream)["project"]["version"])

        self.assertEqual(
            version(ROOT / "pyproject.toml"), version(ROOT / "mobile" / "pyproject.toml")
        )

    def test_the_libraries_are_pinned_to_one_kits_tag(self) -> None:
        lines = (ROOT / "requirements" / "libs.txt").read_text(encoding="utf-8").splitlines()
        tags = {line.split("@")[2].split("#")[0] for line in lines if "alloworld-kits@" in line}
        with (ROOT / "pyproject.toml").open("rb") as stream:
            declared = tomllib.load(stream)["project"]["dependencies"]
        self.assertEqual(len(tags), 1, tags)
        self.assertTrue(all(tag in line for line in declared for tag in tags))


class AndroidBuildTests(unittest.TestCase):
    def test_the_build_number_grows_with_the_version(self) -> None:
        build = tool("build_android")
        numbers = [build.build_number(v) for v in ("0.1.0", "0.1.1", "0.2.0", "1.0.0")]  # type: ignore[attr-defined]
        self.assertEqual(numbers, sorted(numbers))
        self.assertEqual(numbers[0], 100)

    def test_a_release_build_needs_every_signing_setting(self) -> None:
        build = tool("build_android")
        self.assertIn("Set", build.signing_problem({}))  # type: ignore[attr-defined]
        settings = dict.fromkeys(build.SIGNING_SETTINGS, "x")  # type: ignore[attr-defined]
        settings["FLET_ANDROID_SIGNING_KEY_STORE"] = str(ROOT / "no-such.jks")
        self.assertIn("keystore", build.signing_problem(settings))  # type: ignore[attr-defined]
        settings["FLET_ANDROID_SIGNING_KEY_STORE"] = str(ROOT / "pyproject.toml")  # (any file)
        self.assertEqual(build.signing_problem(settings), "")  # type: ignore[attr-defined]


if __name__ == "__main__":
    unittest.main()
