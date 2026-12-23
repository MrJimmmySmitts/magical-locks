"""Tests for the sizes a lock comes in, making one, and the arcanist's level."""

from __future__ import annotations

import unittest
from itertools import pairwise

from arcadeshell.spec import join_variant

from magicallocks.arcanist import Arcanist
from magicallocks.levels import make_lock
from magicallocks.lock import Size
from magicallocks.modes import Mode
from magicallocks.progress import STEP, TOP, XP, Progress, level_for, xp_for

SIZES = [
    ("trinket", "Trinket", 6, 6, 4, 0),
    ("beginner", "Padlock", 9, 9, 10, 0),
    ("coffer", "Coffer", 12, 12, 18, 0),
    ("intermediate", "Chest", 16, 16, 35, 0),
    ("strongbox", "Strongbox", 22, 16, 56, 0),
    ("expert", "Door", 30, 16, 85, 0),
    ("vault", "Vault", 30, 24, 130, 0),
    ("reliquary", "Reliquary", 36, 28, 182, 0),
    ("sanctum", "Sanctum", 48, 32, 275, 16),
    ("citadel", "Citadel", 64, 48, 550, 16),
    ("labyrinth", "Labyrinth", 96, 64, 1100, 16),
    ("archive", "Archive", 128, 96, 2200, 16),
    ("ancients", "Vault of the Ancients", 576, 576, 59940, 16),
]
"""Every size, smallest first: pinned by value, as records are kept under the keys."""


class SizeTests(unittest.TestCase):
    def test_the_sizes_are_as_agreed(self) -> None:
        sizes = [
            (size.key, size.label, size.columns, size.rows, size.traps, size.sector)
            for size in Size
        ]  # fmt: skip
        self.assertEqual(sizes, SIZES)

    def test_each_size_is_a_little_more_crowded_with_traps(self) -> None:
        density = [size.traps / (size.columns * size.rows) for size in Size][:6]
        self.assertEqual(density, sorted(density), "up to the door; beyond, about the door's")


class ProgressTests(unittest.TestCase):
    def test_each_level_takes_a_little_more(self) -> None:
        needed = [xp_for(level) for level in range(1, TOP + 1)]
        self.assertEqual(needed[:4], [0, STEP, 3 * STEP, 6 * STEP])
        gaps = [later - earlier for earlier, later in pairwise(needed)]
        self.assertEqual(gaps, sorted(gaps))
        self.assertEqual(xp_for(TOP + 5), xp_for(TOP), "nothing past the top")

    def test_levels_from_experience(self) -> None:
        self.assertEqual(TOP, 20)
        self.assertEqual([level_for(xp) for xp in (0, STEP - 1, STEP, 10**9)], [1, 1, 2, TOP])
        self.assertEqual(Progress(STEP + 1).into, (1, 2 * STEP))
        self.assertTrue(Progress(xp_for(TOP)).top)
        self.assertEqual(Progress(xp_for(TOP)).into, (0, 0))

    def test_a_bigger_lock_teaches_more(self) -> None:
        self.assertEqual(
            [XP[size] for size in Size], [1, 1, 2, 3, 5, 8, 15, 22, 30, 60, 120, 240, 4800]
        )


class MakingTests(unittest.TestCase):
    def test_every_size_is_open_from_the_start(self) -> None:
        for size in Size:
            for mode in Mode:
                lock = make_lock(1, join_variant(size.key, mode.key), Arcanist())
                self.assertEqual((lock.size, lock.mode, lock.over), (size, mode, False))
                lock.point(size.columns / 2, size.rows / 2)
                self.assertTrue(lock.dissipated, f"{size.label} can be played")

    def test_an_unknown_size_is_a_padlock(self) -> None:
        self.assertIs(make_lock(1, "no such size").size, Size.PADLOCK)

    def test_a_lock_is_made_in_its_mode(self) -> None:
        self.assertIs(make_lock(1, "vault").mode, Mode.HARDCORE, "a size alone: as before")
        zen = make_lock(1, "vault.zen")
        self.assertEqual((zen.size, zen.mode, zen.lives), (Size.VAULT, Mode.ZEN, None))
        self.assertEqual(make_lock(1, "archive.standard").lives, 5)
        self.assertIs(make_lock(1, "vault.nightmare").mode, Mode.STANDARD)


if __name__ == "__main__":
    unittest.main()
