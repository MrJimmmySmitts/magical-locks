"""Tests for the desktop window (Qt, offscreen): playing, the arcanist, Locks, the theme."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # no windows pop up

try:
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QMessageBox, QWidget
except ImportError:  # the desktop is optional
    QApplication = None  # type: ignore[assignment,misc]

from records_help import book, times

from magicallocks.keeper import Keeper
from magicallocks.lock import Lock, Size
from magicallocks.palette import DARK, LIGHT
from magicallocks.progress import xp_for
from magicallocks.save import NAME, Save, read, store
from magicallocks.settings import CONTROLS, HOLD_TO_OPEN

PADLOCK = f"{Size.PADLOCK.key}.standard"  # picked last, and opened once


def settled(window: QWidget) -> None:
    """Wait (a second at most) until ``window`` stops changing size as it's laid out and placed.

    (Offscreen text is wider than on a screen, so the window grows a moment after it opens:
    a click held across that would land on another stone.)
    """
    last = None
    for _ in range(20):
        QTest.qWait(50)
        if window.size() == last:
            return
        last = window.size()


@unittest.skipIf(QApplication is None, "PySide6 isn't installed")
class WindowTests(unittest.TestCase):
    def setUp(self) -> None:
        from arcadeshell.qt.app import GameWindow

        from magicallocks.desktop.main import DESKTOP

        self.app = QApplication.instance() or QApplication([])
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.path = Path(self._dir.name) / NAME
        store(self.path, Save(xp=xp_for(2) + 1, size=PADLOCK, records=book({PADLOCK: 75_000}),
                              opened={PADLOCK: 1}, taught=True))  # fmt: skip
        self.window = GameWindow(DESKTOP, self.path, seed=1)
        self.addCleanup(self.window.close)
        self.window.show()
        self.app.processEvents()
        self.window.play()  # (from the title menu)
        settled(self.window)
        self.page = self.window.page

    def test_it_opens_at_the_padlock_with_the_arcanist_and_the_fastest(self) -> None:
        self.assertIsInstance(self.page.view.game, Lock)
        self.assertIn("Magical Locks", self.page.title.text())
        self.assertEqual(self.window.level.text(), "Arcanist 2 · 1/6 XP")
        self.assertEqual(self.page.bar.best.text(), "1:15")
        self.assertIs(self.window.host.colours, DARK)

    def test_an_opened_lock_is_kept_and_said(self) -> None:
        game = self.page.view.game
        assert isinstance(game, Lock)
        game.point(4.5, 4.5, alt=False)
        for cell in game.cells():
            if cell not in game.traps:
                game.dissipate(cell)
        self.assertTrue(game.won)
        self.page.view.tick(0.1)
        self.assertIn("your fastest in Standard yet!", self.window.statusBar().currentMessage())
        self.assertLess(times(read(self.path))[PADLOCK], 75_000)
        self.assertEqual(self.window.level.text(), "Arcanist 2 · 2/6 XP")

    def stone(self, cell: tuple[int, int]) -> QPoint:
        """Return where ``cell`` is on the view."""
        x, y = self.page.view.fit().to_screen(cell[0] + 0.5, cell[1] + 0.5)
        return QPoint(round(x), round(y))

    def test_a_click_opens_and_a_right_click_seals(self) -> None:
        view = self.page.view
        game = view.game
        assert isinstance(game, Lock)
        self.assertIn("right-click to seal a trap", self.page.controls.text())
        QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=self.stone((4, 4)))
        self.assertIn((4, 4), game.dissipated)
        trap, safe = self.unopened(game)
        QTest.mouseClick(view, Qt.MouseButton.RightButton, pos=self.stone(trap))
        self.assertIn(trap, game.seals)
        QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=self.stone(trap))
        self.assertEqual(game.lives, 5, "a sealed trap can't go off")
        QTest.mouseClick(view, Qt.MouseButton.RightButton, pos=self.stone(trap))
        self.assertNotIn(trap, game.seals)
        QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=self.stone(safe))
        self.assertIn(safe, game.dissipated)

    def test_with_hold_to_open_the_mouse_plays_as_a_finger_does(self) -> None:
        from arcadeshell.qt.view import HOLD_MS

        host = self.window.host
        assert isinstance(host, Keeper)
        host.settings.set(CONTROLS, HOLD_TO_OPEN)
        self.window.play()  # (back from the settings)
        settled(self.window)
        view = self.page.view
        game = view.game
        assert isinstance(game, Lock)
        QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=self.stone((4, 4)))
        self.assertIn((4, 4), game.dissipated, "the first click opens, as the first tap does")
        trap, safe = self.unopened(game)
        QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=self.stone(trap))
        self.assertIn(trap, game.seals, "after that, a click seals")
        QTest.mouseClick(view, Qt.MouseButton.RightButton, pos=self.stone(trap))
        self.assertNotIn(trap, game.seals, "either button: the seal comes off")
        QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=self.stone(safe))
        QTest.qWait(HOLD_MS + 150)
        QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=self.stone(safe))
        self.assertIn(safe, game.dissipated, "a held click opens")
        self.assertNotIn(safe, game.seals)

    @staticmethod
    def unopened(game: Lock) -> tuple[tuple[int, int], tuple[int, int]]:
        """Return a trap and a safe stone not opened yet."""
        safe = next(c for c in game.cells() if c not in game.dissipated | game.traps)
        return min(game.traps), safe

    def test_a_double_click_on_a_finished_lock_plays_again(self) -> None:
        view = self.page.view
        game = view.game
        assert isinstance(game, Lock)
        game.point(4.5, 4.5, alt=False)
        while not game.over:  # every life spent
            if not game.armed:
                game.dissipate(next(c for c in game.cells() if c not in game.dissipated))
            game.dissipate(min(game.traps - game.seals))
        self.assertTrue(game.over)
        QTest.mouseDClick(view, Qt.MouseButton.LeftButton, pos=view.rect().center())
        self.assertIsNot(view.game, game)
        self.assertFalse(view.game.over)  # type: ignore[union-attr]

    def test_any_size_can_be_picked_and_is_remembered(self) -> None:
        self.page.pick(Size.DOOR.key)
        self.assertEqual(read(self.path).size, Size.DOOR.key)
        game = self.page.view.game
        assert isinstance(game, Lock)
        self.assertEqual(game.size, Size.DOOR)
        self.assertEqual(self.page.bar.best.text(), "–")

    def test_locks_and_the_theme(self) -> None:
        with mock.patch.object(QMessageBox, "exec", return_value=0):
            box = self.window.show_records()
        self.assertIn("Padlock: 1 opened, fastest: Standard 1:15", box.text())
        self.assertEqual(self.window.theme.text(), "Light")
        self.window.theme.click()
        self.assertIs(self.window.host.colours, LIGHT)
        self.assertEqual(self.window.theme.text(), "Dark")
        self.assertFalse(self.page.view.grab().isNull(), "it draws in the light theme")

    def test_the_lives_left_and_the_modes(self) -> None:
        bar = self.page.bar
        self.assertEqual(bar.status.text(), "5/5")
        game = self.page.view.game
        assert isinstance(game, Lock)
        game.point(4.5, 4.5, alt=False)
        game.dissipate(min(game.traps))
        self.page.view.tick(0.1)
        self.assertEqual(bar.status.text(), "4/5")
        self.page.pick(f"{Size.CHEST.key}.zen")
        self.assertEqual(bar.status.text(), "∞")
        self.assertEqual(read(self.path).size, f"{Size.CHEST.key}.zen")

    def test_the_map_is_a_screen_of_its_own(self) -> None:
        self.page.pick(f"{Size.ARCHIVE.key}.standard")
        view = self.page.view
        play = view.play
        assert play is not None
        QTest.keyClick(view, Qt.Key.Key_M)
        self.assertTrue(play.mapping)
        QTest.keyClick(view, Qt.Key.Key_Escape)
        self.assertFalse(play.mapping)
        self.assertTrue(self.window.isVisible(), "Esc closed the map, not the window")

    def test_esc_goes_back_to_the_title(self) -> None:
        QTest.keyPress(self.page, Qt.Key.Key_Escape)
        self.assertTrue(self.window.isVisible())
        self.assertIs(self.window.stack.currentWidget(), self.window.menu)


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
            settings = Path(folder) / "settings.json"
            self.assertFalse(settings.exists(), "written only once one's changed")

    def test_the_built_game_can_check_itself_and_says_what_went_wrong(self) -> None:
        from magicallocks.desktop import main as starting

        QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.txt"
            self.assertEqual(starting.main(["--smoke-test", str(report)]), 0)
            self.assertEqual(report.read_text(encoding="utf-8"), "ok\n")
            with mock.patch.object(starting.smoke, "GameWindow", side_effect=OSError("no Qt")):
                self.assertEqual(starting.main(["--smoke-test", str(report)]), 1)
            self.assertIn("no Qt", report.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
