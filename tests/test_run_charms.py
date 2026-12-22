"""The charms a run of The Hourglass carries: one a sector, used from their buttons."""

from __future__ import annotations

import unittest

from arcadekit.core import STEPS_A_SECOND
from arcadeshell.play import Play
from test_hourglass import RIGHT, clear, touch, trap

from magicallocks.hourglass import LIVES, Run
from magicallocks.runcharms import CHARMS, GLASS_SECONDS, Charm
from magicallocks.spec import SPEC
from magicallocks.words import says


def carrying(*charms: Charm) -> Run:
    """Return a run in its first sector, touched, carrying ``charms``."""
    run = Run(7)
    touch(run)
    for charm in charms:
        run.pouch.held[charm] += 1
    return run


class CharmTests(unittest.TestCase):
    def test_a_sector_gives_the_next_in_turn(self) -> None:
        run = Run(7)
        clear(run)
        self.assertIn("a ward", says(run))
        clear(run, RIGHT)
        self.assertEqual([run.pouch.held[charm] for charm in CHARMS], [1, 1, 0, 0])

    def test_a_ward_soaks_up_one_trap_and_only_one_is_raised(self) -> None:
        run = carrying(Charm.WARD, Charm.WARD)
        self.assertTrue(run.use(Charm.WARD))
        self.assertFalse(run.use(Charm.WARD), "one's up")
        hit = trap(run)
        run.dissipate(hit)
        self.assertEqual((run.lives, says(run)), (LIVES, "The ward took the trap"))
        self.assertTrue(run.revealed(hit))
        run.dissipate(trap(run))
        self.assertEqual(run.lives, LIVES - 1)

    def test_a_ward_takes_one_trap_of_a_number_cleared_round_wrongly(self) -> None:
        for seed in range(60):
            run = Run(seed)
            touch(run)
            run.pouch.warded = True
            for cell in sorted(run.dissipated):
                around = list(run.neighbours(cell))
                safe = [n for n in around if n not in run.traps and n not in run.dissipated]
                if sum(n in run.traps for n in around) == 2 and len(safe) >= 2:
                    run.seals |= set(safe[:2])
                    run.chord(cell)
                    self.assertEqual((run.lives, len(run.locked)), (LIVES, 1))
                    return
        self.fail("no such number dealt")

    def test_a_scrying_stone_finds_a_trap_where_it_is_touched(self) -> None:
        run = carrying(Charm.SCRY)
        self.assertTrue(run.use(Charm.SCRY))
        self.assertFalse(run.use(Charm.SCRY), "put down again")
        run.use(Charm.SCRY)
        opened = set(run.dissipated)
        touch(run, at=(0, 9))
        self.assertEqual((len(run.locked), run.dissipated), (1, opened), "the touch only finds")
        self.assertEqual((run.pouch.held[Charm.SCRY], says(run)), (0, "A trap found"))

    def test_a_scrying_stone_with_nothing_to_find_is_kept(self) -> None:
        run = Run(7)
        clear(run)
        run.pouch.held[Charm.SCRY] = 1
        run.use(Charm.SCRY)
        touch(run, RIGHT)
        self.assertEqual((run.pouch.held[Charm.SCRY], run.pouch.scrying), (1, False))
        self.assertIn("Nothing to find", says(run))
        self.assertNotIn(RIGHT, run.dealt)

    def test_a_dowsing_rod_seals_a_proven_trap_or_is_kept(self) -> None:
        run = carrying(Charm.DOWSE)
        self.assertTrue(run.use(Charm.DOWSE))
        self.assertEqual((len(run.locked), run.pouch.held[Charm.DOWSE]), (1, 0))
        run = Run(7)
        clear(run)
        run.pouch.held[Charm.DOWSE] = 1
        self.assertFalse(run.use(Charm.DOWSE), "the sector's cleared")
        self.assertEqual(run.pouch.held[Charm.DOWSE], 1)

    def test_an_hourglass_turns_sand_back(self) -> None:
        run = carrying(Charm.GLASS)
        before = run.sand
        run.use(Charm.GLASS)
        self.assertEqual(run.sand - before, GLASS_SECONDS * STEPS_A_SECOND)
        self.assertFalse(run.use(Charm.GLASS), "none left")

    def test_none_is_used_before_the_run_starts(self) -> None:
        run = Run(7)
        run.pouch.held[Charm.GLASS] = 1
        self.assertFalse(run.use(Charm.GLASS))

    def test_each_has_a_button_ready_when_it_can_be_used(self) -> None:
        play = Play(SPEC, 7, "hourglass.standard")
        run = play.game
        assert isinstance(run, Run)
        self.assertEqual([tool.name for tool in play.tools()], ["Ward", "Scry", "Dowse", "Glass"])
        self.assertFalse(any(tool.ready for tool in play.tools()))
        clear(run)
        self.assertEqual([tool.ready for tool in play.tools()], [True, False, False, False])
        self.assertEqual(play.use_tool("ward"), "")
        ward = play.tools()[0]
        self.assertEqual((ward.count, ward.held, ward.ready), (0, True, False), "raised")
        run.end()
        self.assertEqual(play.tools(), ())


if __name__ == "__main__":
    unittest.main()
