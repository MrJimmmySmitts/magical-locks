"""What's finished with in a lock of sectors, and that it's drawn faded."""

from __future__ import annotations

import unittest

from test_drawing import Recorder, walled_sanctum
from test_hourglass import RIGHT, clear, touch

from magicallocks.drawing.done import faded, finished
from magicallocks.drawing.lock import SEAL, done_stone, draw, energy_colour, solved_seal
from magicallocks.drawing.run import draw as draw_run
from magicallocks.hourglass import MIDDLE, Run
from magicallocks.lock import Lock, Size
from magicallocks.palette import DARK, LIGHT


class FinishedTests(unittest.TestCase):
    def test_a_walled_sector_is_finished_whole_and_the_next_is_not(self) -> None:
        run = Run(7)
        clear(run)
        touch(run, RIGHT)
        done = finished(run)
        self.assertTrue(all(done(cell) for cell in run.sectors.cells(MIDDLE)))
        self.assertFalse(any(done(cell) for cell in run.sectors.cells(RIGHT)))

    def test_an_edge_beside_an_unsolved_sector_is_not_finished_till_that_is(self) -> None:
        game = walled_sanctum()  # (solved to column 31; the wall of traps is in the next)
        done = finished(game)
        self.assertTrue(done((30, 5)))
        self.assertFalse(done((31, 5)), "it counts stones next door")
        game.solved |= set(game.sectors)
        self.assertTrue(finished(game)((31, 5)))
        game.solved.clear()
        self.assertFalse(finished(game)((30, 5)), "nor after a reset")

    def test_a_lock_of_one_sector_never_fades(self) -> None:
        game = Lock(1, Size.TRINKET)
        game.solved |= set(game.sectors)
        self.assertFalse(finished(game)((0, 0)))


class FadedTests(unittest.TestCase):
    def test_numbers_and_stars_fade_only_in_a_solved_sector(self) -> None:
        run = Run(7)
        clear(run)
        touch(run, RIGHT)
        run.find(run.hidden_in(run.touched)[0])
        sketch = Recorder()
        draw_run(sketch, run)  # type: ignore[arg-type]
        ink = [(args[2], kw["colour"]) for kind, args, kw in sketch.marks if kind == "text"]
        one = energy_colour(1, LIGHT)
        self.assertEqual({c for word, c in ink if word == "1"}, {one, faded(one, LIGHT)})
        stars = [c for word, c in ink if word == SEAL]
        self.assertEqual(stars.count(solved_seal(LIGHT)), 1, "the one found next door")
        self.assertEqual(stars.count(done_stone(LIGHT)[1]), 10)

    def test_they_fade_drawn_far_out_too(self) -> None:
        game = walled_sanctum()
        sketch = Recorder(seen=(0.0, 0.0, 48.0, 32.0))
        draw(sketch, game)  # type: ignore[arg-type]
        near = {kw["colour"] for kind, _args, kw in sketch.marks if kind == "text"}
        self.assertIn(faded(energy_colour(1, LIGHT), LIGHT), near)

    def test_a_faded_colour_is_between_what_it_was_and_the_ground(self) -> None:
        for colours in (DARK, LIGHT):
            one = energy_colour(1, colours)
            self.assertNotIn(faded(one, colours), (one, colours.surface))


if __name__ == "__main__":
    unittest.main()
