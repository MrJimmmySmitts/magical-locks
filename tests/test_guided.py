"""Tests for the practice lock: played freely, each move explained, and its drawing."""

from __future__ import annotations

import random
import unittest
from typing import Any

from arcadekit.core import Phase, replay
from sketchkit.sketch import XY

from magicallocks import coach
from magicallocks.controls import Controls
from magicallocks.drawing.guided import dimmed, draw
from magicallocks.drawing.lock import GAP, charged
from magicallocks.guided import GuidedLock, Skill
from magicallocks.lessoncard import CARD, LINES, SHOW_ME, TALL, lines_of
from magicallocks.lessons import TUTORIAL, lesson_of
from magicallocks.levels import make_lock
from magicallocks.lock import Cell, Lock
from magicallocks.palette import DARK, LIGHT
from magicallocks.spec import SPEC

FIRST = (3, 3)


def show(game: GuidedLock) -> None:
    """Press Show me a move."""
    button = CARD.box_of(SHOW_ME.key, game.card)
    game.point(button.x + 0.2, button.y + 0.2)


def hold(game: GuidedLock, cell: Cell) -> None:
    """Press and hold ``cell``."""
    game.point(cell[0] + 0.5, cell[1] + 0.5)


def tap(game: GuidedLock, cell: Cell) -> None:
    """Tap ``cell``."""
    game.point(cell[0] + 0.5, cell[1] + 0.5, alt=True)


def begun(seed: int = 4) -> GuidedLock:
    """Return a practice lock with its first stone opened."""
    game = GuidedLock(seed, TUTORIAL)
    hold(game, FIRST)
    return game


def follow(game: GuidedLock) -> None:
    """Make the move being shown, whichever it is."""
    advice = game.advice
    assert advice is not None and advice.light, game.said
    light = advice.light
    if "to seal it" in advice.words or "take the seal off" in advice.words:
        tap(game, min(light))
    elif "lick the ringed" in advice.words:
        tap(game, min(advice.numbers))
    else:
        hold(game, min(light))


def position(traps: set[Cell], opened: set[Cell], seals: set[Cell] | None = None) -> GuidedLock:
    """Return a practice lock set by hand."""
    game = GuidedLock(1, TUTORIAL)
    game.traps, game.to_deal = frozenset(traps), 0
    game.start()
    game.dissipated |= opened
    game.seals |= seals or set()
    return game


class RecorderSketch:
    """A sketch that notes what it's asked to draw (as test_drawing's)."""

    def __init__(self, colours: Any = DARK) -> None:
        self.colours = colours
        self.marks: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def seen(self) -> Any:
        return None

    def points(self, units: float) -> float:
        return 12.0

    def __getattr__(self, name: str) -> Any:
        def mark(*args: Any, **kwargs: Any) -> None:
            self.marks.append((name, args, kwargs))

        return mark

    def words(self) -> list[str]:
        return [args[2] for kind, args, _ in self.marks if kind == "text"]


class PlayedThroughTests(unittest.TestCase):
    def test_the_moves_shown_open_any_deal_without_a_trap_going_off(self) -> None:
        for seed in range(25):
            with self.subTest(seed=seed):
                game = GuidedLock(seed, TUTORIAL)
                hold(game, (seed % 8, seed // 4))
                for _ in range(200):
                    if game.over:
                        break
                    show(game)
                    advice = game.advice
                    assert advice is not None
                    if "to seal it" in advice.words:
                        self.assertLessEqual(advice.light, game.traps, "traps, every one")
                    else:
                        self.assertFalse(advice.light & game.traps, "safe, every one")
                    follow(game)
                self.assertTrue(game.won)
                self.assertEqual(game.seals, set(game.traps))
                self.assertEqual((game.said, game.advice), (TUTORIAL.done, None))

    def test_however_its_played_theres_a_move_to_show_and_the_card_holds_it(self) -> None:
        for seed in range(40):
            chance = random.Random(seed)
            game = GuidedLock(seed, TUTORIAL)
            for _ in range(150):
                if game.over:
                    break
                if chance.random() < 0.2:
                    show(game)
                    self.assertIsNotNone(game.advice, seed)
                else:
                    game.point(
                        chance.uniform(0, 8), chance.uniform(0, 8), alt=chance.random() < 0.5
                    )
                lines = lines_of(game.said, 8)
                if game.advice is not None:
                    lines += lines_of(game.advice.words, 8)
                self.assertLessEqual(len(lines), LINES, lines)
            for _ in range(100):
                if not game.over:
                    show(game)
                    follow(game)
            self.assertTrue(game.won, "it's never lost, or past helping")

    def test_a_replay_is_the_same(self) -> None:
        game = begun()
        for _ in range(4):
            show(game)
            follow(game)
        again = replay(lambda seed: GuidedLock(seed, TUTORIAL), 4, game.inputs, game.ticks)
        self.assertEqual(again.look(), game.look())


class FirstMovesTests(unittest.TestCase):
    def test_it_waits_for_any_first_stone_and_its_button_works_before_then(self) -> None:
        game = GuidedLock(1, TUTORIAL)
        self.assertEqual((game.width, game.height), (8.0, 8.0 + TALL))
        self.assertEqual(game.said, coach.WELCOME)
        show(game)
        game.point(4.0, 14.9)  # (the card, off its button)
        assert game.advice is not None
        self.assertEqual(game.advice.words, Controls.CLICK.put(coach.BEGIN))
        self.assertIs(game.phase, Phase.READY)
        hold(game, FIRST)
        self.assertIs(game.phase, Phase.PLAYING)
        self.assertEqual(game.said, coach.FIRST_OPENED)

    def test_sealing_then_clearing_are_shown_until_each_is_done(self) -> None:
        game = begun()
        assert game.advice is not None
        self.assertIn("to seal it", game.advice.words)
        follow(game)
        self.assertEqual(game.learnt, {Skill.SEAL})
        self.assertEqual(game.said, coach.SEALED)
        for _ in range(20):
            if Skill.CLEAR in game.learnt:
                break
            follow(game)
        self.assertIn("opened at once", game.said)
        assert game.advice is not None
        self.assertEqual(game.advice.words, coach.ON_YOUR_OWN)
        tap(game, min(game.dissipated))
        self.assertIsNone(game.advice, "said once; now a move is shown only when asked for")
        show(game)
        self.assertIsNotNone(game.advice)


class ExplainedTests(unittest.TestCase):
    """A 1 in the corner by its trap; other numbers as each test needs."""

    def test_a_seal_is_right_wrong_or_a_guess(self) -> None:
        opened = {(0, 0), (0, 1), (1, 1)}  # (their one unopened stone in common: the trap)
        game = position({(1, 0), (6, 6)}, opened)
        tap(game, (1, 0))
        self.assertEqual(game.said, coach.SEALED)
        tap(game, (1, 0))
        self.assertEqual(game.said, coach.UNSEALED)
        tap(game, (7, 7))
        self.assertEqual(game.said, coach.UNPROVEN_SEAL)
        tap(game, (2, 0))
        self.assertEqual(game.said, coach.NEEDS_NO_SEAL)
        assert game.advice is not None
        self.assertEqual((game.advice.light, game.about), ({(2, 0)}, {(2, 0)}))
        self.assertIn("so the glowing stone is safe", game.advice.words)

    def test_a_trap_is_sealed_and_the_number_that_showed_it_lit(self) -> None:
        game = position({(1, 0), (6, 6)}, {(0, 0), (0, 1), (1, 1)})
        hold(game, (1, 0))
        self.assertEqual(game.said, coach.TRAP)
        self.assertIn((1, 0), game.seals)
        assert game.advice is not None
        self.assertEqual((game.advice.light, game.advice.numbers), ({(1, 0)}, {(0, 0)}))
        hold(game, (6, 6))
        self.assertEqual(game.said, coach.TRAP, "no number showed that one")
        self.assertEqual(game.about, {(6, 6)}, "the one that went off")
        self.assertFalse(game.over)

    def test_a_trap_that_went_off_keeps_its_seal(self) -> None:
        game = position({(1, 0), (6, 6)}, {(0, 0), (0, 1), (1, 1)})
        hold(game, (1, 0))
        for touch in (tap, hold):
            touch(game, (1, 0))
            self.assertIn((1, 0), game.seals)
            self.assertEqual(game.said, coach.SHOWN)

    def test_a_wrong_seal_that_sets_a_trap_off_is_lit(self) -> None:
        game = position({(1, 0), (6, 6)}, {(1, 1)}, {(2, 2)})
        tap(game, (1, 1))
        self.assertEqual(game.said, coach.WRONG_CLEAR)
        assert game.advice is not None
        self.assertEqual(game.advice.light, {(2, 2)})
        self.assertEqual(game.about, {(1, 0)}, "the trap, not the number touched")

    def test_a_trap_is_called_active_until_its_sealed(self) -> None:
        opened = {(0, 0)}
        game = position({(1, 0), (0, 1), (1, 1)}, opened, {(1, 0)})
        show(game)
        assert game.advice is not None
        self.assertEqual(game.advice.light, {(0, 1), (1, 1)}, "only those still active")
        self.assertIn("Both glowing stones are still active traps", game.advice.words)
        follow(game)
        self.assertEqual(game.about, {(0, 1)}, "the one just sealed")
        show(game)
        self.assertIn("The glowing stone is still an active trap", game.advice.words)

    def test_touches_that_do_nothing_say_why(self) -> None:
        game = position({(1, 0), (0, 1), (6, 6)}, {(0, 0)}, {(1, 0)})
        tap(game, (0, 0))
        self.assertIn("touches 2 traps: 1 sealed, 1 still active", game.said)
        hold(game, (1, 0))
        self.assertEqual(game.said, Controls.CLICK.put(coach.SEALED_HELD))
        self.assertNotIn((1, 0), game.dissipated)
        done = position({(1, 0), (6, 6)}, {(0, 0), (0, 1), (1, 1)}, {(1, 0)})
        tap(done, (0, 0))
        self.assertEqual(done.said, coach.ALL_DONE)

    def test_a_lucky_stone_is_told_from_one_a_number_proved(self) -> None:
        game = position({(1, 0), (6, 6)}, {(0, 0), (0, 1), (1, 1)})
        hold(game, (2, 1))
        self.assertEqual(game.said, "Safe. The 1 you opened touches 1 active trap.")
        hold(game, (7, 7))
        self.assertIn("luck", game.said)

    def test_two_numbers_together_are_explained(self) -> None:
        wall = {(x, 1) for x in range(8)}  # numbers under a row of unopened stones
        below = {(x, y) for x in range(8) for y in range(2, 8)}
        game = position({(1, 0)}, wall | below)  # 1 1 1 0...: the first two share their trap
        show(game)
        for _ in range(12):
            if game.over:
                break
            self.assertIsNotNone(game.advice)
            follow(game)
            show(game)
        self.assertTrue(game.won)


class ListedTests(unittest.TestCase):
    def test_the_tutorial_comes_first_and_is_made_as_a_guided_lock(self) -> None:
        self.assertEqual(SPEC.variants[0], ("tutorial", "Tutorial"))
        self.assertEqual(SPEC.first_variant(), "tutorial.standard")
        game = make_lock(1, "tutorial.zen")
        self.assertIsInstance(game, GuidedLock)
        self.assertIs(lesson_of("tutorial.standard"), TUTORIAL)
        self.assertIsNone(lesson_of("beginner"))


class DrawingTests(unittest.TestCase):
    def test_out_of_the_light_is_dimmed_and_the_light_is_ringed(self) -> None:
        game = begun()
        assert game.advice is not None
        lit = min(game.advice.light)
        dark = next(c for c in game.cells() if c not in game.dissipated | game.advice.light)
        sketch = RecorderSketch()
        draw(sketch, game)  # type: ignore[arg-type]
        fills = {m[1][:2]: m[2].get("fill") for m in sketch.marks if m[0] == "box"}
        self.assertEqual(fills[lit[0] + GAP, lit[1] + GAP], charged(DARK)[0], "lit")
        self.assertEqual(fills[dark[0] + GAP, dark[1] + GAP], charged(dimmed(DARK))[0])
        self.assertIn(SHOW_ME.label, sketch.words())

    def test_a_number_has_a_box_round_the_stones_it_touches(self) -> None:
        game = position({(1, 0), (0, 1), (1, 1)}, {(0, 0)})
        show(game)
        sketch = RecorderSketch()
        draw(sketch, game)  # type: ignore[arg-type]
        boxes = [args for kind, args, look in sketch.marks if kind == "box" and "line" in look]
        self.assertIn((0, 0, 2, 2), boxes, "the corner's four stones")

    def test_the_stone_a_card_is_about_is_ringed(self) -> None:
        game = position({(1, 0), (6, 6)}, {(1, 1)})
        for touched in ((7, 7), (6, 6)):
            hold(game, touched)
            self.assertEqual(game.about, {touched})
            sketch = RecorderSketch()
            draw(sketch, game)  # type: ignore[arg-type]
            ringed = [
                (int(args[0]), int(args[1]))
                for kind, args, look in sketch.marks
                if kind == "box" and look.get("line") == DARK.text and args[2] < 1
            ]
            self.assertEqual(ringed, [touched])

    def test_what_it_looks_like_changes_with_its_card(self) -> None:
        assert SPEC.look is not None
        game = begun()
        before = SPEC.look(game)
        show(game)
        self.assertNotEqual(SPEC.look(game), before)

    def test_dimmed_keeps_the_screen_and_fades_the_rest(self) -> None:
        for colours in (DARK, LIGHT):
            faded = dimmed(colours)
            self.assertEqual((faded.bg, faded.name), (colours.bg, colours.name))
            self.assertNotEqual(faded.text, colours.text)

    def test_once_open_the_button_goes_and_any_other_lock_is_drawn_as_ever(self) -> None:
        game = begun()
        for cell in set(game.cells()) - game.traps:
            hold(game, cell)
        self.assertTrue(game.won)
        for lock in (game, Lock(1)):
            sketch = RecorderSketch()
            draw(sketch, lock)  # type: ignore[arg-type]
            self.assertNotIn(SHOW_ME.label, sketch.words())

    def test_only_the_button_on_the_card_answers_and_only_till_its_over(self) -> None:
        game = begun()
        button = CARD.box_of(SHOW_ME.key, game.card)
        self.assertEqual(button.centre.x, game.width / 2)
        words = XY(button.centre.x, button.y - 1)
        self.assertIsNone(CARD.find(words, game.card, game), "the words let a press through")
        found = CARD.find(button.centre, game.card, game)
        assert found is not None
        self.assertIs(found[0], SHOW_ME)
        for cell in set(game.cells()) - game.traps:
            hold(game, cell)
        self.assertTrue(game.won)
        self.assertIsNone(CARD.find(button.centre, game.card, game))


if __name__ == "__main__":
    unittest.main()
