"""Tests for the tooltips: what each stone says, that no trap is given away, and Qt's part."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # no windows pop up

try:
    from PySide6.QtCore import QEvent, QPoint
    from PySide6.QtGui import QHelpEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QToolTip
except ImportError:  # the desktop is optional
    QApplication = None  # type: ignore[assignment,misc]

from magicallocks import tips
from magicallocks.controls import Controls
from magicallocks.guided import GuidedLock
from magicallocks.hourglass import Run
from magicallocks.lessons import TUTORIAL, VAULT_LESSON
from magicallocks.lock import Cell, Lock, Size
from magicallocks.modes import Mode
from magicallocks.runes import TELLS
from magicallocks.save import NAME
from magicallocks.vault import Vault
from magicallocks.vaultlesson import MARKED, PracticeVault
from magicallocks.vaultmap import SECTOR, START, ZONE


def tip(game: Lock, cell: Cell) -> str:
    """Return the tip in the middle of ``cell``."""
    return tips.stone_tip(game, cell[0] + 0.5, cell[1] + 0.5)


class StoneTests(unittest.TestCase):
    def test_each_kind_of_stone_says_what_it_is(self) -> None:
        for game in (GuidedLock(4, TUTORIAL), Lock(4, Size.TRINKET, mode=Mode.ZEN)):
            self.assertEqual(tip(game, (0, 0)), tips.FIRST)
            game.dissipate((3, 3))
            self.assertEqual(tip(game, (3, 3)), tips.BLANK)
            for count, said in ((1, "1 trap touches"), (2, "2 traps touch")):
                found = [c for c in game.dissipated if game.energy(c) == count]
                if found:
                    self.assertIn(said, tip(game, found[0]))
            trap = min(game.traps)
            game.seal(trap)
            self.assertEqual(tip(game, trap), tips.SEALED)

    def test_a_trap_and_a_safe_stone_say_the_same(self) -> None:
        game = GuidedLock(4, TUTORIAL)
        game.dissipate((3, 3))
        unopened = set(game.cells()) - game.dissipated
        self.assertTrue(unopened & game.traps and unopened - game.traps)
        self.assertEqual({tip(game, cell) for cell in unopened}, {tips.UNOPENED})

    def test_nothing_off_the_stones_or_on_a_bigger_lock_or_a_run(self) -> None:
        game = GuidedLock(4, TUTORIAL)
        for at in ((-0.5, 1.0), (1.0, 9.0), (8.0, 1.0)):
            self.assertEqual(tips.stone_tip(game, *at), "")
        self.assertEqual(tip(Lock(1, Size.CHEST), (1, 1)), "")
        self.assertEqual(tip(Run(1), (1, 1)), "")

    def test_a_vaults_zones_and_marked_sectors_say_what_they_are(self) -> None:
        vault = Vault(3)
        layout = vault.hoard.layout
        locked = min(layout.sealed)
        self.assertEqual(tip(vault, (locked[0] * ZONE, locked[1] * ZONE)), tips.LOCKED)
        self.assertEqual(tip(vault, (0, 0)) in {tips.COVERED, tips.LOCKED}, True)
        rules = {s: r for s, r in layout.rules.items() if vault.zone_of(_first(s)) == START}
        told = {tip(vault, _first(sector)) for sector in rules}
        self.assertTrue(told - {""})
        self.assertLessEqual(told - {""}, set(TELLS.values()))
        guardian = min(layout.guardians)
        vault.uncovered.add(vault.zone_of(_first(guardian)))
        if not vault.hoard.sealed(vault.zone_of(_first(guardian))):
            self.assertEqual(tip(vault, _first(guardian)), tips.GUARDIAN)

    def test_a_cross_says_its_corners_dont_count(self) -> None:
        for seed in range(9):
            game = PracticeVault(seed, VAULT_LESSON)
            game.uncovered.add((0, 1))
            game.dissipate((7, 7))
            for cell in game.dissipated:
                said, count = tip(game, cell), game.energy(cell)
                crossed = game.sectors.of(cell) == MARKED
                if count:
                    self.assertEqual("corners don't count" in said, crossed)
                else:
                    self.assertEqual(said, tips.CROSS_BLANK if crossed else tips.BLANK)


def _first(sector: tuple[int, int]) -> Cell:
    return sector[0] * SECTOR, sector[1] * SECTOR


@unittest.skipIf(QApplication is None, "PySide6 isn't installed")
class WindowTests(unittest.TestCase):
    def test_resting_on_a_stone_shows_its_tip_and_the_figures_have_theirs(self) -> None:
        from arcadeshell.qt.app import GameWindow

        from magicallocks.desktop.main import DESKTOP

        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            window = GameWindow(DESKTOP, Path(folder) / NAME, seed=1)
            window.show()
            window.play()
            app.processEvents()
            view = window.page.view
            left, top = view.fit().to_screen(2.5, 2.5)
            for at, said in (
                (QPoint(int(left), int(top)), Controls.CLICK.put(tips.FIRST)),
                (QPoint(1, 1), ""),
            ):
                QApplication.sendEvent(
                    view, QHelpEvent(QEvent.Type.ToolTip, at, view.mapToGlobal(at))
                )
                QTest.qWait(400)  # (Qt lets one linger a moment before it's hidden)
                self.assertEqual(QToolTip.text() if QToolTip.isVisible() else "", said)
            self.assertEqual(window.page.bar.score.toolTip(), tips.TRAPS_TIP)
            self.assertEqual(window.page.bar.status.toolTip(), tips.LIVES_TIP)
            window.close()


if __name__ == "__main__":
    unittest.main()
