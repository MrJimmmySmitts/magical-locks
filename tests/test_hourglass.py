"""The Hourglass's rules: its sectors, its sand, lives and experience."""

from __future__ import annotations

import unittest

from arcadekit.core import STEPS_A_SECOND, replay
from arcadeshell.play import Play

from magicallocks.hourglass import (
    HOURGLASS,
    LIVES,
    LOW_SECONDS,
    MIDDLE,
    START_SECONDS,
    Run,
    sand_for,
    traps_in,
)
from magicallocks.levels import make_lock
from magicallocks.lock import NEWS_STEPS, Cell
from magicallocks.runcharms import Moment
from magicallocks.sectors import Sector
from magicallocks.solver import Reasoner
from magicallocks.spec import SPEC
from magicallocks.upgrades import RUN_LEVELS
from magicallocks.words import says

RIGHT: Sector = (MIDDLE[0] + 1, MIDDLE[1])


def touch(run: Run, sector: Sector = MIDDLE, at: Cell = (5, 5)) -> Cell:
    """Dissipate a stone of ``sector``; return it."""
    left, top, _width, _height = run.sectors.box(sector)
    cell = (left + at[0], top + at[1])
    run.point(cell[0] + 0.5, cell[1] + 0.5)
    return cell


def clear(run: Run, sector: Sector = MIDDLE) -> None:
    """Clear ``sector`` whole."""
    touch(run, sector)
    for cell in run.sectors.cells(sector):
        if cell not in run.traps:
            run.dissipate(cell)


def trap(run: Run, sector: Sector = MIDDLE) -> Cell:
    """Return a trap of ``sector`` that hasn't gone off or been sealed."""
    return next(c for c in run.sectors.cells(sector) if c in run.traps and c not in run.seals)


class SectorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.run_ = Run(7)

    def test_only_the_middle_is_uncovered_and_a_clear_uncovers_the_four_beside(self) -> None:
        run = self.run_
        touch(run, RIGHT)
        self.assertEqual((run.dissipated, run.seconds), (set(), 0), "covered: nothing happens")
        clear(run)
        x, y = MIDDLE
        self.assertEqual(run.uncovered, {MIDDLE, (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)})
        self.assertEqual((run.score, run.solved), (1, {MIDDLE}))
        clear(run, RIGHT)
        self.assertEqual(run.score, 2, "the score is the sectors")

    def test_the_traps_thicken_from_ten_to_twenty_eight(self) -> None:
        x, y = MIDDLE
        self.assertEqual(
            [traps_in((x + n, y)) for n in (0, 1, 2, 8, 9, 10)], [10, 12, 14, 26, 28, 28]
        )
        self.assertEqual(traps_in((x - 1, y - 1)), 14, "two steps out, walking")

    def test_a_number_counts_the_traps_beside_it_inside_its_own_walls(self) -> None:
        run = self.run_
        clear(run)
        clear(run, RIGHT)
        for sector in (MIDDLE, RIGHT):
            left, top, width, height = run.sectors.box(sector)
            for x, y in run.sectors.cells(sector):
                beside = [
                    (nx, ny) for nx in (x - 1, x, x + 1) for ny in (y - 1, y, y + 1)
                    if (nx, ny) != (x, y)
                    and left <= nx < left + width and top <= ny < top + height
                ]  # fmt: skip
                self.assertEqual(run.energy((x, y)), sum(cell in run.traps for cell in beside))

    def test_each_sector_deals_its_own_traps_quiet_first_and_without_a_guess(self) -> None:
        for seed in range(12):
            run = Run(seed)
            far = (MIDDLE[0] + 9, MIDDLE[1])
            run.uncovered.add(far)
            for sector in (MIDDLE, far):
                left, top, side, _side = run.sectors.box(sector)
                first = touch(run, sector, (0, 0))
                traps = {
                    (x - left) + (y - top) * side
                    for x, y in run.sectors.cells(sector) if (x, y) in run.traps
                }  # fmt: skip
                self.assertEqual(len(traps), traps_in(sector))
                self.assertEqual(run.energy(first), 0, "a quiet patch")
                self.assertTrue(Reasoner(side, side, traps, 0).solve(), "no guess needed")

    def test_a_number_counts_only_inside_its_walls(self) -> None:
        run = self.run_
        clear(run)
        left, top, side, _side = run.sectors.box(MIDDLE)
        corner = (left + side - 1, top + side - 1)
        self.assertEqual(len(list(run.neighbours(corner))), 3)

    def test_a_seed_and_the_same_touches_play_the_same_run(self) -> None:
        run = self.run_
        for at in ((5, 5), (0, 0), (9, 9)):
            touch(run, at=at)
            for _ in range(90):
                run.step()
        again = replay(Run, 7, run.inputs, run.ticks)
        self.assertEqual((again.traps, again.dissipated, again.lives, again.sand),
                         (run.traps, run.dissipated, run.lives, run.sand))  # fmt: skip


class SandTests(unittest.TestCase):
    def test_the_sand_waits_for_the_first_touch_then_runs_out_and_ends_it(self) -> None:
        run = Run(7)
        run.step()
        self.assertEqual(run.seconds_left, START_SECONDS)
        touch(run)
        for _ in range((START_SECONDS - LOW_SECONDS) * STEPS_A_SECOND):
            run.step()
        self.assertEqual(run.seconds_left, LOW_SECONDS)
        self.assertEqual(says(run), "The sand is running low")
        while not run.over:
            run.step()
        self.assertEqual((run.ticks, run.seconds_left), (START_SECONDS * STEPS_A_SECOND, 0))
        self.assertFalse(run.won)
        self.assertEqual(says(run), "Out of sand · 0 sectors · level 1")

    def test_a_sector_turns_sand_back_by_its_traps_a_little_less_each_time(self) -> None:
        self.assertEqual([sand_for(10, 0), sand_for(28, 0)], [40, 76])
        self.assertEqual([sand_for(10, 10), sand_for(28, 50)], [27, 10])
        run = Run(7)
        clear(run)
        self.assertEqual(run.seconds_left, START_SECONDS + 40)
        self.assertEqual(says(run), "Sector cleared · +40 s · a scrying stone")

    def test_the_time_figure_shows_the_sand_and_any_other_locks_time(self) -> None:
        self.assertEqual(SPEC.time_of(Run(1)), START_SECONDS)
        self.assertEqual(SPEC.time_of(make_lock(1, "trinket.standard")), 0)

    def test_a_pause_stops_the_sand_and_hides_the_run(self) -> None:
        play = Play(SPEC, 7, "hourglass.standard")
        run = play.game
        assert isinstance(run, Run)
        touch(run)
        play.set_paused(True)
        play.tick(1.0)
        self.assertEqual((run.seconds_left, play.hidden), (START_SECONDS, True))


class LifeTests(unittest.TestCase):
    def test_a_trap_costs_a_life_and_stays_sealed_and_play_goes_on(self) -> None:
        run = Run(7)
        touch(run)
        opened, hit = set(run.dissipated), trap(run)
        run.dissipate(hit)
        self.assertEqual((run.lives, run.mistake, run.over), (LIVES - 1, None, False))
        self.assertEqual(says(run), "\N{MINUS SIGN}1 ❤️ · 2 left")
        self.assertLessEqual(opened, run.dissipated, "nothing's charged again")
        run.seal(hit)
        self.assertIn(hit, run.seals, "its seal can't be taken off")
        self.assertTrue(run.revealed(hit))
        for _ in range(NEWS_STEPS):
            run.step()
        self.assertEqual(says(run), "")

    def test_the_last_life_ends_it_and_shows_the_traps(self) -> None:
        run = Run(7)
        touch(run)
        for _ in range(LIVES):
            run.dissipate(trap(run))
        self.assertTrue(run.over and not run.won)
        self.assertTrue(run.exposed(trap(run)))
        self.assertEqual(says(run), "Out of lives · 0 sectors · level 1")

    def test_clearing_round_a_number_wrongly_costs_one_life_at_most(self) -> None:
        for seed in range(40):
            run = Run(seed)
            touch(run)
            for cell in sorted(run.dissipated):
                hidden = [n for n in run.neighbours(cell) if n in run.traps]
                safe = [n for n in run.neighbours(cell)
                        if n not in run.traps and n not in run.dissipated]  # fmt: skip
                if len(hidden) == 2 and len(safe) >= 2:
                    run.seals |= set(safe[:2])
                    run.chord(cell)
                    self.assertEqual(run.lives, LIVES - 1)
                    return
        self.fail("no such number dealt")


class ExperienceTests(unittest.TestCase):
    def test_a_sector_pays_its_traps_and_levels_take_more_each_time(self) -> None:
        levels = [RUN_LEVELS.level_for(xp) for xp in (0, 17, 18, 53, 54, 107, 108)]
        self.assertEqual(levels, [1, 1, 2, 2, 3, 3, 4])
        run = Run(7)
        clear(run)
        self.assertEqual((run.climb.xp, run.level), (10, 1))
        clear(run, RIGHT)
        self.assertEqual((run.climb.xp, run.level), (22, 2))
        self.assertEqual(says(run), f"Sector cleared · +{sand_for(12, 1)} s · a tuning fork")
        assert run.news is not None
        self.assertIs(run.news.moment, Moment.CLEARED)

    def test_a_seal_earns_nothing_so_it_tells_nothing(self) -> None:
        run = Run(7)
        touch(run)
        before = (run.climb.xp, run.sand, run.news)
        run.seal(trap(run))
        self.assertEqual((run.climb.xp, run.sand, run.news), before)
        self.assertEqual(run.traps_left, 9)


class VariantTests(unittest.TestCase):
    def test_its_a_mode_of_its_own_open_to_anyone_with_no_difficulties(self) -> None:
        for mode in ("", ".zen", ".standard"):
            run = make_lock(3, HOURGLASS.key + mode)
            assert isinstance(run, Run)
            self.assertEqual((run.lives, run.closed), (LIVES, None))
        group = SPEC.groups[-1]
        self.assertEqual(
            (group.name, group.variants, group.modes),
            ("The Hourglass", ("hourglass-tutorial", HOURGLASS.key), False),
        )


if __name__ == "__main__":
    unittest.main()
