"""Tests for what another app takes (Number Go Up): the game, never the standalone app."""

from __future__ import annotations

import subprocess
import sys
import unittest

EMBEDDED = ("magicallocks.embed", "magicallocks.desktop.vaultbar", "magicallocks.phone.vaultbar",
            "magicallocks.desktop.compendium", "magicallocks.phone.compendium")  # fmt: skip
STANDALONE = ("magicallocks.app", "magicallocks.title", "magicallocks.keeper",
              "magicallocks.settings", "magicallocks.desktop.main", "magicallocks.phone.app",
              "menukit", "settingskit")  # fmt: skip


class EmbedTests(unittest.TestCase):
    def test_the_embedded_game_brings_in_none_of_the_standalone_app(self) -> None:
        imports = "; ".join(f"import {name}" for name in EMBEDDED)
        listing = "print(' '.join(sorted(sys.modules)))"
        script = f"import sys; {imports}; {listing}"
        run = subprocess.run(
            [sys.executable, "-c", script], capture_output=True, text=True, check=True
        )
        loaded = set(run.stdout.split())
        pulled = sorted(name for name in loaded if name.startswith(STANDALONE))
        self.assertEqual(pulled, [])
        self.assertIn("magicallocks.vault", loaded)

    def test_it_names_what_it_holds(self) -> None:
        from magicallocks import embed

        for name in embed.__all__:
            self.assertTrue(hasattr(embed, name), name)
        self.assertEqual(embed.SPEC.name, "Magical Locks")


if __name__ == "__main__":
    unittest.main()
