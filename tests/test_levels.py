"""Tests for the arcanist's levels: experience, the sizes each level opens, closed locks."""

from __future__ import annotations

import unittest
from itertools import pairwise
from unittest import mock

from magicallocks import levels
from magicallocks.arcanist import Arcanist
from magicallocks.levels import OPENS, can_open, make_lock
from magicallocks.lock import Size
from magicallocks.modes import Mode
from magicallocks.progress import STEP, TOP, XP, Progress, level_for, xp_for


class ProgressTests(unittest.TestCase):
    def test_each_level_takes_a_little_more(self) -> None:
        needed = [xp_for(level) for level in range(1, TOP + 1)]
        self.assertEqual(needed[:4], [0, STEP, 3 * STEP, 6 * STEP])
        gaps = [later - earlier for earlier, later in pairwise(needed)]
        self.assertEqual(gaps, sorted(gaps))
        self.assertEqual(xp_for(TOP + 5), xp_for(TOP), "nothing past the top")

    def test_levels_from_experience(self) -> None:
        self.assertEqual([level_for(xp) for xp in (0, STEP - 1, STEP, 10**9)], [1, 1, 2, TOP])
        self.assertEqual(Progress(STEP + 1).into, (1, 2 * STEP))
        self.assertTrue(Progress(xp_for(TOP)).top)
        self.assertEqual(Progress(xp_for(TOP)).into, (0, 0))

    def test_a_bigger_lock_teaches_more(self) -> None:
        self.assertEqual([XP[size] for size in Size], sorted(XP[size] for size in Size))
        self.assertEqual(TOP, OPENS[Size.ARCHIVE], "the top level opens the last size")
        self.assertEqual([OPENS[size] for size in Size], sorted(OPENS[size] for size in Size))


class TryingOutTests(unittest.TestCase):
    def test_every_size_is_open_while_the_game_is_tried_out(self) -> None:
        self.assertTrue(levels.ALL_OPEN, "turned off once testing is done")
        for size in Size:
            self.assertTrue(can_open(size, Arcanist()), size.label)
        self.assertIsNone(make_lock(1, "sanctum").closed_until)


@mock.patch.object(levels, "ALL_OPEN", False)
class OpeningTests(unittest.TestCase):
    def test_the_padlock_is_open_from_the_start_and_the_rest_with_levels(self) -> None:
        new = Arcanist()
        self.assertTrue(can_open(Size.PADLOCK, new))
        self.assertFalse(can_open(Size.CHEST, new))
        self.assertTrue(can_open(Size.CHEST, Arcanist(3)))
        self.assertFalse(can_open(Size.DOOR, Arcanist(5)))
        self.assertTrue(can_open(Size.VAULT, Arcanist(TOP)))

    def test_a_size_opened_before_in_any_mode_stays_open(self) -> None:
        self.assertTrue(can_open(Size.DOOR, Arcanist(1, frozenset({"expert"}))))
        self.assertTrue(can_open(Size.DOOR, Arcanist(1, frozenset({"expert.zen"}))))
        self.assertFalse(can_open(Size.VAULT, Arcanist(1, frozenset({"expert.zen"}))))

    def test_making_a_lock_closes_one_the_arcanist_cant_open(self) -> None:
        self.assertIsNone(make_lock(1, "beginner").closed_until)
        closed = make_lock(1, "vault", Arcanist(4))
        self.assertEqual((closed.size, closed.closed_until), (Size.VAULT, OPENS[Size.VAULT]))
        self.assertIsNone(make_lock(1, "vault", Arcanist(TOP)).closed_until)
        self.assertIs(make_lock(1, "no such size").size, Size.PADLOCK)

    def test_a_lock_is_made_in_its_mode(self) -> None:
        self.assertIs(make_lock(1, "vault").mode, Mode.HARDCORE, "a size alone: as before")
        zen = make_lock(1, "vault.zen", Arcanist(TOP))
        self.assertEqual((zen.size, zen.mode, zen.lives), (Size.VAULT, Mode.ZEN, None))
        self.assertEqual(make_lock(1, "archive.standard", Arcanist(TOP)).lives, 5)
        self.assertIs(make_lock(1, "vault.nightmare").mode, Mode.STANDARD)


if __name__ == "__main__":
    unittest.main()
