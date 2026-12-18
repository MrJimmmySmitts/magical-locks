"""Keeping the vault between sessions: when it's handed over, and the files it's kept in."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from magicallocks.arcanist import Arcanist
from magicallocks.levels import make_lock
from magicallocks.lock import Closed, Size
from magicallocks.modes import Mode
from magicallocks.vault import CLOCK_STEPS, KEEP_STEPS, START, ZONE, ZONE_TRAPS, Vault
from magicallocks.vaultkeep import VaultFiles
from magicallocks.vaultuse import abandon

MIDDLE = (START[0] * ZONE + 30, START[1] * ZONE + 30)


class CadenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.handed: list[int] = []
        self.vault = Vault(1, keep=lambda vault: self.handed.append(vault.ticks))

    def test_a_change_is_kept_once_a_second_has_passed_and_not_again_till_the_next(self) -> None:
        self.vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
        self.assertEqual(self.handed, [], "not at every touch")
        for _step in range(3 * KEEP_STEPS):
            self.vault.step()
        self.assertEqual(self.handed, [KEEP_STEPS], "once, and nothing since has changed")

    def test_while_its_played_its_kept_for_its_clock_changed_or_not(self) -> None:
        self.vault.start()
        for _step in range(2 * CLOCK_STEPS):
            self.vault.step()
        self.assertEqual(self.handed, [CLOCK_STEPS, 2 * CLOCK_STEPS])

    def test_a_cleared_zone_is_kept_at_the_next_step(self) -> None:
        vault = self.vault
        vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
        for _step in range(KEEP_STEPS):
            vault.step()
        self.handed.clear()
        for cell in vault.zone_cells(START):
            if cell not in vault.traps:
                vault.dissipate(cell)
        vault.step()
        self.assertEqual(len(self.handed), 1)

    def test_the_traps_left_are_the_zone_last_touched(self) -> None:
        vault = self.vault
        vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
        self.assertEqual(vault.traps_left, ZONE_TRAPS)
        charged = next(c for c in vault.zone_cells(START) if c not in vault.dissipated)
        vault.point(charged[0] + 0.5, charged[1] + 0.5, alt=True)
        self.assertEqual(vault.traps_left, ZONE_TRAPS - 1)
        vault.seals.add((0, 0))  # (a seal in another zone: not this one's)
        self.assertEqual(vault.traps_left, ZONE_TRAPS - 1)


class FileTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.said: list[str] = []
        self.files = VaultFiles(self.folder, self.said.append)

    def played(self, mode: Mode = Mode.STANDARD) -> Vault:
        vault = self.files.vault(3, mode, None)
        vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
        vault.kept()
        return vault

    def test_a_vault_is_kept_in_its_modes_file_and_brought_back(self) -> None:
        vault = self.played()
        self.assertTrue(self.files.path(Mode.STANDARD).exists())
        self.assertFalse(self.files.path(Mode.ZEN).exists())
        back = self.files.vault(99, Mode.STANDARD, None)
        self.assertEqual((back.seed, back.dissipated), (3, vault.dissipated))
        self.assertEqual(self.files.vault(99, Mode.ZEN, None).dissipated, set(), "a new one")
        self.assertEqual(self.said, [])

    def test_a_vault_brought_back_is_kept_as_it_changes(self) -> None:
        self.played()
        back = self.files.vault(99, Mode.STANDARD, None)
        stone = next(c for c in back.zone_cells(START) if c not in back.dissipated
                     and c not in back.traps)  # fmt: skip
        back.point(stone[0] + 0.5, stone[1] + 0.5, alt=False)
        back.kept()
        self.assertIn(stone, self.files.vault(99, Mode.STANDARD, None).dissipated)

    def test_a_damaged_file_is_put_aside_and_a_new_vault_begins(self) -> None:
        path = self.files.path(Mode.HARDCORE)
        path.parent.mkdir(parents=True, exist_ok=True)
        for damage in (
            '{"version": 1, "seed": 1, "uncovered": [[0, 0]]}',
            "not json",
            "x" * 3_000_000,
        ):
            path.write_text(damage, encoding="utf-8")
            vault = self.files.vault(5, Mode.HARDCORE, None)
            self.assertEqual((vault.seed, vault.dissipated), (5, set()))
            self.assertTrue(path.with_name(path.name + ".damaged").exists(), "never deleted")
            self.assertFalse(path.exists())
        self.assertEqual(len(self.said), 3)
        self.assertIn("damaged", self.said[0])

    def test_an_opened_vault_lets_its_file_go(self) -> None:
        vault = self.played()
        vault.won = True
        vault.kept()
        self.assertFalse(self.files.path(Mode.STANDARD).exists())

    def test_a_vault_not_yet_open_is_neither_read_nor_kept(self) -> None:
        self.played()
        shut = self.files.vault(8, Mode.STANDARD, Closed(Size.ARCHIVE, 1))
        self.assertEqual((shut.seed, shut.dissipated), (8, set()))
        shut.kept()
        self.assertEqual(self.files.vault(1, Mode.STANDARD, None).seed, 3, "the kept one stays")

    def test_a_vault_that_cant_be_written_says_so(self) -> None:
        files = VaultFiles(self.folder / "save.json", self.said.append)  # (a folder in a file)
        (self.folder / "save.json").write_text("{}", encoding="utf-8")
        vault = files.vault(3, Mode.STANDARD, None)
        self.said.clear()  # (on Linux, reading it says so too)
        vault.kept()
        self.assertEqual(len(self.said), 1)
        self.assertIn("couldn't be kept", self.said[0])

    def test_the_games_keeper_keeps_vaults_beside_the_save(self) -> None:
        from magicallocks.keeper import Keeper
        from magicallocks.palette import DARK
        from magicallocks.save import NAME
        from magicallocks.spec import SPEC

        keeper = Keeper(self.folder / NAME, DARK, self.said.append)
        vaults = keeper.player(SPEC).vaults
        assert isinstance(vaults, VaultFiles)
        self.assertEqual(vaults.path(Mode.STANDARD), self.folder / "vault-standard.json")

    def test_a_vault_that_cant_be_read_says_so_and_a_new_one_begins(self) -> None:
        for error in (NotADirectoryError(20, "Not a directory"), PermissionError(13, "Denied")):
            self.said.clear()
            with mock.patch.object(Path, "stat", side_effect=error):
                vault = self.files.vault(4, Mode.STANDARD, None)
            self.assertEqual((vault.seed, vault.dissipated), (4, set()))
            self.assertEqual(len(self.said), 1)
            self.assertIn("couldn't be read", self.said[0])

    def test_make_lock_brings_back_the_arcanists_vault(self) -> None:
        vault = self.played(Mode.ZEN)
        arcanist = Arcanist({"archive": 1}, self.files)
        back = make_lock(42, "ancients.zen", arcanist)
        assert isinstance(back, Vault)
        self.assertEqual(back.dissipated, vault.dissipated)
        self.assertIs(back.mode, Mode.ZEN)
        self.assertIsInstance(make_lock(42, "ancients.zen", Arcanist({"archive": 1})), Vault)


if __name__ == "__main__":
    unittest.main()


class CollectionTests(unittest.TestCase):
    def test_relics_found_in_a_kept_vault_join_the_collection_for_good(self) -> None:
        from magicallocks.keeper import Keeper
        from magicallocks.palette import DARK
        from magicallocks.save import NAME, read

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / NAME
        keeper = Keeper(path, DARK, lambda _said: None)
        vault = keeper.vaults.vault(1, Mode.STANDARD, None)
        relic = next(s for s, f in vault.hoard.layout.finds.items() if f.relic)
        vault.hoard.find(relic)
        vault.kept()
        key = vault.hoard.layout.finds[relic].relic
        self.assertEqual(read(path).relics, [key])
        abandon(vault, keeper.vaults)
        self.assertEqual(read(path).relics, [key], "abandoning the vault keeps its relics")
        keeper.collect({key})
        self.assertEqual(read(path).relics, [key], "never twice")
