"""Tests for the two ways to play: what a touch does, and what the words say to do."""

from __future__ import annotations

import unittest

from arcadeshell.play import Play

from magicallocks import coach, coachmodes, tips
from magicallocks.controls import OPEN, SEAL, TOUCH, Controls
from magicallocks.lock import Lock
from magicallocks.spec import SPEC, with_controls


class WordsTests(unittest.TestCase):
    def test_each_says_how_to_open_and_to_seal(self) -> None:
        said = {
            each: each.put(f"{OPEN} it, or {SEAL} it. {SEAL} it; {TOUCH} a number")
            for each in Controls
        }
        self.assertEqual(said, {
            Controls.CLICK: "Click it, or right-click it. Right-click it; click a number",
            Controls.TAP: "Tap it, or press and hold it. Press and hold it; tap a number",
            Controls.HOLD_CLICK: "Press and hold it, or click it. Click it; click a number",
            Controls.HOLD_TAP: "Press and hold it, or tap it. Tap it; tap a number",
        })  # fmt: skip

    def test_which_are_in_use(self) -> None:
        used = [Controls.used(hold=h, touch=t) for h in (False, True) for t in (False, True)]
        self.assertEqual(
            used, [Controls.CLICK, Controls.TAP, Controls.HOLD_CLICK, Controls.HOLD_TAP]
        )

    def test_no_words_name_a_way_that_isnt_a_mark(self) -> None:
        for module in (coach, coachmodes, tips):
            for name, words in vars(module).items():
                if name.isupper() and isinstance(words, str):
                    for way in ("press and hold", "right-click", "tap ", "click it"):
                        self.assertNotIn(way, words.lower(), name)


class PlayTests(unittest.TestCase):
    def begun(self, *, hold: bool) -> tuple[Play, Lock]:
        play = Play(with_controls(SPEC, hold=hold), 1, "beginner.standard", touch=True)
        play.width, play.height = 450, 450
        game = play.game
        assert isinstance(game, Lock)
        self.touch(play, (4, 4))
        self.assertIn((4, 4), game.dissipated, "any first touch opens")
        return play, game

    def touch(self, play: Play, cell: tuple[int, int], *, held: bool = False) -> None:
        x, y = play.fit().to_screen(cell[0] + 0.5, cell[1] + 0.5)
        (play.hold if held else play.tap)(x, y)

    def test_a_tap_opens_and_a_hold_seals_or_the_other_way_about(self) -> None:
        for hold in (False, True):
            with self.subTest(hold=hold):
                play, game = self.begun(hold=hold)
                trap = min(game.traps)
                safe = next(c for c in game.cells() if c not in game.dissipated | game.traps)
                self.touch(play, trap, held=not hold)
                self.assertIn(trap, game.seals)
                self.touch(play, safe, held=hold)
                self.assertIn(safe, game.dissipated)
                self.assertEqual(game.lives, 5)


if __name__ == "__main__":
    unittest.main()
