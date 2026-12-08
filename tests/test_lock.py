"""Tests for a lock's rules: Minesweeper's, with stones, traps and seals."""

from __future__ import annotations

import unittest

from arcadekit.core import Phase, replay

from magicallocks.lock import SIZES, Lock, Size

# A padlock (9 x 9) with traps in the top-left corner and one in the middle-right:
#   T T . . . . . . .
#   T . . . . . . . .
#   . . . . . . . . .
#   ...
#   . . . . . . . T .   (row 4)
CORNER = frozenset({(0, 0), (1, 0), (0, 1), (8, 4)})
FOUR_CORNERS = frozenset({(0, 0), (8, 8), (8, 0), (0, 8)})


def padlock(traps: frozenset[tuple[int, int]] = CORNER) -> Lock:
    """Return a started padlock with ``traps`` set by hand."""
    game = Lock(1)
    game.traps = traps
    game.start()
    return game


class SizeTests(unittest.TestCase):
    def test_the_originals_three_sizes_and_the_vault(self) -> None:
        self.assertEqual(
            [(size.columns, size.rows, size.traps) for size in Size],
            [(9, 9, 10), (16, 16, 40), (30, 16, 99), (30, 24, 150)],
        )
        self.assertEqual(
            [key for key, _name in SIZES], ["beginner", "intermediate", "expert", "vault"]
        )
        self.assertIs(Size.from_key("expert"), Size.DOOR)
        self.assertIs(Size.from_key("nightmare"), Size.PADLOCK)
        game = Lock(1, Size.DOOR)
        self.assertEqual((game.width, game.height, game.safe_cells), (30, 16, 381))


class LockTests(unittest.TestCase):
    def test_the_first_touch_is_safe_and_starts_the_clock(self) -> None:
        for seed in range(40):
            game = Lock(seed)
            self.assertFalse(game.armed)
            game.step()
            self.assertEqual(game.ticks, 0)
            game.point(4.5, 4.5, alt=False)
            self.assertNotIn((4, 4), game.traps, f"seed {seed}")
            self.assertEqual(len(game.traps), 10)
            self.assertIs(game.phase, Phase.PLAYING)
            self.assertIn((4, 4), game.dissipated)

    def test_sealing_first_doesnt_set_traps_or_start_the_clock(self) -> None:
        game = Lock(3)
        game.point(2.2, 7.9, alt=True)
        self.assertEqual(game.seals, {(2, 7)})
        self.assertEqual(game.traps_left, 9)
        self.assertFalse(game.armed)
        self.assertIs(game.phase, Phase.READY)
        game.point(2.2, 7.9, alt=True)
        self.assertEqual(game.seals, set(), "a second seal takes it off")

    def test_energies_and_spreading(self) -> None:
        game = padlock()
        energies = (game.energy((1, 1)), game.energy((2, 0)), game.energy((5, 5)))
        self.assertEqual(energies, (3, 1, 0))
        game.dissipate((5, 5))
        self.assertNotIn((0, 0), game.dissipated)
        self.assertIn((2, 0), game.dissipated, "the quiet patch spreads to its numbered edge")
        self.assertIn((1, 1), game.dissipated)
        self.assertNotIn((8, 4), game.dissipated)
        self.assertEqual(game.score, len(game.dissipated))
        self.assertTrue(game.won, "so few traps: the one patch was the whole lock")

    def test_energies_follow_the_traps_when_theyre_set_again(self) -> None:
        game = padlock()
        self.assertEqual(game.energy((1, 1)), 3)
        game.traps = frozenset({(2, 2)})
        self.assertEqual(game.energy((1, 1)), 1, "worked out afresh for the new traps")

    def test_a_seal_protects_its_stone(self) -> None:
        game = padlock()
        game.seal((0, 0))
        game.dissipate((0, 0))
        self.assertFalse(game.over)
        game.dissipate((2, 2))
        game.seal((2, 2))
        self.assertNotIn((2, 2), game.seals, "a dissipated stone can't be sealed")

    def test_touching_a_trap_springs_it(self) -> None:
        game = padlock()
        game.dissipate((8, 4))
        self.assertTrue(game.over)
        self.assertFalse(game.won)
        self.assertEqual(game.sprung, (8, 4))
        game.dissipate((5, 5))
        self.assertEqual(game.dissipated, set(), "nothing more once it's over")

    def test_chording_dissipates_the_rest_around_a_satisfied_number(self) -> None:
        game = padlock(FOUR_CORNERS)
        game.dissipate((1, 1))
        self.assertEqual(game.dissipated, {(1, 1)})
        game.point(1.5, 1.5, alt=False)  # one trap around, no seals yet: nothing happens
        self.assertEqual(game.dissipated, {(1, 1)})
        game.seal((0, 0))
        game.point(1.5, 1.5, alt=True)  # either button chords
        self.assertTrue({(0, 1), (1, 0), (2, 2), (2, 0)} <= game.dissipated)
        self.assertNotIn((0, 0), game.dissipated)
        self.assertIsNone(game.sprung)
        self.assertTrue(game.won, "a quiet neighbour spread across the rest")

    def test_chording_with_a_wrong_seal_springs_a_trap(self) -> None:
        game = padlock(FOUR_CORNERS)
        game.dissipate((1, 1))
        game.seal((2, 2))  # wrong: the trap is at (0, 0)
        game.chord((1, 1))
        self.assertTrue(game.over)
        self.assertEqual(game.sprung, (0, 0))

    def test_chording_with_more_seals_than_the_number_clears_too(self) -> None:
        game = padlock(FOUR_CORNERS)
        game.dissipate((1, 1))
        game.seal((0, 0))
        game.seal((2, 2))  # one too many (and wrong: no trap there)
        game.chord((1, 1))
        self.assertIn((0, 1), game.dissipated, "two seals round a 1 is at least enough")
        self.assertNotIn((2, 2), game.dissipated, "a sealed stone is left alone")
        self.assertFalse(game.over)

    def test_dissipating_every_safe_stone_opens_it_and_seals_the_traps(self) -> None:
        game = padlock()
        for cell in game.cells():
            if cell not in game.traps:
                game.dissipate(cell)
        self.assertTrue(game.won)
        self.assertTrue(game.over)
        self.assertEqual(game.seals, set(CORNER))
        self.assertEqual((game.score, game.traps_left), (game.safe_cells, 0))

    def test_a_touch_off_the_lock_is_ignored(self) -> None:
        game = Lock(1)
        game.point(9.2, 3.0, alt=False)
        self.assertFalse(game.armed)

    def test_a_closed_lock_ignores_every_touch(self) -> None:
        game = Lock(1, Size.CHEST, closed_until=3)
        game.point(4.5, 4.5, alt=False)
        game.point(5.5, 4.5, alt=True)
        self.assertEqual((game.armed, game.seals), (False, set()))
        self.assertIs(game.phase, Phase.READY, "its clock never starts")

    def test_the_clock_runs_while_playing(self) -> None:
        game = padlock()
        for _ in range(240):
            game.step()
        self.assertAlmostEqual(game.seconds, 2.0)

    def test_a_lock_replays_exactly(self) -> None:
        live = Lock(77, Size.CHEST)
        live.point(8.5, 8.5, alt=False)
        for cell in sorted(live.cells()):
            if cell not in live.traps and cell not in live.dissipated:
                live.point(cell[0] + 0.5, cell[1] + 0.5, alt=False)
                live.step()
                break
        again = replay(lambda seed: Lock(seed, Size.CHEST), 77, live.inputs, live.ticks)
        self.assertEqual((again.traps, again.dissipated), (live.traps, live.dissipated))


if __name__ == "__main__":
    unittest.main()
