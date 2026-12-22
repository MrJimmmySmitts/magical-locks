"""The upgrades a run of The Hourglass offers, and what each does."""

from __future__ import annotations

import random
import unittest

from arcadekit.core import STEPS_A_SECOND
from arcadeshell.offer import WAIT
from arcadeshell.play import Play
from test_hourglass import RIGHT, clear, touch, trap

from magicallocks import upgrades as up
from magicallocks.hourglass import LIVES, MIDDLE, THICKEST, Run, sand_for
from magicallocks.sectors import Sector
from magicallocks.solver import Reasoner
from magicallocks.spec import SPEC
from magicallocks.words import says

LEFT: Sector = (MIDDLE[0] - 1, MIDDLE[1])


def levelled(seed: int = 7) -> Run:
    """Return a run just come to level 2: two sectors cleared, an upgrade to pick."""
    run = Run(seed)
    clear(run)
    clear(run, RIGHT)
    return run


def having(*keys: str) -> Run:
    """Return a run in its first sector, touched, with the upgrades ``keys`` taken."""
    run = Run(7)
    for key in keys:
        run.offered = tuple(each for path in up.PATHS.values() for each in path if each.key == key)
        run.level_ups = 1
        run.take(key)
    touch(run)
    return run


def seconds(run: Run, count: float) -> None:
    """Move ``run`` on by ``count`` seconds."""
    for _ in range(round(count * STEPS_A_SECOND)):
        run.step()


class OfferTests(unittest.TestCase):
    def test_a_level_stops_the_run_for_one_of_three_from_different_paths(self) -> None:
        run = levelled()
        self.assertEqual((run.level, len(run.offered)), (2, 3))
        paths = {path for path, ups in up.PATHS.items() for each in ups if each in run.offered}
        self.assertEqual(len(paths), 3)
        before = (run.sand, run.ticks, len(run.dissipated))
        seconds(run, 5)
        touch(run, LEFT)
        self.assertEqual((run.sand, run.ticks, len(run.dissipated)), before, "it stands still")
        run.take("nonsense")
        self.assertEqual(len(run.offered), 3)
        run.take(run.offered[1].key)
        self.assertEqual(run.offered, ())
        touch(run, LEFT)
        self.assertGreater(len(run.dissipated), before[2])

    def test_the_same_run_offers_the_same_and_another_differs(self) -> None:
        self.assertEqual(levelled().offered, levelled().offered)
        self.assertGreater(len({levelled(seed).offered for seed in range(8)}), 1)

    def test_nothing_is_offered_past_its_most_and_something_always_is(self) -> None:
        taken, chance = up.Taken(), random.Random(3)
        for _ in range(60):
            cards = taken.offer(chance)
            self.assertTrue(cards)
            for card in cards:
                self.assertLess(taken.times(card.key), card.most)
            taken.upgrades.take(cards[0].key)
        self.assertEqual([card.key for card in taken.offer(chance)], [up.FULL], "all that's left")

    def test_two_levels_at_once_are_two_picks(self) -> None:
        run = levelled()
        run.level_ups += 1
        run.take(run.offered[0].key)
        self.assertEqual(len(run.offered), 3)
        run.take(run.offered[0].key)
        self.assertEqual(run.offered, ())

    def test_the_screens_show_the_offer_and_take_the_pick(self) -> None:
        play = Play(SPEC, 7, "hourglass.standard")
        run = play.game
        assert isinstance(run, Run)
        self.assertIsNone(play.offer())
        clear(run)
        clear(run, RIGHT)
        offer = play.offer()
        assert offer is not None
        self.assertEqual((offer.title, offer.choices), ("Level 2 · pick one", run.offered))
        play.tick(1 / 60)
        play.tick(WAIT)
        key = offer.choices[0].key
        self.assertTrue(play.choose(key))
        self.assertEqual(run.taken.times(key), 1)
        self.assertIsNone(Play(SPEC, 7, "trinket.standard").offer(), "a lock offers nothing")


class SandTests(unittest.TestCase):
    def test_a_glass_gives_sand_at_once(self) -> None:
        plain = having().seconds_left
        self.assertEqual(having(up.FULL).seconds_left, plain + up.FULL_SECONDS)
        self.assertEqual(having(up.DEEP).seconds_left, plain + up.DEEP_SECONDS)

    def test_golden_sand_is_a_tenth_more_from_a_sector(self) -> None:
        run = having(up.RICH, up.RICH)
        before = run.seconds_left
        clear(run)
        self.assertEqual(run.seconds_left - before, sand_for(10, 0) * 120 // 100)

    def test_a_held_breath_stands_the_sand_still_in_each_new_sector(self) -> None:
        run = having(up.STILL)
        before = run.sand
        seconds(run, up.STILL_SECONDS)
        self.assertEqual(run.sand, before)
        seconds(run, 1)
        self.assertEqual(run.sand, before - STEPS_A_SECOND)
        clear(run)
        before = run.sand
        touch(run, RIGHT)
        seconds(run, up.STILL_SECONDS)
        self.assertEqual(run.sand, before)

    def test_the_last_grains_turn_back_once(self) -> None:
        run = having(up.LAST)
        run.sand = 1
        run.step()
        self.assertEqual((run.over, run.seconds_left), (False, up.LAST_SECONDS))
        self.assertIn("The last grains", says(run))
        run.sand = 1
        run.step()
        self.assertTrue(run.over)

    def test_haste_makes_the_sand_fall_faster_and_the_warning_still_comes(self) -> None:
        run = having(up.HUNGRY, up.RESTLESS)
        before = run.sand
        seconds(run, 10)
        self.assertEqual(before - run.sand, 12 * STEPS_A_SECOND, "a fifth faster")
        warned = False
        while not run.over:
            run.step()
            warned = warned or says(run) == "The sand is running low"
        self.assertTrue(warned)


class LifeTests(unittest.TestCase):
    def test_lives_are_added_and_mended_only_up_to_the_most(self) -> None:
        run = having(up.SPARE, up.RESTLESS, up.MEND)
        self.assertEqual((run.lives, run.most_lives), (LIVES + 3, LIVES + 3))
        run.dissipate(trap(run))
        x, y = MIDDLE
        run.solved |= {(x + n, y + 5) for n in range(up.MENDED_EVERY - 1)}
        clear(run)
        self.assertEqual(run.lives, LIVES + 3, "the eighth sector gave it back")

    def test_a_charmed_life_keeps_a_life_about_half_the_time_and_takes_no_sand(self) -> None:
        spared = 0
        for seed in range(200):
            run = Run(seed)
            run.taken.upgrades.take(up.LUCK)
            touch(run)
            before, hit = run.sand, trap(run)
            run.dissipate(hit)
            self.assertEqual(run.sand, before)
            self.assertIn(hit, run.locked, "sealed either way")
            if run.lives == LIVES:
                spared += 1
                self.assertEqual(says(run), "A charmed life · ❤️ kept")
            else:
                self.assertEqual(run.lives, LIVES - 1)
                self.assertEqual(says(run), "−1 ❤️ · 2 left")
        self.assertTrue(80 <= spared <= 120, spared)

    def test_a_traps_note_is_gone_sooner_than_any_other(self) -> None:
        run = having()
        run.dissipate(trap(run))
        seconds(run, 0.6)
        self.assertNotEqual(says(run), "")
        seconds(run, 0.2)
        self.assertEqual(says(run), "")


class HintTests(unittest.TestCase):
    def test_a_keen_eye_finds_traps_in_a_new_sector(self) -> None:
        run = having(up.EYE, up.EYE)
        self.assertEqual(len(run.locked), 2)
        self.assertTrue(run.locked <= run.traps & run.seals)
        self.assertEqual(run.traps_left, 8)

    def test_a_second_patch_opens_where_there_is_one(self) -> None:
        more = 0
        for seed in range(20):
            plain, wide = Run(seed), Run(seed)
            wide.taken.upgrades.take(up.WIDE)
            for run in (plain, wide):
                touch(run, at=(0, 0))
            self.assertLessEqual(plain.dissipated, wide.dissipated)
            self.assertFalse(wide.dissipated & wide.traps)
            more += len(wide.dissipated) > len(plain.dissipated)
        self.assertGreater(more, 0)


class BargainTests(unittest.TestCase):
    def test_a_deep_glass_thickens_only_sectors_not_touched_yet(self) -> None:
        run = Run(7)
        clear(run)
        before = run.look()
        run.taken.upgrades.take(up.DEEP)
        self.assertNotEqual(run.look(), before, "the counts are drawn again")
        self.assertEqual((run.traps_at(MIDDLE), run.traps_at(RIGHT)), (10, 12 + up.DEEP_TRAPS))
        far = (MIDDLE[0] + 9, MIDDLE[1])
        self.assertEqual(run.traps_at(far), THICKEST)
        touch(run, RIGHT)
        dealt = sum(cell in run.traps for cell in run.sectors.cells(RIGHT))
        self.assertEqual(dealt, 12 + up.DEEP_TRAPS)

    def test_the_thickest_sector_still_needs_no_guess(self) -> None:
        for seed in range(8):
            run = Run(seed)
            run.taken.upgrades.take(up.DEEP)
            far = (MIDDLE[0] + 9, MIDDLE[1])
            run.uncovered.add(far)
            touch(run, far, (0, 0))
            left, top, side, _side = run.sectors.box(far)
            traps = {(x - left) + (y - top) * side for x, y in run.traps}
            self.assertEqual(len(traps), THICKEST)
            self.assertTrue(Reasoner(side, side, traps, 0).solve())

    def test_a_hungry_mind_learns_half_as_much_again(self) -> None:
        run = having(up.HUNGRY)
        clear(run)
        self.assertEqual(run.climb.xp, 15)


if __name__ == "__main__":
    unittest.main()
