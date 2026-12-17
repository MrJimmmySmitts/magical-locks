"""Tests for the lessons: the guided lock, the tutorial played through, and its drawing."""

from __future__ import annotations

import unittest
from typing import Any

from arcadekit.core import Phase

from magicallocks.drawing.guided import CARD_LINES, card_lines, dimmed, draw
from magicallocks.drawing.lock import GAP, charged
from magicallocks.guided import CARD, TRAP_SEALED, Act, GuidedLock, Lesson
from magicallocks.lessons import LESSONS, lesson_of
from magicallocks.levels import make_lock
from magicallocks.lock import Cell, Lock
from magicallocks.palette import DARK, LIGHT
from magicallocks.solver import Reasoner
from magicallocks.spec import SPEC
from magicallocks.tutorial import FIRST, TRAP, TUTORIAL

OFF = (99, 99)  # a touch on no stone of the lock (the card, say)


def touch(game: GuidedLock, cell: Cell, act: Act) -> None:
    """Touch ``cell`` as ``act`` needs: a hold (the first button) or a tap (the second)."""
    game.point(cell[0] + 0.5, cell[1] + 0.5, alt=act is not Act.DISSIPATE)


def follow(game: GuidedLock) -> None:
    """Do every step as it asks, up to finishing alone."""
    while (step := game.teaching) is not None:
        touch(game, step.at or OFF, step.act)


def number(cell: Cell, columns: int) -> int:
    """Return ``cell``'s number, as the reasoner counts stones."""
    return cell[0] + cell[1] * columns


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


class TutorialTests(unittest.TestCase):
    def test_each_step_asks_for_a_move_that_works_where_it_asks(self) -> None:
        game = GuidedLock(1, TUTORIAL)
        for step in TUTORIAL.steps:
            self.assertIs(game.teaching, step)
            if step.act is Act.DISSIPATE:
                self.assertEqual(game.energy(step.at or OFF), 0, "a quiet stone: a patch opens")
            if step.act is Act.SEAL:
                self.assertIn(step.at, TUTORIAL.trap_cells, "sealing a real trap")
            if step.act is Act.CHORD:
                at = step.at or OFF
                around = [n for n in game.neighbours(at) if n not in game.dissipated]
                sealed = [n for n in around if n in game.seals]
                self.assertEqual(len(sealed), game.energy(at), "its traps all sealed")
                self.assertGreater(len(around), len(sealed), "and stones to clear")
            if step.at is not None:
                self.assertIn(step.at, step.spot, "what it asks for is lit")
            before = len(game.dissipated) + len(game.seals)
            touch(game, step.at or OFF, step.act)
            if step.act is not Act.LOOK:
                self.assertGreater(len(game.dissipated) + len(game.seals), before, step.words)
        self.assertIsNone(game.teaching, "the player finishes alone")
        self.assertFalse(game.over)

    def test_the_rest_opens_by_reasoning_alone(self) -> None:
        game = GuidedLock(1, TUTORIAL)
        follow(game)
        columns = TUTORIAL.columns
        reasoner = Reasoner(
            columns, TUTORIAL.rows, [number(cell, columns) for cell in TUTORIAL.trap_cells],
            number(FIRST, columns), [number(cell, columns) for cell in game.dissipated],
            [number(cell, columns) for cell in game.seals],
        )  # fmt: skip
        self.assertTrue(reasoner.solve(), "no guess is needed")

    def test_the_board_is_its_own_with_room_for_the_card(self) -> None:
        game = GuidedLock(1, TUTORIAL)
        self.assertEqual((game.width, game.height), (8.0, 8.0 + CARD))
        self.assertEqual(game.traps, TUTORIAL.trap_cells, "the same, whatever the seed")
        self.assertTrue(game.armed)
        self.assertEqual(GuidedLock(7, TUTORIAL).traps, game.traps)


class GuidedLockTests(unittest.TestCase):
    def test_a_look_goes_on_at_any_touch_and_an_act_only_at_its_own(self) -> None:
        game = GuidedLock(1, TUTORIAL)
        self.assertEqual(game.card, (TUTORIAL.steps[0].words, Act.LOOK.hint))
        game.point(4.0, 11.0)  # (on the card)
        self.assertIs(game.teaching, TUTORIAL.steps[1])
        touch(game, (5, 5), Act.DISSIPATE)  # the wrong stone
        touch(game, FIRST, Act.SEAL)  # the right stone, the wrong move
        self.assertEqual((game.dissipated, game.seals, game.missed), (set(), set(), 2))
        self.assertIs(game.teaching, TUTORIAL.steps[1], "still waiting")
        touch(game, FIRST, Act.DISSIPATE)
        self.assertIn(FIRST, game.dissipated)
        self.assertEqual(game.missed, 0, "a new step")

    def test_its_clock_starts_at_the_first_move(self) -> None:
        game = GuidedLock(1, TUTORIAL)
        game.point(4.0, 11.0)
        self.assertIs(game.phase, Phase.READY)
        touch(game, FIRST, Act.DISSIPATE)
        self.assertIs(game.phase, Phase.PLAYING)

    def test_finishing_alone_a_trap_is_sealed_and_play_goes_on(self) -> None:
        game = GuidedLock(1, TUTORIAL)
        follow(game)
        self.assertEqual(game.card, (TUTORIAL.finish, ""))
        trap = min(TUTORIAL.trap_cells - game.seals)
        touch(game, trap, Act.DISSIPATE)
        self.assertFalse(game.over, "a lesson never ends in a loss")
        self.assertIn(trap, game.seals)
        self.assertEqual(game.card, (TRAP_SEALED, ""))
        safe = next(cell for cell in game.cells() if cell not in game.dissipated | game.traps)
        touch(game, safe, Act.DISSIPATE)
        self.assertEqual(game.card[0], TUTORIAL.finish, "said once")

    def test_opening_it_says_so(self) -> None:
        game = GuidedLock(1, TUTORIAL)
        follow(game)
        for cell in list(game.cells()):
            if cell not in TUTORIAL.trap_cells:
                touch(game, cell, Act.DISSIPATE)
        self.assertTrue(game.won)
        self.assertEqual(game.card, (TUTORIAL.done, ""))

    def test_the_last_safe_stone_set_off_by_a_wrong_seal_still_opens_it(self) -> None:
        lesson = Lesson("tiny", "Tiny", 2, 1, frozenset({(1, 0)}), (), "Go on", "Open")
        game = GuidedLock(1, lesson)
        game.dissipated.add((0, 0))
        touch(game, (1, 0), Act.DISSIPATE)
        self.assertTrue(game.won, "every safe stone is out: it's open")

    def test_finishing_alone_a_seal_comes_off_with_another_tap(self) -> None:
        game = GuidedLock(1, TUTORIAL)
        follow(game)
        touch(game, TRAP, Act.SEAL)
        self.assertNotIn(TRAP, game.seals)

    def test_what_it_looks_like_changes_with_its_step(self) -> None:
        assert SPEC.look is not None
        game = GuidedLock(1, TUTORIAL)
        before = SPEC.look(game)  # (as the screens ask: the phone redraws only when it changes)
        game.point(4.0, 11.0)
        self.assertNotEqual(SPEC.look(game), before)


class ListedTests(unittest.TestCase):
    def test_the_tutorial_comes_first_and_is_made_as_a_guided_lock(self) -> None:
        self.assertEqual(SPEC.variants[0], ("tutorial", "Tutorial"))
        self.assertEqual(SPEC.first_variant(), "tutorial.standard")
        game = make_lock(1, "tutorial.zen")
        self.assertIsInstance(game, GuidedLock)
        self.assertIsNone(game.closed, "open to anyone")
        self.assertIs(lesson_of("tutorial.standard"), TUTORIAL)
        self.assertIsNone(lesson_of("beginner"))


class DrawingTests(unittest.TestCase):
    def test_every_card_fits(self) -> None:
        for lesson in LESSONS.values():
            said = [step.words for step in lesson.steps]
            for words in [*said, lesson.finish, lesson.done, TRAP_SEALED]:
                lines = card_lines(words, lesson.columns)
                self.assertLessEqual(len(lines) + 1, CARD_LINES, words)

    def test_out_of_the_light_is_dimmed_and_the_light_is_ringed(self) -> None:
        game = GuidedLock(1, TUTORIAL)
        game.point(4.0, 11.0)  # to the step that lights the first stone
        sketch = RecorderSketch()
        draw(sketch, game)  # type: ignore[arg-type]
        fills = {m[1][:2]: m[2].get("fill") for m in sketch.marks if m[0] == "box"}
        self.assertEqual(fills[FIRST[0] + GAP, FIRST[1] + GAP], charged(DARK)[0], "lit")
        self.assertEqual(fills[GAP, GAP], charged(dimmed(DARK))[0], "out of the light")
        rings = [m for m in sketch.marks if m[0] == "box" and m[2].get("line") == DARK.amber]
        self.assertEqual(len(rings), 2, "the rim's outline and the one lit stone")
        self.assertIn(Act.DISSIPATE.hint, sketch.words())

    def test_dimmed_keeps_the_screen_and_fades_the_rest(self) -> None:
        for colours in (DARK, LIGHT):
            faded = dimmed(colours)
            self.assertEqual((faded.bg, faded.name), (colours.bg, colours.name))
            self.assertNotEqual(faded.text, colours.text)

    def test_without_a_spotlight_nothing_is_dimmed_and_any_other_lock_is_drawn_as_ever(
        self,
    ) -> None:
        sketch = RecorderSketch()
        draw(sketch, GuidedLock(1, TUTORIAL))  # type: ignore[arg-type]
        self.assertIn(TUTORIAL.steps[0].words.split()[0], " ".join(sketch.words()))
        plain = RecorderSketch()
        draw(plain, Lock(1))  # type: ignore[arg-type]
        self.assertFalse(any("Tap" in words for words in plain.words()))


if __name__ == "__main__":
    unittest.main()
