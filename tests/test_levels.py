"""Tests for opening bigger locks by clearing smaller ones, and for the arcanist's level."""

from __future__ import annotations

import unittest
from itertools import pairwise
from unittest import mock

from magicallocks import levels
from magicallocks.arcanist import Arcanist
from magicallocks.levels import CLEARS, closed, make_lock, opened_by
from magicallocks.lock import Closed, Size
from magicallocks.modes import Mode
from magicallocks.progress import STEP, TOP, XP, Progress, level_for, xp_for

LADDER = [
    ("trinket", "Trinket", 6, 6, 4, 0, 3),
    ("beginner", "Padlock", 9, 9, 10, 0, 5),
    ("coffer", "Coffer", 12, 12, 20, 0, 5),
    ("intermediate", "Chest", 16, 16, 40, 0, 8),
    ("strongbox", "Strongbox", 22, 16, 64, 0, 8),
    ("expert", "Door", 30, 16, 99, 0, 10),
    ("vault", "Vault", 30, 24, 150, 0, 10),
    ("reliquary", "Reliquary", 36, 28, 210, 0, 10),
    ("sanctum", "Sanctum", 48, 32, 320, 16, 12),
    ("citadel", "Citadel", 64, 48, 640, 16, 12),
    ("labyrinth", "Labyrinth", 96, 64, 1280, 16, 15),
    ("archive", "Archive", 128, 96, 2560, 16, None),
    ("ancients", "Vault of the Ancients", 576, 576, 66420, 16, None),
]
"""Every size, smallest first, with the clears that open the next: pinned by value, as
records are kept under the keys and players climb the ladder."""


def clears(**by_variant: int) -> Arcanist:
    """Return an arcanist who's opened locks of each variant (``beginner_zen=2``) that often."""
    return Arcanist({key.replace("_", "."): count for key, count in by_variant.items()})


class LadderTests(unittest.TestCase):
    def test_the_sizes_and_the_clears_each_needs_are_as_agreed(self) -> None:
        sizes = [
            (size.key, size.label, size.columns, size.rows, size.traps, size.sector,
             CLEARS.get(size))
            for size in Size
        ]  # fmt: skip
        self.assertEqual(sizes, LADDER)
        self.assertEqual(sum(CLEARS.values()), 98, "about a hundred locks to the archive")

    def test_each_size_is_a_little_more_crowded_with_traps(self) -> None:
        density = [size.traps / (size.columns * size.rows) for size in Size][:6]
        self.assertEqual(density, sorted(density), "up to the door; beyond, about the door's")

    def test_names_for_one_and_for_more(self) -> None:
        self.assertEqual(Size.PADLOCK.named(1), "padlock")
        self.assertEqual(
            [Size.PADLOCK.named(3), Size.STRONGBOX.plural, Size.RELIQUARY.plural],
            ["padlocks", "strongboxes", "reliquaries"],
        )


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


class TryingOutTests(unittest.TestCase):
    def test_sizes_open_by_clears_now_testing_is_done(self) -> None:
        self.assertFalse(levels.ALL_OPEN)

    @mock.patch.object(levels, "ALL_OPEN", True)
    def test_every_size_is_open_while_the_game_is_tried_out(self) -> None:
        for size in Size:
            self.assertIsNone(closed(size, Arcanist()), size.label)
        self.assertIsNone(make_lock(1, "sanctum").closed)


class OpeningTests(unittest.TestCase):
    def test_only_the_trinket_and_the_vault_are_open_from_the_start(self) -> None:
        new = Arcanist()
        self.assertEqual([size for size in Size if closed(size, new) is None],
                         [Size.TRINKET, Size.ANCIENTS])  # fmt: skip
        self.assertEqual(closed(Size.PADLOCK, new), Closed(Size.TRINKET, 3))
        self.assertEqual(closed(Size.ARCHIVE, new), Closed(Size.LABYRINTH, 15))

    def test_clears_of_the_size_before_open_the_next_in_any_mode(self) -> None:
        two = clears(trinket=1, trinket_zen=1)
        self.assertEqual(closed(Size.PADLOCK, two), Closed(Size.TRINKET, 1))
        self.assertIsNone(closed(Size.PADLOCK, clears(trinket=2, trinket_standard=1)))
        many = clears(trinket_standard=50)
        self.assertIsNotNone(closed(Size.COFFER, many), "only the one before counts")
        self.assertIsNone(closed(Size.COFFER, clears(beginner_standard=5)))

    def test_a_size_opened_before_stays_open(self) -> None:
        self.assertIsNone(closed(Size.DOOR, clears(expert=1)), "as under the level rule")
        self.assertIsNone(closed(Size.DOOR, clears(expert_zen=1)))
        self.assertIsNotNone(closed(Size.VAULT, clears(expert_zen=1)))

    def test_the_clear_that_reaches_the_count_opens_the_next_size(self) -> None:
        self.assertIsNone(opened_by(Size.PADLOCK, 3, 4))
        self.assertIs(opened_by(Size.PADLOCK, 4, 5), Size.COFFER)
        self.assertIsNone(opened_by(Size.PADLOCK, 5, 6), "only once")
        self.assertIsNone(opened_by(Size.ARCHIVE, 0, 1), "the vault is open already")
        self.assertIsNone(opened_by(Size.ANCIENTS, 0, 1), "the last opens none")

    def test_making_a_lock_closes_one_the_arcanist_cant_open(self) -> None:
        self.assertIsNone(make_lock(1, "trinket").closed)
        shut = make_lock(1, "vault", clears(expert=4))
        self.assertEqual((shut.size, shut.closed), (Size.VAULT, Closed(Size.DOOR, 6)))
        self.assertIsNone(make_lock(1, "vault", clears(expert=10)).closed)
        self.assertIs(make_lock(1, "no such size").size, Size.PADLOCK)

    def test_a_lock_is_made_in_its_mode(self) -> None:
        self.assertIs(make_lock(1, "vault").mode, Mode.HARDCORE, "a size alone: as before")
        zen = make_lock(1, "vault.zen", clears(vault=1))
        self.assertEqual((zen.size, zen.mode, zen.lives), (Size.VAULT, Mode.ZEN, None))
        self.assertEqual(make_lock(1, "archive.standard", clears(archive=1)).lives, 5)
        self.assertIs(make_lock(1, "vault.nightmare").mode, Mode.STANDARD)


if __name__ == "__main__":
    unittest.main()
