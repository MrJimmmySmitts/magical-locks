"""The Mac test build: made by hand, apart from the releases, with nothing secret in it."""

from __future__ import annotations

import unittest
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parent.parent / ".github" / "workflows"


class MacBuildTests(unittest.TestCase):
    def test_it_runs_apart_from_the_releases(self) -> None:
        text = (WORKFLOWS / "mac.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", text)
        self.assertNotIn("tags:", text, "a busy Mac never holds a release up")
        self.assertNotIn("secrets.", text)
        self.assertNotIn("macos-", (WORKFLOWS / "release.yml").read_text(encoding="utf-8"))

    def test_it_builds_the_disk_image_and_opens_the_game_from_it(self) -> None:
        text = (WORKFLOWS / "mac.yml").read_text(encoding="utf-8")
        for part in ("python tools/build_desktop.py", "path: dist/*.dmg", 'open "$app"'):
            with self.subTest(part):
                self.assertIn(part, text)


if __name__ == "__main__":
    unittest.main()
