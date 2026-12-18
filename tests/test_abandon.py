"""Abandoning a Vault of the Ancients: asked first, then its file goes and a new vault begins."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # no windows pop up

from arcadekit.core import STEPS_A_SECOND

from magicallocks.keeper import Keeper, abandonable
from magicallocks.lock import Closed, Lock, Size
from magicallocks.modes import Mode
from magicallocks.palette import DARK
from magicallocks.save import NAME, Save, store
from magicallocks.vault import START, ZONE, Vault
from magicallocks.words import ABANDONED, abandon_question

MIDDLE = (START[0] * ZONE + 30.5, START[1] * ZONE + 30.5)
VAULT = "ancients.standard"


def saved(folder: Path, size: str = VAULT) -> Path:
    """Return a save in ``folder`` with an archive opened (so the vault is open) at ``size``."""
    path = folder / NAME
    store(path, Save(size=size, opened={"archive.standard": 1}, taught=True))
    return path


class KeeperTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.said: list[str] = []
        self.keeper = Keeper(saved(self.folder), DARK, self.said.append)

    def played(self) -> Vault:
        vault = self.keeper.vaults.vault(1, Mode.STANDARD, None)
        vault.point(*MIDDLE, alt=False)
        vault.kept()
        return vault

    def test_abandoning_lets_the_vault_go_and_a_new_one_begins(self) -> None:
        vault = self.played()
        path = self.keeper.vaults.path(Mode.STANDARD)
        self.assertTrue(path.exists())
        self.assertTrue(self.keeper.abandon_vault(vault))
        self.assertFalse(path.exists())
        vault.kept()  # (as its clock would, before the new game replaces it)
        self.assertFalse(path.exists(), "an abandoned vault is no longer kept")
        self.assertEqual(self.keeper.vaults.vault(2, Mode.STANDARD, None).dissipated, set())

    def test_only_a_vault_in_play_can_be_abandoned(self) -> None:
        self.assertFalse(abandonable(None))
        self.assertFalse(abandonable(Lock(1)))
        self.assertFalse(abandonable(Vault(1, Closed(Size.ARCHIVE, 1))))
        over = Vault(1)
        over.end()
        self.assertFalse(abandonable(over))
        self.assertFalse(self.keeper.abandon_vault(Lock(1)))
        self.assertTrue(abandonable(Vault(1)))

    def test_the_question_says_whats_lost_and_that_its_for_good(self) -> None:
        vault = Vault(1, mode=Mode.ZEN)
        vault.ticks = 90 * STEPS_A_SECOND  # (a minute and a half)
        vault.zones[START].cleared = True
        self.assertEqual(
            abandon_question(vault),
            "Abandon this Zen vault? Its 1 cleared zone and 1:30 of play are lost, and a new"
            " vault begins. This can't be undone.",
        )

    def test_a_vault_that_cant_be_let_go_says_so(self) -> None:
        self.played()
        with mock.patch.object(Path, "unlink", side_effect=PermissionError(13, "Denied")):
            self.keeper.vaults.forget(Mode.STANDARD)
        self.assertIn("couldn't be let go", self.said[-1])


class DesktopTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:  # the desktop is optional
            self.skipTest("PySide6 isn't installed")
        from magicallocks.desktop.window import LocksWindow

        self.app = QApplication.instance() or QApplication([])
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.window = LocksWindow(saved(Path(folder.name)), seed=1)
        self.addCleanup(self.window.close)
        self.window.show()
        self.app.processEvents()

    def answer(self, yes: bool) -> bool:
        from PySide6.QtWidgets import QMessageBox

        button = QMessageBox.StandardButton.Yes if yes else QMessageBox.StandardButton.No
        with mock.patch.object(QMessageBox, "question", return_value=button) as asked:
            done = self.window.abandon_vault()
        asked.assert_called_once()
        return done

    def test_the_button_shows_only_while_a_vault_is_played(self) -> None:
        self.assertFalse(self.window.abandon.isHidden())
        self.window.page.pick("trinket.standard")
        self.assertTrue(self.window.abandon.isHidden())
        self.assertFalse(self.window.abandon_vault(), "no vault, nothing asked")

    def test_no_keeps_the_vault_and_yes_begins_a_new_one(self) -> None:
        vault = self.window.page.view.game
        assert isinstance(vault, Vault)
        vault.point(*MIDDLE, alt=False)
        self.assertFalse(self.answer(yes=False))
        self.assertIs(self.window.page.view.game, vault)
        self.assertTrue(self.answer(yes=True))
        fresh = self.window.page.view.game
        self.assertIsInstance(fresh, Vault)
        self.assertIsNot(fresh, vault)
        assert isinstance(fresh, Vault)
        self.assertEqual(fresh.dissipated, set())
        self.assertEqual(self.window.statusBar().currentMessage(), ABANDONED)


class PhoneTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            import flet as ft
        except ImportError:  # the phone's screen is optional on the desktop
            self.skipTest("Flet isn't installed")
        from magicallocks.phone.app import PhoneHost, build

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.page = mock.MagicMock()
        self.page.platform_brightness = ft.Brightness.DARK
        self.screen = build(self.page, saved(self.folder), seed=1)
        host = self.screen.host
        assert isinstance(host, PhoneHost)
        self.host = host

    def test_the_button_shows_only_for_an_open_vault(self) -> None:
        from magicallocks.phone.app import build

        self.assertTrue(self.host.abandon.visible)
        self.host.remember_variant(self.screen.spec, "trinket.standard")
        self.assertFalse(self.host.abandon.visible)
        shut = self.folder / "shut"
        shut.mkdir()
        path = shut / NAME
        store(path, Save(size=VAULT, taught=True))  # (no archive opened yet)
        other = build(self.page, path, seed=1).host
        self.assertFalse(other.abandon.visible)  # type: ignore[attr-defined]

    def test_it_asks_and_abandon_begins_a_new_vault(self) -> None:
        vault = self.screen.play.game
        assert isinstance(vault, Vault)
        vault.point(*MIDDLE, alt=False)
        dialog = self.host.ask_abandon()
        assert dialog is not None
        self.page.show_dialog.assert_called_with(dialog)
        keep_playing, abandon = dialog.actions or []
        keep_playing.on_click(None)  # type: ignore[attr-defined]
        self.assertIs(self.screen.play.game, vault)
        abandon.on_click(None)  # type: ignore[attr-defined]
        fresh = self.screen.play.game
        self.assertIsInstance(fresh, Vault)
        self.assertIsNot(fresh, vault)

    def test_with_no_vault_in_play_nothing_is_asked(self) -> None:
        self.screen.new_game("trinket.standard")
        self.assertIsNone(self.host.ask_abandon())


if __name__ == "__main__":
    unittest.main()
