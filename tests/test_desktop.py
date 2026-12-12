"""Tests for the desktop window (Qt, offscreen): playing, the arcanist, Locks and the theme."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # no windows pop up

try:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QMessageBox
except ImportError:  # the desktop is optional
    QApplication = None  # type: ignore[assignment,misc]

from magicallocks import levels
from magicallocks.lock import Lock, Size
from magicallocks.palette import DARK, LIGHT
from magicallocks.progress import xp_for
from magicallocks.save import NAME, Save, read, store

PADLOCK = Size.PADLOCK.key


@unittest.skipIf(QApplication is None, "PySide6 isn't installed")
class WindowTests(unittest.TestCase):
    def setUp(self) -> None:
        from magicallocks.desktop.window import LocksWindow

        self.app = QApplication.instance() or QApplication([])
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.path = Path(self._dir.name) / NAME
        store(self.path, Save(xp=xp_for(2) + 1, fastest={PADLOCK: 75_000}))
        self.window = LocksWindow(self.path, seed=1)
        self.addCleanup(self.window.close)
        self.window.show()
        self.app.processEvents()
        self.page = self.window.page

    def test_it_opens_at_the_padlock_with_the_arcanist_and_the_fastest(self) -> None:
        self.assertIsInstance(self.page.view.game, Lock)
        self.assertIn("Magical Locks", self.page.title.text())
        self.assertEqual(self.window.arcanist.text(), "Arcanist 2 · 1/6 XP")
        self.assertEqual(self.page.bar.best.text(), "1:15")
        self.assertIs(self.window.keeper.colours, DARK)

    def test_an_opened_lock_is_kept_and_said(self) -> None:
        game = self.page.view.game
        assert isinstance(game, Lock)
        game.point(4.5, 4.5, alt=False)
        for cell in game.cells():
            if cell not in game.traps:
                game.dissipate(cell)
        self.assertTrue(game.won)
        self.page.view.tick(0.1)
        self.assertIn("your fastest yet!", self.window.statusBar().currentMessage())
        self.assertLess(read(self.path).fastest[PADLOCK], 75_000)
        self.assertEqual(self.window.arcanist.text(), "Arcanist 2 · 2/6 XP")

    @mock.patch.object(levels, "ALL_OPEN", False)
    def test_a_size_is_remembered_and_a_closed_one_says_so(self) -> None:
        self.page.pick(Size.DOOR.key)
        self.assertEqual(read(self.path).size, Size.DOOR.key)
        game = self.page.view.game
        assert isinstance(game, Lock)
        self.assertEqual(game.closed_until, 6)
        self.assertEqual(self.page.bar.best.text(), "–")

    def test_locks_and_the_theme(self) -> None:
        with mock.patch.object(QMessageBox, "exec", return_value=0):
            box = self.window.show_locks()
        self.assertIn("Padlock: 0 opened, fastest 1:15", box.text())
        self.assertEqual(self.window.theme.text(), "Light")
        self.window.theme.click()
        self.assertIs(self.window.keeper.colours, LIGHT)
        self.assertEqual(self.window.theme.text(), "Dark")
        self.assertFalse(self.page.view.grab().isNull(), "it draws in the light theme")

    def test_esc_closes_it(self) -> None:
        QTest.keyPress(self.page, Qt.Key.Key_Escape)
        self.assertFalse(self.window.isVisible())


@unittest.skipIf(QApplication is None, "PySide6 isn't installed")
class MainTests(unittest.TestCase):
    def test_it_starts_with_its_options_and_keeps_the_save_where_told(self) -> None:
        from magicallocks.desktop import main as starting

        QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            environ = {"MAGICALLOCKS_HOME": folder}
            with (
                mock.patch.dict(os.environ, environ),
                mock.patch.object(QApplication, "exec", return_value=0),
            ):
                self.assertEqual(starting.main(["--light", "--seed", "3"]), 0)
        chosen = starting.options(["--seed", "5"])
        self.assertEqual((chosen.light, chosen.seed), (False, 5))


if __name__ == "__main__":
    unittest.main()
