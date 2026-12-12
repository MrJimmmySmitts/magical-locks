"""Tests for the lock on screen: stones, energies, seals, traps, the map and a closed lock."""

from __future__ import annotations

import unittest
from typing import Any

from magicallocks.drawing.lock import (
    SEAL,
    WRONG,
    charged,
    draw,
    energy_colour,
    news_text,
    overview,
    traps_left,
)
from magicallocks.lock import Lock, Size
from magicallocks.palette import DARK, LIGHT
from magicallocks.spec import SPEC

CORNER = frozenset({(0, 0), (1, 0), (0, 1), (8, 4)})


class Recorder:
    """A sketch that notes what it's asked to draw."""

    def __init__(self, colours: Any = LIGHT) -> None:
        self.colours = colours
        self.marks: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def __getattr__(self, name: str) -> Any:
        def mark(*args: Any, **kwargs: Any) -> float:
            self.marks.append((name, args, kwargs))
            return 10.0

        return mark

    def named(self, name: str) -> list[tuple[Any, ...]]:
        return [args for kind, args, _ in self.marks if kind == name]

    def fills(self, name: str) -> list[Any]:
        return [kwargs.get("fill") for kind, _, kwargs in self.marks if kind == name]

    def words(self) -> list[str]:
        return [args[2] for args in self.named("text")]


def padlock() -> Lock:
    game = Lock(1)
    game.traps = CORNER
    game.start()
    return game


class DrawingTests(unittest.TestCase):
    def test_a_quiet_lock_is_all_charged_stones(self) -> None:
        sketch = Recorder()
        draw(sketch, Lock(1))  # type: ignore[arg-type]
        self.assertEqual(len(sketch.named("box")), 81)
        self.assertEqual(set(sketch.fills("box")), {charged(LIGHT)[0]})
        self.assertEqual(sketch.words(), [])

    def test_energies_and_seals_show(self) -> None:
        game = padlock()
        game.dissipate((2, 2))
        game.seal((0, 0))
        for colours in (LIGHT, DARK):
            sketch = Recorder(colours)
            draw(sketch, game)  # type: ignore[arg-type]
            words = sketch.words()
            self.assertIn(SEAL, words)
            self.assertIn("1", words, "the stone beside the corner's traps")
            self.assertIn("3", words)

    def test_a_sprung_trap_flares_and_wrong_seals_are_crossed_out(self) -> None:
        game = padlock()
        game.seal((5, 5))  # wrong
        game.seal((0, 0))  # right
        game.dissipate((8, 4))
        sketch = Recorder()
        draw(sketch, game)  # type: ignore[arg-type]
        self.assertIn(WRONG, sketch.words())
        self.assertIn(SEAL, sketch.words(), "a right seal stays")
        self.assertIn(LIGHT.red, sketch.fills("box"), "the trap that went off")
        circles = [kwargs for kind, _, kwargs in sketch.marks if kind == "circle"]
        rings = [kwargs for kwargs in circles if "line" in kwargs]
        self.assertEqual(len(rings), 1, "one flare")
        self.assertEqual(len(sketch.named("circle")), 4, "three traps showing, and the flare")

    def test_an_opened_lock_shows_every_trap_sealed(self) -> None:
        game = padlock()
        game.dissipate((5, 5))
        sketch = Recorder()
        draw(sketch, game)  # type: ignore[arg-type]
        self.assertEqual(sketch.words().count(SEAL), len(CORNER))
        self.assertEqual(sketch.named("circle"), [], "no traps show")

    def test_a_closed_lock_says_when_it_opens(self) -> None:
        sketch = Recorder()
        draw(sketch, Lock(1, Size.VAULT, closed_until=8))  # type: ignore[arg-type]
        self.assertIn("The vault won't open yet", sketch.words())
        self.assertIn("It opens at arcanist level 8", sketch.words())

    def test_each_energy_has_its_own_colour(self) -> None:
        for colours in (LIGHT, DARK):
            shades = [energy_colour(energy, colours) for energy in range(1, 9)]
            self.assertEqual(len(set(shades)), 8, colours.name)
        self.assertEqual(energy_colour(9, LIGHT), LIGHT.text)


# A wall of traps down column 33 of the sanctum, and one more in its first sector.
WALLED = frozenset({(3, 3), *((33, row) for row in range(32))})


def walled_sanctum() -> Lock:
    game = Lock(1, Size.SANCTUM)
    game.traps = WALLED
    game.start()
    game.dissipate((0, 31))  # the left of the wall: four sectors solved
    return game


class SectorDrawingTests(unittest.TestCase):
    def test_sectors_meet_in_lines_and_solved_ones_are_ringed(self) -> None:
        sketch = Recorder()
        draw(sketch, Lock(1, Size.SANCTUM))  # type: ignore[arg-type]
        self.assertEqual(len(sketch.named("line")), 2 + 1, "two lines down, one across")
        sketch = Recorder()
        draw(sketch, walled_sanctum())  # type: ignore[arg-type]
        rings = [kwargs for kind, _, kwargs in sketch.marks if kwargs.get("line") == LIGHT.green]
        self.assertEqual(len(rings), 4 + 1, "four solved sectors, and the note's band")

    def test_a_solved_sectors_traps_show_and_a_note_says_whats_left(self) -> None:
        sketch = Recorder()
        draw(sketch, walled_sanctum())  # type: ignore[arg-type]
        self.assertEqual(len(sketch.named("circle")), 1, "the trap in a solved sector")
        self.assertIn(news_text(2), sketch.words())
        self.assertEqual(news_text(2), "Sector solved · 2 left")

    def test_a_lock_without_sectors_draws_none(self) -> None:
        sketch = Recorder()
        draw(sketch, Lock(1, Size.VAULT))  # type: ignore[arg-type]
        self.assertEqual(sketch.named("line"), [])

    def test_the_map_rings_solved_sectors(self) -> None:
        sketch = Recorder()
        overview(sketch, walled_sanctum(), (0.0, 0.0, 9.0, 14.0))  # type: ignore[arg-type]
        rings = [args for kind, args, kwargs in sketch.marks if kwargs.get("line") == LIGHT.green]
        self.assertEqual(len(rings), 4)
        self.assertIn((0, 0, 16, 16), rings)


class OverviewTests(unittest.TestCase):
    def test_the_map_joins_stones_alike_and_outlines_the_view(self) -> None:
        game = padlock()
        game.dissipate((5, 5))  # opens it: the traps all sealed
        sketch = Recorder()
        overview(sketch, game, (1.0, 2.0, 3.0, 4.0))  # type: ignore[arg-type]
        boxes = sketch.named("box")
        self.assertEqual(boxes[-1], (1.0, 2.0, 3.0, 4.0))
        self.assertLess(len(boxes), 30, "runs of alike stones are one box")
        self.assertIn(LIGHT.amber, sketch.fills("box"), "seals")
        self.assertIn(LIGHT.surface, sketch.fills("box"), "dissipated stones")

    def test_the_counter_is_the_traps_left(self) -> None:
        game = padlock()
        game.seal((3, 3))
        self.assertEqual(traps_left(game), len(CORNER) - 1)
        self.assertIs(SPEC.shown, traps_left)
        self.assertTrue(SPEC.timed)


if __name__ == "__main__":
    unittest.main()
