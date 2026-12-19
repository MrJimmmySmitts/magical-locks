"""Tests for the preview's charms tool: one of each, a vault that reads back, never a real save."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from test_layout import tool

from magicallocks.finds import CHARMS
from magicallocks.modes import Mode
from magicallocks.vaultkeep import VaultFiles


class PreviewCharmsTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / ".preview"
        self.charms: Any = tool("preview_charms")

    def test_every_modes_vault_gets_one_of_each_and_reads_back_sound(self) -> None:
        self.assertEqual(self.charms.main({"MAGICALLOCKS_HOME": str(self.folder)}), 0)
        said: list[str] = []
        files = VaultFiles(self.folder, said.append)
        for mode in Mode:
            vault = files.vault(2, mode, None)
            self.assertEqual(dict(vault.hoard.charms), dict.fromkeys(CHARMS, 1), mode)
        self.assertEqual(said, [], "nothing damaged")
        self.charms.give_charms(self.folder)
        again = VaultFiles(self.folder, said.append).vault(2, Mode.STANDARD, None)
        self.assertEqual(again.hoard.charms[CHARMS[-1]], 2, "one more each time")

    def test_it_refuses_any_folder_but_the_previews(self) -> None:
        real = str(self.folder.parent / "MagicalLocks")
        for environ in ({}, {"MAGICALLOCKS_HOME": ""}, {"MAGICALLOCKS_HOME": real}):
            self.assertEqual(self.charms.main(environ), 1)
        self.assertFalse(self.folder.exists())
        self.assertEqual(list(self.folder.parent.iterdir()), [], "nothing written")


if __name__ == "__main__":
    unittest.main()
