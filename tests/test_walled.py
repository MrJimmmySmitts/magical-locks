"""Tests for the tutorials of The Vault and The Hourglass: played, explained and drawn."""

from __future__ import annotations

import unittest
from unittest import mock

from arcadekit.core import STEPS_A_SECOND as SECOND

from magicallocks import coach
from magicallocks import coachmodes as words
from magicallocks import upgrades as up
from magicallocks.drawing.guided import draw
from magicallocks.drawing.lock import lives_text
from magicallocks.finds import Kind
from magicallocks.guided import GuidedLock
from magicallocks.handling import choose, offer, tools, use_tool
from magicallocks.lessoncard import CARD, LINES, SHOW_ME, lines_of, scale_for
from magicallocks.lessons import HOURGLASS_LESSON, VAULT_LESSON
from magicallocks.levels import make_lock
from magicallocks.lock import Cell
from magicallocks.palette import DARK
from magicallocks.practice import is_practice, practice_text
from magicallocks.runcharms import Charm
from magicallocks.runlesson import READING, PracticeRun
from magicallocks.spec import SPEC
from magicallocks.tips import COVERED_PART, stone_tip
from magicallocks.vaultlesson import MARKED, PracticeVault
from magicallocks.walled import Part, WalledLesson


def hold(game: WalledLesson, cell: Cell) -> None:
    game.point(cell[0] + 0.5, cell[1] + 0.5)


def show(game: WalledLesson) -> None:
    button = CARD.box_of(SHOW_ME.key, game.card)
    game.point(button.x + 0.2, button.y + 0.2)


def begin(game: WalledLesson, part: Part) -> None:
    """Open the stone in the middle of ``part``."""
    wide, high = game.part_size
    hold(game, (part[0] * wide + wide // 2, part[1] * high + high // 2))


def clear(game: WalledLesson, sector: Part) -> None:
    """Open every safe stone left in ``sector``, its part begun."""
    for cell in game.sectors.cells(sector):
        if cell not in game.traps | game.dissipated:
            hold(game, cell)


def hidden(game: WalledLesson) -> Cell:
    """Return a trap in the part last touched that isn't shown."""
    return min(t for t in game.traps if game.part_of(t) == game.here and not game.revealed(t))


def drawn(game: GuidedLock) -> list[str]:
    said: list[str] = []
    sketch = mock.MagicMock()
    sketch.colours = DARK
    sketch.points.return_value = 12.0
    sketch.seen.return_value = None
    sketch.text.side_effect = lambda _x, _y, text, **_look: said.append(text)
    draw(sketch, game)
    return said


class WalledTests(unittest.TestCase):
    def games(self, seed: int) -> tuple[PracticeVault, PracticeRun]:
        return PracticeVault(seed, VAULT_LESSON), PracticeRun(seed, HOURGLASS_LESSON)

    def test_each_is_made_by_its_variant_and_noted_nowhere(self) -> None:
        for lesson, kind in ((VAULT_LESSON, PracticeVault), (HOURGLASS_LESSON, PracticeRun)):
            game = make_lock(1, f"{lesson.key}.standard")
            self.assertIs(type(game), kind)
            self.assertTrue(is_practice(lesson.key))
            game.won = True
            self.assertEqual(practice_text(lesson.key, game), lesson.done)

    def test_a_move_can_be_shown_from_start_to_finish(self) -> None:
        for seed in range(12):
            for game in self.games(seed):
                with self.subTest(seed=seed, game=type(game).__name__):
                    for _ in range(200):
                        if game.over:
                            break
                        if isinstance(game, PracticeRun) and game.offered:
                            game.take(up.EYE)
                        show(game)
                        assert game.advice is not None
                        cell = min(game.advice.light)
                        seals = "to seal it" in game.advice.words
                        game.point(cell[0] + 0.5, cell[1] + 0.5, alt=seals)
                        lines = lines_of(game.said, 10)
                        lines += lines_of(game.advice.words, 10) if game.advice else []
                        self.assertLessEqual(len(lines), int(LINES / scale_for(10)))
                    self.assertTrue(game.won)
                    self.assertEqual(game.lives, game.most_lives, "no move shown is a trap")

    def test_numbers_stop_at_the_walls_and_covered_parts_cannot_be_touched(self) -> None:
        vault, run = self.games(3)
        self.assertIn((5, 2), vault.neighbours((4, 2)), "a zone's sectors are open to each other")
        self.assertNotIn((4, 5), vault.neighbours((4, 4)))
        self.assertNotIn((5, 2), run.neighbours((4, 2)))
        for game, covered in ((vault, (2, 7)), (run, (7, 2))):
            hold(game, covered)
            self.assertEqual((game.said, game.dissipated), (words.COVERED, set()))
            self.assertEqual(stone_tip(game, *covered), COVERED_PART)

    def test_a_trap_already_shown_keeps_its_mark(self) -> None:
        for game in self.games(5):
            begin(game, (0, 0))
            trap = hidden(game)
            hold(game, trap)
            game.point(trap[0] + 0.5, trap[1] + 0.5, alt=True)
            self.assertIn(trap, game.seals)
            self.assertEqual(game.said, coach.SHOWN)

    def test_a_wrong_mark_that_set_a_trap_off_is_still_lit(self) -> None:
        for game in self.games(4):
            begin(game, (0, 0))
            for number in sorted(game.dissipated):
                around = [n for n in game.neighbours(number) if n not in game.dissipated]
                safe = [n for n in around if n not in game.traps]
                if safe and game.energy(number) == 1:
                    break
            game.point(safe[0][0] + 0.5, safe[0][1] + 0.5, alt=True)
            game.point(number[0] + 0.5, number[1] + 0.5, alt=True)
            self.assertIn("life", game.said)
            assert game.advice is not None
            self.assertEqual(game.advice.light, {safe[0]})


class VaultTests(unittest.TestCase):
    def setUp(self) -> None:
        self.game = PracticeVault(2, VAULT_LESSON)
        begin(self.game, (0, 0))

    def test_its_charms_come_in_turn_each_from_a_button_and_do_what_they_say(self) -> None:
        game = self.game
        self.assertEqual(game.said, words.VAULT_FIRST)
        clear(game, (0, 0))
        self.assertEqual((game.said, game.charms[Kind.DOWSE]), (words.ROD, 1))
        self.assertEqual([tool.key for tool in tools(game) if tool.ready], ["dowse"])
        sealed = len(game.seals)
        use_tool(game, "dowse")
        if game.said == words.ROD_USED:
            self.assertEqual((len(game.seals), game.charms[Kind.DOWSE]), (sealed + 1, 0))
        else:
            self.assertEqual((game.said, game.charms[Kind.DOWSE]), (words.ROD_KEPT, 1))
        clear(game, (1, 0))
        self.assertEqual((game.said, game.uncovered), (words.WARD, {(0, 0), (0, 1)}))
        use_tool(game, "ward")
        self.assertEqual((game.said, game.charms[Kind.WARD]), (words.WARD_KEPT, 1), "zone done")
        begin(game, (0, 1))
        use_tool(game, "ward")
        hold(game, hidden(game))
        self.assertEqual((game.said, game.lives), (words.WARDED, 3))
        hold(game, hidden(game))
        self.assertEqual((game.said, game.lives), (words.vault_trap_text(2), 2))
        clear(game, (0, 1))
        use_tool(game, "heart")
        self.assertEqual((game.said, game.lives), (words.HEART_USED, 3))
        use_tool(game, "heart")
        self.assertEqual(game.lives, 3, "none left")
        clear(game, (1, 1))
        self.assertTrue(game.won)
        self.assertEqual((game.said, tools(game)), (VAULT_LESSON.done, ()))

    def test_its_last_sector_is_a_cross_explained_at_the_first_touch_in_it(self) -> None:
        game = self.game
        self.assertNotIn("Cross", drawn(game), "its zone is covered")
        clear(game, (0, 0))
        clear(game, (1, 0))
        self.assertIn("Cross", drawn(game))
        self.assertEqual(set(game.counted((7, 7))), {(7, 6), (6, 7), (8, 7), (7, 8)})
        self.assertEqual(set(game.counted((5, 5))), {(6, 5), (4, 5), (5, 6)}, "within its zone")
        self.assertEqual(set(game.counted((4, 7))), set(game.neighbours((4, 7))), "plain")
        hold(game, (1, 7))
        self.assertNotEqual(game.said, words.CROSS)
        hold(game, next(c for c in game.sectors.cells(MARKED) if c in game.traps))
        self.assertIn("life", game.said, "a trap is more pressing")
        safe = [c for c in game.sectors.cells(MARKED) if c not in game.traps | game.dissipated]
        hold(game, safe[0])
        self.assertEqual(game.said, words.CROSS)
        hold(game, safe[1])
        self.assertNotEqual(game.said, words.CROSS, "once is enough")

    def test_every_deal_of_the_cross_opens_by_reasoning(self) -> None:
        for seed in range(30):
            game = PracticeVault(seed, VAULT_LESSON)
            game.uncovered.add((0, 1))
            hold(game, (seed % 10, 5 + seed % 5))
            for _ in range(60):
                if game.solved >= {(0, 1), (1, 1)}:
                    break
                show(game)
                assert game.advice is not None
                cell, seals = min(game.advice.light), "to seal it" in game.advice.words
                self.assertEqual(cell in game.traps, seals, f"{seed}: {game.advice.words}")
                game.point(cell[0] + 0.5, cell[1] + 0.5, alt=seals)
            self.assertGreaterEqual(game.solved, {(0, 1), (1, 1)}, seed)

    def test_a_zones_last_life_refills_it_and_the_other_zone_has_its_own(self) -> None:
        game = self.game
        for left in (2, 1, 0):
            hold(game, hidden(game))
            self.assertEqual(game.said, words.vault_trap_text(left))
        self.assertEqual((game.lives, game.over), (3, False))
        hold(game, hidden(game))
        clear(game, (0, 0))
        clear(game, (1, 0))
        begin(game, (0, 1))
        self.assertEqual(lives_text(game), "3/3")

    def test_the_covered_zone_is_drawn_so_until_its_uncovered(self) -> None:
        self.assertIn("Covered", drawn(self.game))
        clear(self.game, (0, 0))
        clear(self.game, (1, 0))
        self.assertNotIn("Covered", drawn(self.game))
        begin(self.game, (0, 1))
        self.game.use(Kind.WARD)
        drawn(self.game)


class RunTests(unittest.TestCase):
    def setUp(self) -> None:
        self.game = PracticeRun(2, HOURGLASS_LESSON)
        begin(self.game, (0, 0))

    def steps(self, seconds: int) -> None:
        for _ in range(seconds * SECOND):
            self.game.step()

    def test_the_sand_waits_while_theres_something_to_read_and_never_ends_it(self) -> None:
        game = self.game
        self.assertEqual(game.said, words.RUN_FIRST)
        self.assertFalse(any(tool.held for tool in tools(game)), "no stopwatch's running")
        assert SPEC.clock is not None
        self.steps(READING)
        self.assertEqual(SPEC.clock(game), 60)
        self.steps(5)
        self.assertEqual(SPEC.clock(game), 55)
        self.steps(55)
        self.assertEqual((game.said, game.seconds_left), (words.SAND_OUT, 60))
        self.assertFalse(game.over)

    def test_a_sector_turns_sand_back_and_uncovers_two_that_say_their_traps(self) -> None:
        game = self.game
        self.assertEqual(drawn(game).count("Covered"), 3)
        sand = game.sand
        clear(game, (0, 0))
        self.assertGreater(game.sand, sand)
        self.assertEqual(game.uncovered, {(0, 0), (1, 0), (0, 1)})
        self.assertEqual(drawn(game).count("4 traps"), 2)
        assert game.advice is not None
        self.assertIn(words.CHOICE, game.advice.words)

    def test_an_upgrade_is_offered_once_and_each_does_what_it_says(self) -> None:
        for key in (up.FULL, up.SPARE, up.EYE):
            with self.subTest(key):
                self.game = game = PracticeRun(2, HOURGLASS_LESSON)
                begin(game, (0, 0))
                self.assertIsNone(offer(game))
                clear(game, (0, 0))
                begin(game, (1, 0))
                clear(game, (1, 0))
                shown = offer(game)
                assert shown is not None
                self.assertEqual(len(shown.choices), 3)
                sand, opened = game.sand, len(game.dissipated)
                self.steps(20)
                begin(game, (0, 1))
                self.assertEqual((game.sand, len(game.dissipated)), (sand, opened), "it waits")
                choose(game, "nothing on offer")
                self.assertIsNotNone(offer(game))
                choose(game, key)
                self.assertIsNone(offer(game))
                self.assertEqual(game.said, words.PICKED)
                begin(game, (0, 1))
                self.assertEqual(game.sand - sand, 20 * SECOND if key == up.FULL else 0)
                self.assertEqual(lives_text(game), "4/4" if key == up.SPARE else "3/3")
                self.assertEqual(len(game.locked), 1 if key == up.EYE else 0)

    def test_its_charms_find_traps_and_stop_the_sand(self) -> None:
        game = self.game
        clear(game, (0, 0))
        self.assertEqual(game.pouch.held[Charm.SCRY], 1)
        use_tool(game, "scry")
        self.assertEqual((game.said, game.pouch.held[Charm.SCRY]), (words.NOTHING, 1), "kept")
        begin(game, (1, 0))
        use_tool(game, "scry")
        self.assertEqual((game.said, len(game.locked)), (words.FOUND, 1))
        clear(game, (1, 0))
        choose(game, up.FULL)
        begin(game, (0, 1))
        clear(game, (0, 1))
        use_tool(game, "watch")
        self.assertEqual(game.said, words.STOPPED)
        self.assertTrue(tools(game)[-1].held, "lit while it runs")
        begin(game, (1, 1))
        clear(game, (1, 1))
        self.assertTrue(game.won)
        self.assertEqual(tools(game), ())

    def test_a_trap_costs_a_life_and_the_last_are_given_back(self) -> None:
        for left in (2, 1, 0):
            hold(self.game, hidden(self.game))
            self.assertEqual(self.game.said, words.run_trap_text(left))
        self.assertEqual((self.game.lives, self.game.over), (3, False))


if __name__ == "__main__":
    unittest.main()
