"""What's in force in a run: the upgrades and unlocks are rules, told of its moments."""

from __future__ import annotations

import random
import unittest

from arcadekit.core import STEPS_A_SECOND
from arcadekit.rules import Rule, Rules
from test_hourglass import RIGHT, clear, touch, trap

from magicallocks import upgrades as up
from magicallocks.hourglass import LIVES, MIDDLE, START_SECONDS, Run, sand_for
from magicallocks.lock import Cell
from magicallocks.runlesson import PICKS
from magicallocks.runrules import RunRule
from magicallocks.unlocks import HOLDS, POCKET, UNLOCKS, Glass


class Curse(RunRule):
    """One made here: the run knows nothing of it."""

    def __init__(self) -> None:
        """Be a curse, told of nothing yet."""
        super().__init__("curse", "Curse", "For the test")
        self.__dict__["told"] = []

    @property
    def said(self) -> list[str]:
        """Return what it's been told, in order."""
        told: list[str] = self.__dict__["told"]
        return told

    def begun(self, run: Run) -> None:
        """Take a life."""
        run.more_lives(-1)
        self.said.append("begun")

    def dealt(self, run: Run, cell: Cell, chance: random.Random) -> None:
        """Note where."""
        del chance
        self.said.append(f"dealt {run.sectors.of(cell)}")

    def cleared(self, run: Run) -> None:
        """Note how many."""
        self.said.append(f"cleared {len(run.solved)}")

    def more_sand(self) -> int:
        """Return none at all: a hundred in a hundred less."""
        return -100

    def spares(self, run: Run) -> bool:
        """Spare the first trap."""
        self.said.append("trap")
        return not run.locked

    def saves(self, run: Run) -> bool:
        """Note it, and don't."""
        self.said.append("out")
        return False


class RuleTests(unittest.TestCase):
    def test_every_upgrade_and_unlock_is_a_rule_of_its_own_class(self) -> None:
        every = (*up.BY_KEY.values(), *UNLOCKS)
        self.assertEqual((len(up.BY_KEY), len(UNLOCKS)), (12, 5))
        self.assertEqual(len({type(each) for each in every}), 17)
        for each in every:
            self.assertIsInstance(each, Rule)
            self.assertTrue(each.name and each.text)

    def test_a_new_one_does_its_part_without_the_run_knowing_which_it_is(self) -> None:
        curse, run = Curse(), Run(7)
        run.taken.rules = Rules([curse])
        curse.begun(run)
        self.assertEqual((run.lives, run.most_lives), (LIVES - 1, LIVES - 1))
        touch(run)
        run.dissipate(trap(run))
        self.assertEqual(run.lives, LIVES - 1, "spared")
        before = run.sand
        clear(run)
        self.assertEqual(run.sand, before, "nothing turned back")
        self.assertGreater(sand_for(run.traps_at(MIDDLE), 0), 0)
        run.sand = 1
        run.offered = ()
        run.step()
        self.assertTrue(run.over)
        self.assertEqual(curse.said, ["begun", f"dealt {MIDDLE}", "trap", "cleared 1", "out"])

    def test_one_taken_twice_is_in_force_twice(self) -> None:
        run = Run(7)
        for _ in range(2):
            run.taken.take(up.DEEP)
        self.assertEqual(run.traps_at(RIGHT), 12 + 2 * up.DEEP_TRAPS)
        self.assertEqual(run.taken.times(up.DEEP), 2)

    def test_the_last_grains_are_used_once_for_each_taken(self) -> None:
        run = Run(7)
        for _ in range(2):
            run.taken.take(up.LAST)
        touch(run)
        for saved in (1, 2):
            run.sand = 1
            run.step()
            self.assertEqual((run.over, run.saved), (False, saved))
            self.assertEqual(run.sand, up.LAST_SECONDS * STEPS_A_SECOND)
        run.sand = 1
        run.step()
        self.assertTrue(run.over)

    def test_a_glass_puts_an_unlock_in_force_for_each_full_crystal(self) -> None:
        self.assertEqual(Glass().rules, ())
        keys = [each.key for each in Glass(0, HOLDS).rules]
        self.assertEqual({key: keys.count(key) for key in keys},
                         {each.key: each.most for each in UNLOCKS})  # fmt: skip
        one = Run(7, Glass(0, {POCKET: 15}))
        self.assertEqual((sum(one.pouch.held.values()), one.seconds_left), (1, START_SECONDS))

    def test_the_tutorial_offers_the_runs_own_upgrades(self) -> None:
        self.assertEqual([each.key for each in PICKS], [up.FULL, up.SPARE, up.EYE])
        self.assertTrue(all(each is up.BY_KEY[each.key] for each in PICKS))


if __name__ == "__main__":
    unittest.main()
