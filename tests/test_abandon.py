"""Abandoning a Vault of the Ancients: asked first, then its file goes and a new vault begins."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # no windows pop up

from arcadekit.core import STEPS_A_SECOND

from magicallocks.finds import Kind
from magicallocks.keeper import Keeper
from magicallocks.lock import Closed, Lock, Size
from magicallocks.modes import Mode
from magicallocks.palette import DARK
from magicallocks.save import NAME, Save, store
from magicallocks.vault import START, ZONE, Vault
from magicallocks.vaultuse import abandon, in_play
from magicallocks.vaultwords import SCRYING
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
        self.assertTrue(abandon(vault, self.keeper.vaults))
        self.assertFalse(path.exists())
        vault.kept()  # (as its clock would, before the new game replaces it)
        self.assertFalse(path.exists(), "an abandoned vault is no longer kept")
        self.assertEqual(self.keeper.vaults.vault(2, Mode.STANDARD, None).dissipated, set())

    def test_only_a_vault_in_play_can_be_abandoned(self) -> None:
        self.assertFalse(in_play(None))
        self.assertFalse(in_play(Lock(1)))
        self.assertFalse(in_play(Vault(1, Closed(Size.ARCHIVE, 1))))
        over = Vault(1)
        over.end()
        self.assertFalse(in_play(over))
        self.assertFalse(abandon(Lock(1), self.keeper.vaults))
        self.assertTrue(in_play(Vault(1)))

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
        from arcadeshell.qt.app import GameWindow

        from magicallocks.desktop.main import DESKTOP
        from magicallocks.desktop.vaultbar import VaultButtons

        self.app = QApplication.instance() or QApplication([])
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.window = GameWindow(DESKTOP, saved(Path(folder.name)), seed=1)
        self.addCleanup(self.window.close)
        self.window.show()
        self.app.processEvents()
        self.window.play()  # (from the title menu)
        host = self.window.host
        assert isinstance(host, Keeper)
        bar = host.bar
        assert isinstance(bar, VaultButtons)
        self.bar = bar

    def answer(self, yes: bool) -> bool:
        from PySide6.QtWidgets import QMessageBox

        button = QMessageBox.StandardButton.Yes if yes else QMessageBox.StandardButton.No
        with mock.patch.object(QMessageBox, "question", return_value=button) as asked:
            done = self.bar.abandon_vault()
        asked.assert_called_once()
        return done

    def test_the_button_shows_only_while_a_vault_is_played(self) -> None:
        self.assertFalse(self.bar.abandon.isHidden())
        self.window.page.pick("trinket.standard")
        self.assertTrue(self.bar.abandon.isHidden())
        self.assertFalse(self.bar.abandon_vault(), "no vault, nothing asked")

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

    def test_charms_show_beside_abandon_and_the_pop_up_lists_them(self) -> None:
        from PySide6.QtWidgets import QMessageBox

        vault = self.window.page.view.game
        assert isinstance(vault, Vault)
        vault.point(*MIDDLE, alt=False)
        vault.hoard.charms[Kind.WARD] = 1
        self.assertFalse(self.bar.charms.isHidden())
        with mock.patch.object(QMessageBox, "exec"):
            box = self.bar.show_charms()
        assert box is not None
        self.assertIn("Relics", [button.text() for button in box.buttons()])
        self.assertIn("Ward: raise it", box.text())
        tools = self.window.page.tools
        self.window.page.show_play()
        shown = {button.text(): button.isEnabled() for button in tools.buttons.values()}
        self.assertEqual(
            shown, {"Ward · 1": True, "Scry · 0": False, "Heart · 0": False, "Dowse · 0": False}
        )
        self.window.page.pick("trinket.standard")
        self.assertTrue(self.bar.charms.isHidden())
        self.assertTrue(tools.isHidden(), "Classic has no charms")
        self.assertIsNone(self.bar.show_charms())

    def test_one_press_uses_a_charm_and_the_pop_up_shows_the_relics(self) -> None:
        from PySide6.QtWidgets import QMessageBox

        vault = self.window.page.view.game
        assert isinstance(vault, Vault)
        vault.point(*MIDDLE, alt=False)
        vault.hoard.charms[Kind.SCRY] = 1

        page = self.window.page
        page.show_play()
        page.tools.buttons["scry"].click()
        self.assertTrue(vault.hoard.scrying)
        self.assertEqual(self.window.statusBar().currentMessage(), SCRYING)
        with mock.patch.object(QMessageBox, "exec"), mock.patch.object(
            QMessageBox, "clickedButton",
            lambda box: next((b for b in box.buttons() if b.text() == "Relics"), None),
        ), mock.patch.object(self.bar, "show_relics") as relics:  # fmt: skip
            self.bar.show_charms()
        relics.assert_called_once()


class PhoneTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            import flet as ft
        except ImportError:  # the phone's screen is optional on the desktop
            self.skipTest("Flet isn't installed")
        from magicallocks.phone.app import build

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.page = mock.MagicMock()
        self.page.platform_brightness = ft.Brightness.DARK
        self.phone = build(self.page, saved(self.folder), seed=1)
        self.screen = self.phone.play()  # (from the title menu)
        self.bar = self.bar_of(self.phone)

    def bar_of(self, phone: Any) -> Any:
        from magicallocks.phone.vaultbar import VaultButtons

        keeper = phone.host.host
        assert isinstance(keeper, Keeper)
        assert isinstance(keeper.bar, VaultButtons)
        return keeper.bar

    def test_the_button_shows_only_for_an_open_vault(self) -> None:
        from magicallocks.phone.app import build

        self.assertTrue(self.bar.abandon.visible)
        self.phone.host.remember_variant(self.screen.spec, "trinket.standard")
        self.assertFalse(self.bar.abandon.visible)
        new = self.folder / "new"
        new.mkdir()
        path = new / NAME
        store(path, Save(size=VAULT, taught=True))  # (nothing opened yet: it's open anyway)
        other = build(self.page, path, seed=1)
        other.play()
        self.assertTrue(self.bar_of(other).abandon.visible)

    def test_it_asks_and_abandon_begins_a_new_vault(self) -> None:
        vault = self.screen.play.game
        assert isinstance(vault, Vault)
        vault.point(*MIDDLE, alt=False)
        dialog = self.bar.ask_abandon()
        assert dialog is not None
        self.page.show_dialog.assert_called_with(dialog)
        keep_playing, abandon = dialog.actions or []
        keep_playing.on_click(None)  # type: ignore[attr-defined]
        self.assertIs(self.screen.play.game, vault)
        abandon.on_click(None)  # type: ignore[attr-defined]
        fresh = self.screen.play.game
        self.assertIsInstance(fresh, Vault)
        self.assertIsNot(fresh, vault)

    def test_one_tap_uses_a_charm_and_the_pop_up_tells_what_each_does(self) -> None:
        vault = self.screen.play.game
        assert isinstance(vault, Vault)
        vault.point(*MIDDLE, alt=False)
        vault.hoard.charms[Kind.HEART] = 1
        self.assertTrue(self.bar.charms.visible)
        dialog = self.bar.show_charms()
        assert dialog is not None
        self.screen.redraw()
        uses = self.screen.tools.control.controls
        ready = [use.on_click is not None for use in uses]  # type: ignore[attr-defined]
        self.assertEqual(ready, [False, False, True, False])
        uses[2].on_click(None)  # type: ignore[attr-defined]
        self.assertEqual(vault.zones[START].lives, 6, "the heart gave a life")
        relics, _close = dialog.actions or []
        self.assertIsNotNone(relics.on_click(None))  # type: ignore[attr-defined]

    def test_with_no_vault_in_play_nothing_is_asked(self) -> None:
        self.screen.new_game("trinket.standard")
        self.assertIsNone(self.bar.ask_abandon())
        self.assertIsNone(self.bar.show_charms())


if __name__ == "__main__":
    unittest.main()
