"""Tests for the compendium: every word is in it, its page, and its button on each screen."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # no windows pop up

try:
    from PySide6.QtWidgets import QApplication, QLabel, QWidget
except ImportError:  # the desktop is optional
    QApplication = None  # type: ignore[assignment,misc]

try:
    import flet as ft
except ImportError:  # the phone's screen is optional on the desktop
    ft = None  # type: ignore[assignment]

from arcadekit.core import Phase

from magicallocks import runes
from magicallocks.compendium import BASICS, PAGES, RUN, VAULT, Page, page_for
from magicallocks.controls import Controls
from magicallocks.keeper import Keeper
from magicallocks.save import NAME, Save, store
from magicallocks.settings import CONTROLS, HOLD_TO_OPEN
from magicallocks.unlocks import UNLOCKS
from magicallocks.upgrades import PATHS
from magicallocks.zonecharms import VAULT_CHARMS


def names(page: Page) -> list[str]:
    """Return the words ``page`` explains."""
    return [term.name for section in page.sections for term in section.terms]


class PagesTests(unittest.TestCase):
    def test_every_charm_rune_upgrade_and_unlock_is_explained_once(self) -> None:
        runs = [each.name for path in PATHS.values() for each in path]
        runs += [each.name for each in UNLOCKS]
        runs += ["Scry", "Tuning fork", "Stopwatch"]
        for page, wanted in (
            (
                VAULT,
                [
                    *(charm.name for charm in VAULT_CHARMS.values()),
                    *(runes.NAMES[rule] for rule in runes.DEALT),
                ],
            ),
            (RUN, runs),
        ):
            for name in wanted:
                self.assertEqual(names(page).count(name), 1, name)
        self.assertNotIn("Veiled", names(VAULT), "it's resting")

    def test_the_words_have_no_marks_left_in_any_controls(self) -> None:
        for page in PAGES:
            for section in page.sections:
                for term in section.terms:
                    for controls in Controls:
                        said = controls.put(term.text)
                        self.assertNotIn("{", said, term.name)
                        self.assertTrue(said.endswith("."), term.name)

    def test_it_opens_at_the_page_of_whats_played(self) -> None:
        for variant, page in (
            ("trinket.standard", BASICS), ("tutorial.standard", BASICS),
            ("ancients.zen", VAULT), ("vault-tutorial.standard", VAULT),
            ("vault.zen", BASICS),  # (Classic's own size of that name)
            ("hourglass.standard", RUN), ("hourglass-tutorial.standard", RUN),
        ):  # fmt: skip
            self.assertIs(page_for(variant), page, variant)


class ScreenTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / NAME
        store(self.path, Save(size="beginner.standard", taught=True, toured=True))

    @unittest.skipIf(QApplication is None, "PySide6 isn't installed")
    def test_on_the_desktop_it_pauses_the_lock_and_turns_its_pages(self) -> None:
        from arcadeshell.qt.app import GameWindow
        from PySide6.QtWidgets import QPushButton

        from magicallocks.desktop.compendium import CompendiumButton, CompendiumDialog
        from magicallocks.desktop.main import DESKTOP

        app = QApplication.instance() or QApplication([])
        window = GameWindow(DESKTOP, self.path, seed=1)
        self.addCleanup(window.close)
        window.show()
        window.play()
        app.processEvents()
        shown = [b.text() for b in window.page.findChildren(QPushButton) if b.isVisible()]
        self.assertIn("Compendium", shown)
        view = window.page.view
        assert view.game is not None
        view.game.point(4.5, 4.5)
        self.assertIs(view.game.phase, Phase.PLAYING)
        opened: list[CompendiumDialog] = []

        def read(dialog: CompendiumDialog) -> int:
            opened.append(dialog)
            return 0

        with mock.patch.object(CompendiumDialog, "exec", read):
            next(
                b for b in window.page.findChildren(QPushButton) if b.text() == "Compendium"
            ).click()
        self.assertTrue(view.paused)
        dialog = opened[0]
        self.assertIs(dialog.page, BASICS)
        said = _read(dialog.area.widget())
        self.assertIn("Click to open it.", said)
        dialog.pages["The Vault"].click()
        said = _read(dialog.area.widget())
        self.assertIn("Dowsing rod", said)
        host = window.host
        assert isinstance(host, Keeper)
        host.settings.set(CONTROLS, HOLD_TO_OPEN)
        window.play()
        self.assertIs(CompendiumButton(window.page).make().controls, Controls.HOLD_CLICK)

    @unittest.skipIf(ft is None, "Flet isn't installed")
    def test_on_the_phone_it_pops_up_and_turns_its_pages(self) -> None:
        from magicallocks.phone.app import build
        from magicallocks.phone.compendium import CompendiumButton

        page = mock.MagicMock()
        page.overlay = []
        page.platform_brightness = ft.Brightness.DARK
        phone = build(page, self.path, seed=1)
        self.assertIsNone(CompendiumButton(page, lambda: None).open(), "no game yet")
        phone.play()
        screen = phone.screen
        assert screen is not None
        screen.play.game.point(4.5, 4.5)
        dialog = CompendiumButton(page, lambda: screen).open()
        assert dialog is not None
        self.assertTrue(screen.play.paused)

        def said() -> str:
            assert isinstance(dialog, ft.AlertDialog)
            return str(_words(dialog.content))

        self.assertIn("Tap to open it.", said())
        assert isinstance(dialog.content, ft.Column)
        tabs = dialog.content.controls[0]
        assert isinstance(tabs, ft.Row)
        press = tabs.controls[1].on_click  # type: ignore[attr-defined]
        with mock.patch.object(ft.AlertDialog, "update"):
            press(None)
        self.assertIn("Dowsing rod", said())


def _read(shown: QWidget | None) -> str:
    """Return the words on ``shown``."""
    assert shown is not None
    return " ".join(label.text() for label in shown.findChildren(QLabel))


def _words(control: object) -> list[str]:
    """Return the words in ``control`` and all it holds."""
    if isinstance(control, ft.Text):
        return [str(control.value)]
    return [word for each in getattr(control, "controls", []) for word in _words(each)]


if __name__ == "__main__":
    unittest.main()
