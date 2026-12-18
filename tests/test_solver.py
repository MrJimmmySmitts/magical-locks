"""Tests for reasoning a lock open, and for dealing locks that need no guess."""

from __future__ import annotations

import random
import unittest

from magicallocks.sectors import Sectors
from magicallocks.setting import set_traps
from magicallocks.solver import Reasoner, neighbour_table


def cells(columns: int, *pairs: tuple[int, int]) -> list[int]:
    """Return the stones at ``pairs`` by number, for a lock ``columns`` wide."""
    return [x + y * columns for x, y in pairs]


class NeighbourTests(unittest.TestCase):
    def test_corners_edges_and_the_middle(self) -> None:
        table = neighbour_table(4, 3)
        self.assertEqual(table[0], (1, 4, 5))
        self.assertEqual(len(table[1]), 5)
        self.assertEqual(len(table[5]), 8)
        self.assertEqual(table[11], (6, 7, 10))


class TableTests(unittest.TestCase):
    def test_each_shape_s_table_is_worked_out_once(self) -> None:
        # (Every deal asks for it; working it out each time cost a vault zone 45 ms.)
        self.assertIs(neighbour_table(64, 64), neighbour_table(64, 64))


class ReasonerTests(unittest.TestCase):
    def test_a_lock_of_singles_opens_with_every_trap_found(self) -> None:
        traps = cells(5, (4, 0))
        reasoner = Reasoner(5, 5, traps, cells(5, (0, 4))[0])
        self.assertTrue(reasoner.solve())
        self.assertEqual(reasoner.safe_left, 0)
        self.assertFalse(any(reasoner.opened[trap] for trap in traps), "never opens a trap")

    def test_pairs_find_what_single_numbers_cant(self) -> None:
        # A 1-2-1 along a wall: the 2 alone and each 1 alone say nothing; together, the
        # traps are under the 1s.
        #   . . . . .
        #   . 1 2 1 .   <- (seen from below)
        #   T . . . T ...
        traps = cells(5, (0, 0), (4, 0))
        reasoner = Reasoner(5, 4, traps, cells(5, (2, 3))[0])
        self.assertTrue(reasoner.solve())

    def test_where_reasoning_stops_it_says_where(self) -> None:
        # The count and two numbers together would settle the top row, but the reasoner
        # doesn't combine them: it stops, and a deal moves a trap rather than risk a guess.
        #   ? ? T ?
        #   T . . .
        #   . . . ^
        traps = cells(4, (2, 0), (0, 1))
        reasoner = Reasoner(4, 3, traps, cells(4, (3, 2))[0])
        self.assertFalse(reasoner.solve())
        self.assertEqual(reasoner.sealed[traps[1]], 1, "the trap it could find is sealed")
        border, unseen = reasoner.stuck()
        self.assertEqual(border, cells(4, (0, 0), (2, 0), (3, 0)))
        self.assertEqual(unseen, [])

    def test_the_traps_left_settle_the_end(self) -> None:
        # A wall of traps down the middle: the 3 beside it seals the wall, and then the
        # count (none left) clears the far side, which no number can see.
        #   . . T . .
        #   ^ . T . .
        #   . . T . .
        traps = cells(5, (2, 0), (2, 1), (2, 2))
        reasoner = Reasoner(5, 3, traps, cells(5, (0, 1))[0])
        self.assertTrue(reasoner.solve())
        self.assertEqual(reasoner.seals_left, 0)

    def test_it_starts_from_what_the_player_knows(self) -> None:
        # The stuck lock above, with the top-left stone known: the rest follows.
        traps = cells(4, (2, 0), (0, 1))
        known = Reasoner(4, 3, traps, cells(4, (3, 2))[0], cells(4, (0, 0)), cells(4, (0, 1)))
        self.assertTrue(known.solve())

    def test_after_a_move_it_reasons_on_as_a_fresh_start_would(self) -> None:
        for seed in range(30):
            chance = random.Random(seed)
            spaces = [cell for cell in range(16 * 16) if cell not in (0, 1, 16, 17)]
            traps = set(chance.sample(spaces, 48))
            reasoner = Reasoner(16, 16, traps, 0)
            if reasoner.solve():
                continue
            border, unseen = reasoner.stuck()
            trap = next(cell for cell in border if cell in traps)
            free = [c for c in unseen if c not in traps]
            to = (free or [c for c in spaces if c not in traps and c not in border])[0]
            reasoner.move(trap, to)
            moved = (traps - {trap}) | {to}
            fresh = Reasoner(16, 16, moved, 0)
            self.assertEqual(reasoner.solve(), fresh.solve(), f"seed {seed}")
            self.assertEqual(reasoner.opened, fresh.opened, f"seed {seed}")
            self.assertEqual(reasoner.sealed, fresh.sealed, f"seed {seed}")


class DealingTests(unittest.TestCase):
    def test_a_deal_has_its_traps_off_the_quiet_patch_and_needs_no_guess(self) -> None:
        for seed in range(25):
            chance = random.Random(seed)
            first = (seed % 16, (seed * 3) % 16)
            traps = set_traps(chance, 16, 16, 40, first)
            self.assertEqual(len(traps), 40)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    self.assertNotIn((first[0] + dx, first[1] + dy), traps, f"seed {seed}")
            numbered = cells(16, *traps)
            self.assertTrue(Reasoner(16, 16, numbered, cells(16, first)[0]).solve())

    def test_a_deal_round_what_is_known_needs_no_guess_from_it(self) -> None:
        # The left half of a chest is known, as after a reset; the rest is dealt afresh.
        known_open = {(x, y) for x in range(8) for y in range(16) if (x, y) != (3, 3)}
        known_traps = {(3, 3)}
        for seed in range(10):
            traps = set_traps(random.Random(seed), 16, 16, 30, (12, 8), known_open, known_traps)
            self.assertEqual(len(traps), 30)
            self.assertFalse(traps & (known_open | known_traps), "none on a known stone")
            everything = cells(16, *traps, *known_traps)
            reasoner = Reasoner(16, 16, everything, cells(16, (12, 8))[0],
                                cells(16, *known_open), cells(16, *known_traps))  # fmt: skip
            self.assertTrue(reasoner.solve(), f"seed {seed}")

    def test_a_seed_always_deals_the_same_lock(self) -> None:
        deal = [set_traps(random.Random(9), 30, 16, 99, (5, 5)) for _ in range(2)]
        self.assertEqual(deal[0], deal[1])

    def test_too_many_traps_for_the_room_fill_what_room_there_is(self) -> None:
        traps = set_traps(random.Random(1), 4, 4, 99, (0, 0))
        self.assertEqual(len(traps), 16 - 4, "everything but the first stone and round it")

    def test_a_lock_with_no_room_to_mend_is_dealt_as_it_falls(self) -> None:
        # Three stones and a trap: every deal is a guess, and there's nowhere to move it.
        traps = set_traps(random.Random(2), 5, 1, 1, (0, 0))
        self.assertEqual(len(traps), 1)


class SectorsTests(unittest.TestCase):
    def test_a_lock_not_a_whole_number_of_sectors_has_narrow_ones_at_its_edges(self) -> None:
        sectors = Sectors(10, 7, 4)
        self.assertEqual((sectors.across, sectors.down, len(sectors)), (3, 2, 6))
        self.assertEqual(sectors.box((2, 1)), (8, 4, 2, 3))
        self.assertEqual(len(list(sectors.cells((2, 1)))), 6)
        self.assertEqual(sectors.of((9, 6)), (2, 1))
        self.assertEqual(sum(len(list(sectors.cells(s))) for s in sectors), 70)

    def test_a_side_below_one_is_one(self) -> None:
        self.assertEqual(len(Sectors(2, 2, 0)), 4)


if __name__ == "__main__":
    unittest.main()
