"""A run of The Hourglass drawn: only what's uncovered, and how many traps wait there."""

from __future__ import annotations

import unittest

from test_drawing import Recorder
from test_hourglass import RIGHT, clear, touch, trap

from magicallocks.drawing.lock import draw_stones, lives_text
from magicallocks.drawing.run import draw
from magicallocks.drawing.zones import distant, overview
from magicallocks.hourglass import MIDDLE, SIDE, Run
from magicallocks.palette import DARK, LIGHT


def drawn(run: Run, colours: object = DARK) -> Recorder:
    """Return what drawing ``run`` drew."""
    sketch = Recorder(colours, points=12.0)
    draw(sketch, run)
    return sketch


class RunDrawingTests(unittest.TestCase):
    def test_an_untouched_sector_says_how_many_traps_it_holds(self) -> None:
        run = Run(7)
        self.assertIn("10 traps", drawn(run).words())
        touch(run)
        self.assertNotIn("10 traps", drawn(run).words(), "it's being played")
        clear(run)
        self.assertEqual(drawn(run).words().count("12 traps"), 4, "the four to pick from")
        self.assertIn("12 traps", drawn(run, LIGHT).words())

    def test_the_run_is_drawn_again_when_it_changes_not_as_the_sand_falls(self) -> None:
        run = Run(7)
        touch(run)
        before = run.look()
        run.step()
        self.assertEqual(run.look(), before)
        run.dissipate(trap(run))
        self.assertNotEqual(run.look(), before)

    def test_far_out_and_on_the_map_only_uncovered_sectors_are_drawn(self) -> None:
        run = Run(7)
        clear(run)
        clear(run, RIGHT)
        for view in (distant, lambda s, g: overview(s, g, (0.0, 0.0, 10.0, 10.0))):
            sketch = Recorder(DARK, points=12.0)
            view(sketch, run)
            self.assertFalse(any("traps" not in word for word in sketch.words()), "no numbers")
        self.assertEqual(len(run.uncovered), 8)

    def test_a_cleared_sector_is_drawn_as_any_finished_stones_are(self) -> None:
        run = Run(7)
        clear(run)
        left, top, width, height = run.sectors.box(MIDDLE)
        cells = [(x, y) for y in range(top, top + height) for x in range(left, left + width)]
        for colours in (DARK, LIGHT, DARK):  # (a theme changed mid-run draws it afresh)
            stones = Recorder(colours, points=12.0)
            draw_stones(
                stones, run, cells, dict.fromkeys(cells, colours).__getitem__, floored=True
            )
            whole = drawn(run, colours)
            self.assertTrue(stones.marks)
            for mark in stones.marks:
                self.assertIn(mark, whole.marks)
            numbers = [word for word in whole.words() if "traps" not in word]
            self.assertEqual(sorted(numbers), sorted(stones.words()), "and nothing more")

    def test_only_the_stones_in_sight_of_a_cleared_sector_are_drawn(self) -> None:
        run = Run(7)
        clear(run)
        left, top, _width, _height = run.sectors.box(MIDDLE)
        sketch = Recorder(DARK, seen=(left, top, left + 3, top + 2), points=12.0)
        draw(sketch, run)
        for x, y, *_ in sketch.named("text"):
            self.assertTrue(left < x < left + 3 and top < y < top + 2, (x, y))

    def test_walls_are_long_lines_that_stay_the_same_as_the_view_moves(self) -> None:
        run = Run(7)
        clear(run)  # (a cross of five sectors)
        lines = [(a.x, a.y, b.x, b.y) for a, b in drawn(run).named("line")]
        x, y = MIDDLE[0] * SIDE, MIDDLE[1] * SIDE
        self.assertEqual(len(lines), 8, "four each way, not sixteen")
        self.assertIn((x - SIDE, y, x + 2 * SIDE, y), lines, "one along three sectors")
        self.assertIn((x, y - SIDE, x + SIDE, y - SIDE), lines, "the top arm's own")
        for seen in ((x, y, x + 5, y + 5), (x - 9, y - 9, x + 9, y + 9)):
            sketch = Recorder(DARK, seen=seen, points=12.0)
            draw(sketch, run)
            self.assertEqual([(a.x, a.y, b.x, b.y) for a, b in sketch.named("line")], lines)

    def test_a_gap_between_sectors_breaks_a_wall(self) -> None:
        run = Run(7)
        run.uncovered = {(3, 4), (5, 4)}
        lines = [(a.x, a.y, b.x, b.y) for a, b in drawn(run).named("line")]
        self.assertEqual(len(lines), 8, "each sector its own four")
        self.assertIn((3 * SIDE, 4 * SIDE, 4 * SIDE, 4 * SIDE), lines)

    def test_the_level_goes_with_the_lives(self) -> None:
        run = Run(7)
        self.assertEqual(lives_text(run), "3/3 · Lv 1")
        clear(run)
        clear(run, RIGHT)
        run.take(run.offered[0].key)
        run.dissipate(trap(run, touched(run)))
        self.assertEqual(lives_text(run), "2/3 · Lv 2")


def touched(run: Run) -> tuple[int, int]:
    """Touch the sector over the middle; return it."""
    above = (MIDDLE[0], MIDDLE[1] - 1)
    touch(run, above, (SIDE // 2, SIDE // 2))
    return above


if __name__ == "__main__":
    unittest.main()
