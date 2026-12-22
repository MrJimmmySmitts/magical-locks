"""Tests for the lock on screen: stones, energies, seals, traps, the map and a closed lock."""

from __future__ import annotations

import unittest
from typing import Any

from magicallocks.drawing.lock import (
    RIM,
    SEAL,
    WRONG,
    charged,
    done_stone,
    draw,
    energy_colour,
    lives_text,
    overview,
    rim_colours,
    traps_left,
)
from magicallocks.lessons import LESSON_VARIANTS
from magicallocks.levels import make_lock
from magicallocks.lock import Closed, Lock, News, Size
from magicallocks.modes import Mode
from magicallocks.palette import DARK, LIGHT
from magicallocks.spec import SPEC
from magicallocks.words import closed_note, news_text, says

CORNER = frozenset({(0, 0), (1, 0), (0, 1), (8, 4)})


class Recorder:
    """A sketch that notes what it's asked to draw."""

    def __init__(self, colours: Any = LIGHT, seen: Any = None, points: float = 10.0) -> None:
        self.colours = colours
        self.in_sight = seen
        self.size = points
        self.marks: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []
        self.glows: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def seen(self) -> Any:
        return self.in_sight

    def points(self, units: float) -> float:
        return self.size

    def __getattr__(self, name: str) -> Any:
        def mark(*args: Any, **kwargs: Any) -> float:
            see_through = any(
                isinstance(kwargs.get(part), str) and len(kwargs[part]) == 9
                for part in ("fill", "line", "colour")
            )  # (a glow's layer, noted apart: the solid marks are what's drawn)
            (self.glows if see_through else self.marks).append((name, args, kwargs))
            return 10.0

        return mark

    def named(self, name: str) -> list[tuple[Any, ...]]:
        return [args for kind, args, _ in self.marks if kind == name]

    def fills(self, name: str) -> list[Any]:
        return [kwargs.get("fill") for kind, _, kwargs in self.marks if kind == name]

    def words(self) -> list[str]:
        return [args[2] for args in self.named("text")]


def padlock(mode: Mode = Mode.HARDCORE) -> Lock:
    game = Lock(1, mode=mode)
    game.traps = CORNER
    game.to_deal = 0
    game.start()
    return game


class DrawingTests(unittest.TestCase):
    def test_a_quiet_lock_is_all_charged_stones(self) -> None:
        sketch = Recorder()
        draw(sketch, Lock(1))  # type: ignore[arg-type]
        self.assertEqual(len(sketch.named("box")), 1 + 81, "the rim, and each stone")
        self.assertEqual(set(sketch.fills("box")[1:]), {charged(LIGHT)[0]})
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

    def test_a_closed_lock_says_what_opens_it_in_the_banner_not_on_the_stones(self) -> None:
        vault = Lock(1, Size.VAULT, Closed(Size.DOOR, 6))
        sketch = Recorder()
        draw(sketch, vault)  # type: ignore[arg-type]
        self.assertNotIn("The vault won't open yet", " ".join(sketch.words()))
        self.assertEqual(SPEC.says and SPEC.says(vault),
                         "The vault won't open yet. Open 6 more doors first.")  # fmt: skip
        reliquary = Lock(1, Size.RELIQUARY, Closed(Size.VAULT, 1))
        self.assertEqual(closed_note(reliquary),
                         "The reliquary won't open yet. Open 1 more vault first.")  # fmt: skip
        self.assertEqual(closed_note(Lock(1, Size.TRINKET)), "", "an open lock says nothing")

    def test_the_size_list_has_a_lock_by_each_size_not_yet_open(self) -> None:
        from arcadeshell.spec import shut_variants

        from magicallocks.arcanist import Arcanist

        new = shut_variants(SPEC, Arcanist(), "trinket.standard")
        self.assertEqual(new, frozenset(size.key for size in Size) - {"trinket", "ancients"},
                         "the tutorial, the trinket and the vault open")  # fmt: skip
        won = shut_variants(SPEC, Arcanist({"trinket.zen": 10}), "trinket.standard")
        self.assertNotIn("beginner", won, "ten trinkets open the padlock")

    def test_only_the_stones_in_sight_are_drawn(self) -> None:
        sketch = Recorder(seen=(2.5, 3.0, 5.0, 4.9))
        draw(sketch, Lock(1, Size.ARCHIVE))  # type: ignore[arg-type]
        self.assertEqual(len(sketch.named("box")), 1 + 3 * 2, "the rim; columns 2-4, rows 3-4")
        sketch = Recorder(seen=(-40.0, -40.0, 1000.0, 1000.0))
        draw(sketch, Lock(1))  # type: ignore[arg-type]
        self.assertEqual(len(sketch.named("box")), 1 + 81, "kept on the lock")

    def test_far_out_stones_alike_are_drawn_as_one_and_numbers_while_readable(self) -> None:
        game = Lock(1, Size.ARCHIVE)
        game.dissipate((64, 48))
        sealed = next(c for c in game.cells() if c not in game.dissipated)
        game.seal(sealed)
        whole = (0.0, 0.0, 128.0, 96.0)
        sketch = Recorder(seen=whole)
        draw(sketch, game)  # type: ignore[arg-type]
        self.assertLess(len(sketch.named("box")), 1000, "runs, not twelve thousand stones")
        self.assertEqual(len(sketch.named("line")), 127 + 95 + 7 + 5, "gaps, and sectors")
        numbers = sum(1 for c in game.dissipated if game.energy(c))
        self.assertEqual(len(sketch.words()), numbers + 1, "every number, and the seal")
        self.assertIn(SEAL, sketch.words())
        tiny = Recorder(seen=whole, points=3.0)
        draw(tiny, game)  # type: ignore[arg-type]
        self.assertEqual(tiny.words(), [], "too small to read: not written")
        self.assertIn(LIGHT.amber, tiny.fills("box"), "the seal, amber")

    def test_too_far_out_to_touch_the_stones_are_drawn_plainly_with_no_numbers(self) -> None:
        game = Lock(1, Size.SANCTUM)
        game.dissipate((20, 16))
        sealed = next(c for c in game.cells() if c not in game.dissipated and c[0] >= 10 <= c[1])
        game.seal(sealed)
        near = (10.0, 10.0, 30.0, 24.0)  # (a few hundred stones in sight: near, stone by stone)
        close = Recorder(seen=near, points=20.0)
        draw(close, game)  # type: ignore[arg-type]
        self.assertTrue(close.words(), "near, the numbers are written")
        far = Recorder(seen=near, points=20.0)
        SPEC.drawing(too_far=True)(far, game)  # type: ignore[arg-type]
        self.assertEqual(far.words(), [], "too far out to touch: no numbers, however readable")
        self.assertLess(len(far.named("box")), len(close.named("box")), "runs, not stones")
        self.assertIn(LIGHT.amber, far.fills("box"), "the seal still shows, amber")
        self.assertIs(SPEC.drawing(too_far=False), SPEC.draw)

    def test_a_lesson_too_far_out_to_touch_is_drawn_as_ever(self) -> None:
        lesson = make_lock(1, LESSON_VARIANTS[0][0])
        near, far = Recorder(points=20.0), Recorder(points=20.0)
        SPEC.draw(near, lesson)  # type: ignore[arg-type]
        SPEC.drawing(too_far=True)(far, lesson)  # type: ignore[arg-type]
        self.assertEqual(far.marks, near.marks, "its spotlight and card stay")

    def test_far_out_a_solved_sectors_traps_are_sealed_dimly(self) -> None:
        game = Lock(1, Size.ARCHIVE)
        game.traps, game.to_deal = frozenset({(0, 0)}), 0
        game.start()
        game.dissipate((50, 50))  # (one trap in a corner: the rest opens, every sector solved)
        sketch = Recorder(seen=(0.0, 0.0, 128.0, 96.0))
        draw(sketch, game)  # type: ignore[arg-type]
        stars = [
            kw["colour"] for kind, args, kw in sketch.marks if kind == "text" and args[2] == SEAL
        ]
        self.assertEqual(stars, [done_stone(LIGHT)[1]])

    def test_far_out_a_shut_lock_shows_its_traps_red(self) -> None:
        game = Lock(1, Size.ARCHIVE)
        game.dissipate((64, 48))
        game.dissipate(min(game.traps))  # (Hardcore: it stays shut)
        sketch = Recorder(seen=(0.0, 0.0, 128.0, 96.0), points=3.0)
        draw(sketch, game)  # type: ignore[arg-type]
        self.assertIn(LIGHT.red, sketch.fills("box"))

    def test_numbers_counting_traps_not_dealt_are_hidden(self) -> None:
        game = padlock(Mode.STANDARD)
        game.traps, game.to_deal = frozenset({(0, 0)}), 3  # (as after a reset)
        game.dissipated = {(1, 1), (5, 5)}
        sketch = Recorder()
        draw(sketch, game)  # type: ignore[arg-type]
        self.assertEqual(sketch.words(), [], "(1, 1) counts a trap waiting; (5, 5) none")
        game.lives = 4
        self.assertEqual(lives_text(game), "4/5")
        self.assertEqual(lives_text(padlock(Mode.ZEN)), "∞")
        self.assertEqual(lives_text(padlock()), "1/1")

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
    game.to_deal = 0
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
        self.assertEqual(len(rings), 4, "four solved sectors (the note is the banner's)")

    def test_a_solved_sectors_traps_are_sealed_dimly_and_the_banner_says_whats_left(self) -> None:
        sketch = Recorder()
        game = walled_sanctum()
        draw(sketch, game)  # type: ignore[arg-type]
        self.assertEqual(sketch.named("circle"), [], "no trap shows as a trap")
        stars = [
            kw["colour"] for kind, args, kw in sketch.marks if kind == "text" and args[2] == SEAL
        ]
        dim = done_stone(sketch.colours)[1]
        self.assertEqual(stars, [dim], "the trap in a solved sector: the lock's own seal")
        self.assertNotEqual(dim, sketch.colours.amber, "told apart from the player's seals")
        said = news_text(News((0, 31), False, 2, 1))
        self.assertEqual(said, "Sector cleared · 2 left")
        self.assertEqual(says(game), said, "in the banner, in the middle of the screen")
        self.assertNotIn(said, sketch.words(), "not on the stones")
        self.assertTrue(SPEC.centred_notes)

    def test_a_reset_says_the_lives_left(self) -> None:
        self.assertEqual(news_text(News((0, 0), True, 6, 4)), "A trap went off · 4 lives left")
        self.assertEqual(news_text(News((0, 0), True, 6, 1)), "A trap went off · 1 life left")
        self.assertEqual(news_text(News((0, 0), True, 6, None)),
                         "A trap went off · the lock resets")  # fmt: skip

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


class RimTests(unittest.TestCase):
    def test_the_lock_is_set_in_a_rim_drawn_first_round_its_face(self) -> None:
        sketch = Recorder()
        game = padlock()
        draw(sketch, game)  # type: ignore[arg-type]
        kind, (x, y, width, height), kwargs = sketch.marks[0]
        self.assertEqual(kind, "box", "under everything else")
        self.assertLess(x, 0)
        self.assertLess(y, 0)
        self.assertGreater(x + width, game.width)
        self.assertGreater(y + height, game.height)
        self.assertEqual(kwargs["fill"], rim_colours(LIGHT)[0])

    def test_the_camera_keeps_the_rim_on_screen_when_the_lock_fits(self) -> None:
        from arcadeshell.play import Play

        play = Play(SPEC, 1, "trinket.standard", touch=True)
        play.width, play.height = 360.0, 640.0
        fit = play.fit()
        self.assertGreaterEqual(fit.left - RIM * fit.scale, 0.0, "the whole rim in sight")

    def test_far_out_the_rim_is_still_drawn(self) -> None:
        sketch = Recorder()
        draw(sketch, Lock(1, Size.ARCHIVE))  # type: ignore[arg-type]
        self.assertEqual(sketch.marks[0][2].get("fill"), rim_colours(LIGHT)[0])

    def test_the_rim_is_unlike_a_stone_and_the_screen_in_either_theme(self) -> None:
        for colours in (LIGHT, DARK):
            fill, line = rim_colours(colours)
            unlike = {charged(colours)[0], colours.surface, colours.bg, colours.track}
            self.assertNotIn(fill, unlike, colours.name)
            self.assertNotIn(line, unlike, colours.name)


if __name__ == "__main__":
    unittest.main()
