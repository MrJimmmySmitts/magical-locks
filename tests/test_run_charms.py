"""The charms a run of The Hourglass carries, and what each sector gives."""

from __future__ import annotations

import unittest

from arcadekit.core import STEPS_A_SECOND
from arcadeshell.play import Play
from test_hourglass import RIGHT, clear, touch, trap

from magicallocks.hourglass import LIVES, MIDDLE, Run, sand_for
from magicallocks.runcharms import (
    BONUS_SECONDS,
    BONUS_XP,
    CHARMS,
    GIFTS,
    WATCH_SECONDS,
    Bonus,
    Charm,
)
from magicallocks.spec import SPEC
from magicallocks.words import says


def carrying(*charms: Charm) -> Run:
    """Return a run in its first sector, touched, carrying ``charms``."""
    run = Run(7)
    touch(run)
    for charm in charms:
        run.pouch.held[charm] += 1
    return run


def nearly(bonus: Bonus) -> Run:
    """Return a run whose next sector cleared gives ``bonus``."""
    run = Run(7)
    run.solved |= {(n, 0) for n in range(GIFTS.index(bonus))}
    return run


def steps(run: Run, seconds: int) -> None:
    """Move ``run`` on by ``seconds``."""
    for _ in range(seconds * STEPS_A_SECOND):
        run.step()


class GiftTests(unittest.TestCase):
    def test_sectors_give_charms_and_bonuses_in_turn(self) -> None:
        run = Run(7)
        clear(run)
        self.assertIn("a scrying stone", says(run))
        self.assertEqual([run.pouch.held[charm] for charm in CHARMS], [1, 0, 0])
        self.assertEqual([type(gift) is Bonus for gift in GIFTS], [0, 0, 1, 0, 0, 0, 1, 0])

    def test_a_bonus_is_added_at_once(self) -> None:
        plain = sand_for(10, GIFTS.index(Bonus.SAND))
        run = nearly(Bonus.SAND)
        before = run.seconds_left
        clear(run)
        self.assertEqual(run.seconds_left - before, plain + BONUS_SECONDS)
        self.assertEqual(says(run), f"Sector cleared · +{plain} s · +{BONUS_SECONDS} s more")
        self.assertEqual(sum(run.pouch.held.values()), 0)

    def test_with_no_life_lost_a_life_is_xp_instead(self) -> None:
        run, plain = nearly(Bonus.LIFE), nearly(Bonus.SAND)
        clear(run)
        clear(plain)
        self.assertEqual((run.lives, run.most_lives), (LIVES, LIVES), "they never pile up")
        self.assertIn(f"+{BONUS_XP} XP", says(run))
        self.assertEqual(run.climb.xp - plain.climb.xp, BONUS_XP)

    def test_a_life_given_to_one_who_has_lost_some_is_one_back(self) -> None:
        run = nearly(Bonus.LIFE)
        touch(run)
        run.dissipate(trap(run))
        clear(run)
        self.assertEqual((run.lives, run.most_lives), (LIVES, LIVES))
        self.assertIn("+1 ❤️", says(run))


class CharmTests(unittest.TestCase):
    def test_a_scrying_stone_finds_a_trap_in_the_open_sector_at_one_press(self) -> None:
        run = carrying(Charm.SCRY)
        opened = set(run.dissipated)
        self.assertTrue(run.use(Charm.SCRY))
        self.assertEqual((len(run.locked), run.dissipated), (1, opened))
        self.assertTrue(run.locked <= run.traps)
        self.assertEqual((run.pouch.held[Charm.SCRY], says(run)), (0, "A trap found"))
        self.assertFalse(run.use(Charm.SCRY), "none left")

    def test_a_tuning_fork_finds_the_nearest_trap_along_an_open_edge(self) -> None:
        for seed in range(20):
            run = Run(seed)
            touch(run)
            run.pouch.held[Charm.FORK] = 1
            edge = [stone for stone in run.hidden_in(run.touched)
                    if any(n in run.dissipated for n in run.neighbours(stone))]  # fmt: skip
            self.assertTrue(run.use(Charm.FORK))
            (found,) = run.locked
            x, y = run.touched
            away = {stone: (stone[0] - x) ** 2 + (stone[1] - y) ** 2 for stone in edge}
            self.assertEqual(away[found], min(away.values()))

    def test_those_already_sealed_are_only_found_last(self) -> None:
        for charm in (Charm.SCRY, Charm.FORK):
            run = carrying(charm)
            hidden = run.hidden_in(run.touched)
            spare = next(s for s in hidden if any(n in run.dissipated for n in run.neighbours(s)))
            run.seals |= set(hidden) - {spare}
            run.use(charm)
            self.assertEqual(run.locked, {spare})

    def test_with_nothing_left_where_you_are_another_open_sector_is_looked_in(self) -> None:
        for charm in (Charm.SCRY, Charm.FORK):
            run = Run(7)
            clear(run)
            run.pouch.held[charm] = 2
            self.assertFalse(run.use(charm), "none anywhere: the next sector isn't open yet")
            self.assertEqual(run.pouch.held[charm], 2, "kept")
            self.assertIn("Nothing to find", says(run))
            touch(run, RIGHT)
            run.touched = (run.sectors.box(MIDDLE)[0], run.sectors.box(MIDDLE)[1])
            self.assertTrue(run.use(charm))
            self.assertEqual({run.sectors.of(stone) for stone in run.locked}, {RIGHT})

    def test_a_stopwatch_stops_the_sand_even_into_a_new_sector(self) -> None:
        run = carrying(Charm.WATCH, Charm.WATCH)
        before = run.sand
        self.assertTrue(run.use(Charm.WATCH))
        self.assertIn("stands still", says(run))
        steps(run, WATCH_SECONDS - 1)
        clear(run)
        after = run.sand
        self.assertGreater(after, before)
        touch(run, RIGHT)
        steps(run, 1)
        self.assertEqual(run.sand, after, "the new sector takes none of it away")
        steps(run, 1)
        self.assertEqual(run.sand, after - STEPS_A_SECOND)

    def test_none_is_used_before_the_run_starts(self) -> None:
        run = Run(7)
        run.pouch.held[Charm.WATCH] = 1
        self.assertFalse(run.use(Charm.WATCH))

    def test_each_has_a_button_ready_when_it_can_be_used(self) -> None:
        play = Play(SPEC, 7, "hourglass.standard")
        run = play.game
        assert isinstance(run, Run)
        self.assertEqual([t.name for t in play.tools()], ["Scry", "Tuning fork", "Stopwatch"])
        self.assertFalse(any(tool.ready for tool in play.tools()))
        clear(run)
        self.assertEqual([tool.ready for tool in play.tools()], [True, False, False])
        run.pouch.held[Charm.WATCH] = 1
        self.assertEqual(play.use_tool("watch"), "")
        watch = play.tools()[2]
        self.assertEqual((watch.count, watch.held, watch.ready), (0, True, False), "running")
        run.end()
        self.assertEqual(play.tools(), ())


if __name__ == "__main__":
    unittest.main()
