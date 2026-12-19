"""Tests for a lock's rules: Minesweeper's, with stones, traps and seals."""

from __future__ import annotations

import unittest

from arcadekit.core import STEPS_A_SECOND, Phase, replay

from magicallocks.lock import NEWS_STEPS, SIZES, Closed, Lock, News, Size
from magicallocks.modes import Mode
from magicallocks.solver import Reasoner

# A padlock (9 x 9) with traps in the top-left corner and one in the middle-right:
#   T T . . . . . . .
#   T . . . . . . . .
#   . . . . . . . . .
#   ...
#   . . . . . . . T .   (row 4)
CORNER = frozenset({(0, 0), (1, 0), (0, 1), (8, 4)})
FOUR_CORNERS = frozenset({(0, 0), (8, 8), (8, 0), (0, 8)})


def rigged(game: Lock, traps: frozenset[tuple[int, int]]) -> Lock:
    """Return ``game`` started, with ``traps`` dealt by hand."""
    game.traps = traps
    game.to_deal = 0
    game.start()
    return game


def padlock(traps: frozenset[tuple[int, int]] = CORNER, mode: Mode = Mode.HARDCORE) -> Lock:
    """Return a started padlock with ``traps`` dealt by hand."""
    return rigged(Lock(1, mode=mode), traps)


class LookTests(unittest.TestCase):
    def test_the_look_changes_with_what_is_drawn_and_only_then(self) -> None:
        game = padlock()
        before = game.look()
        for _ in range(300):  # (time alone draws nothing new)
            game.step()
        self.assertEqual(game.look(), before)
        game.seal((0, 0))
        sealed = game.look()
        self.assertNotEqual(sealed, before)
        game.seal((0, 0))
        self.assertEqual(game.look(), before, "unsealed: as it was")
        game.dissipate((4, 4))
        self.assertNotEqual(game.look(), before)
        self.assertEqual(hash(game.look()), hash(game.look()))


class SizeTests(unittest.TestCase):
    def test_the_sizes_keep_their_keys(self) -> None:
        # (each size's whole shape is pinned in test_levels)
        self.assertEqual(
            [key for key, _name in SIZES],
            ["trinket", "beginner", "coffer", "intermediate", "strongbox", "expert", "vault",
             "reliquary", "sanctum", "citadel", "labyrinth", "archive", "ancients"],
        )  # fmt: skip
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

    def test_the_first_touch_dissipates_even_with_the_second_button(self) -> None:
        game = Lock(3)
        game.point(2.2, 7.9, alt=True)  # (a phone's tap)
        self.assertEqual(game.seals, set())
        self.assertTrue(game.armed)
        self.assertIs(game.phase, Phase.PLAYING)
        self.assertIn((2, 7), game.dissipated)
        sealable = next(cell for cell in game.cells() if cell not in game.dissipated)
        game.point(sealable[0] + 0.5, sealable[1] + 0.5, alt=True)
        self.assertEqual(game.seals, {sealable}, "after that, the second button seals")

    def test_the_first_stone_is_always_quiet_and_no_lock_needs_a_guess(self) -> None:
        seeds = {Size.SANCTUM: 4, Size.CITADEL: 2, Size.LABYRINTH: 1, Size.ARCHIVE: 1}
        for size in (size for size in Size if size is not Size.ANCIENTS):  # (a zone at a time)
            for seed in range(seeds.get(size, 15)):
                game = Lock(seed, size)
                first = (seed * 7 % size.columns, seed * 5 % size.rows)  # corners and edges too
                game.dissipate(first)
                label = f"{size.label}, seed {seed}"
                self.assertEqual(game.energy(first), 0, label)
                self.assertEqual(len(game.traps), size.traps, label)
                self.assertGreater(len(game.dissipated), 1, f"{label}: a patch opens")
                start = first[0] + first[1] * size.columns
                traps = [x + y * size.columns for x, y in game.traps]
                reasoner = Reasoner(size.columns, size.rows, traps, start)
                self.assertTrue(reasoner.solve(), label)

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
        game = Lock(1, Size.CHEST, Closed(Size.COFFER, 3))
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


def sanctum(traps: frozenset[tuple[int, int]], mode: Mode = Mode.HARDCORE) -> Lock:
    """Return a started sanctum with ``traps`` dealt by hand."""
    return rigged(Lock(1, Size.SANCTUM, mode=mode), traps)


# One trap in the top-left sector, one in the next sector along, and a wall of
# traps down column 33 that keeps the third sector of the top row apart.
WALLED = frozenset({(3, 3), (20, 3), *((33, row) for row in range(32))})


class SectorTests(unittest.TestCase):
    def test_the_big_locks_are_in_sectors_and_the_rest_one_sector_each(self) -> None:
        self.assertEqual(len(Lock(1, Size.VAULT).sectors), 1)
        sectors = Lock(1, Size.SANCTUM).sectors
        self.assertEqual((sectors.across, sectors.down, len(sectors)), (3, 2, 6))
        self.assertEqual(len(Lock(1, Size.ARCHIVE).sectors), 8 * 6)

    def test_clearing_a_sector_solves_it_seals_its_traps_and_says_so(self) -> None:
        game = sanctum(WALLED)
        game.dissipated = {  # (as if played up to the last stone)
            cell for cell in game.sectors.cells((0, 0)) if cell not in WALLED | {(4, 4)}
        }
        game.dissipate((2, 3))  # already clear: nothing changes
        self.assertEqual(game.solved, set(), "one stone still to clear")
        self.assertIsNone(game.news)
        game.dissipate((4, 4))  # a 1: it spreads no further
        self.assertIn((0, 0), game.solved)
        self.assertIn((3, 3), game.seals)
        self.assertTrue(game.revealed((3, 3)))
        self.assertFalse(game.revealed((20, 3)), "its sector isn't solved")
        self.assertFalse(game.revealed((5, 5)), "not a trap")
        self.assertEqual(game.news, News((4, 4), False, len(game.sectors) - 1, 1))

    def test_the_note_goes_after_a_second_and_a_half(self) -> None:
        game = sanctum(WALLED)
        game.dissipate((0, 31))  # a quiet patch: the whole left of the wall
        self.assertIsNotNone(game.news)
        self.assertEqual(NEWS_STEPS, STEPS_A_SECOND * 3 // 2, "3 s was too long")
        for _ in range(NEWS_STEPS - 1):
            game.step()
        self.assertIsNotNone(game.news)
        game.step()
        self.assertIsNone(game.news)

    def test_a_patch_across_sectors_solves_each_it_clears(self) -> None:
        game = sanctum(WALLED)
        game.dissipate((0, 31))
        self.assertEqual(game.solved, {(0, 0), (1, 0), (0, 1), (1, 1)})
        self.assertEqual(game.traps_left, len(WALLED) - 2, "two traps sealed for the player")
        self.assertFalse(game.over)

    def test_the_last_sector_opens_the_lock_with_no_note(self) -> None:
        game = sanctum(WALLED)
        game.dissipate((0, 31))
        game.dissipate((47, 31))
        self.assertTrue(game.won)
        self.assertEqual(len(game.solved), 6)
        self.assertIsNone(game.news, "the lock is open: nothing more to say")

    def test_a_trap_going_off_says_nothing_of_sectors(self) -> None:
        game = sanctum(WALLED)
        game.dissipate((3, 3))
        self.assertTrue(game.over)
        self.assertEqual((game.solved, game.news), (set(), None))


def cleared_one_sector(mode: Mode) -> Lock:
    """Return a sanctum in ``mode`` with its top-left sector solved (and nothing else)."""
    game = sanctum(WALLED, mode)
    game.dissipated = {cell for cell in game.sectors.cells((0, 0)) if cell not in WALLED}
    game.dissipated.discard((4, 4))
    game.dissipate((4, 4))
    assert game.solved == {(0, 0)}
    game.dissipate((40, 20))  # past the wall: a quiet patch, in sectors not solved
    return game


class ModeTests(unittest.TestCase):
    def test_hardcore_ends_at_the_first_trap(self) -> None:
        game = padlock(mode=Mode.HARDCORE)
        game.dissipate((8, 4))
        self.assertTrue(game.over and not game.won)
        self.assertEqual((game.lives, game.sprung), (0, (8, 4)))

    def test_in_standard_a_trap_costs_a_life_and_resets_what_isnt_solved(self) -> None:
        game = cleared_one_sector(Mode.STANDARD)
        self.assertEqual(game.lives, 5)
        game.dissipate((20, 3))  # the trap in the next sector along
        self.assertFalse(game.over)
        self.assertEqual(game.lives, 4)
        self.assertIsNone(game.sprung, "not over: nothing shown as sprung")
        kept = set(game.sectors.cells((0, 0)))
        self.assertTrue(game.dissipated <= kept, "only the solved sector stays dissipated")
        self.assertEqual(game.traps, frozenset({(3, 3)}), "and its trap, sealed")
        self.assertEqual(game.seals, {(3, 3)})
        self.assertEqual(game.to_deal, len(WALLED) - 1, "the rest wait for the next touch")
        self.assertEqual(game.traps_left, len(WALLED) - 1)
        self.assertEqual(game.score, len(game.dissipated))
        self.assertEqual(game.news, News((20, 3), True, 5, 4))
        self.assertIs(game.phase, Phase.PLAYING, "the clock runs on")

    def test_after_a_reset_a_stone_whose_number_waits_is_ringed_not_left_blank(self) -> None:
        from test_drawing import Recorder

        from magicallocks.drawing.lock import WAITING, draw

        game = cleared_one_sector(Mode.STANDARD)
        game.dissipate((33, 5))  # one of the wall: it resets
        waiting = {cell for cell in game.dissipated if not game.told(cell)}
        self.assertIn((15, 5), waiting)
        sketch = Recorder()
        draw(sketch, game)  # type: ignore[arg-type]
        rings = {(round(centre.x - 0.5), round(centre.y - 0.5))
                 for centre, radius in sketch.named("circle") if radius == WAITING}  # fmt: skip
        self.assertEqual(rings, waiting, "each stone whose number waits, and no other")
        game.carried_on()  # (past the mistake shown)
        game.point(30.5, 20.5, alt=True)  # (dealt: the numbers show again)
        sketch = Recorder()
        draw(sketch, game)  # type: ignore[arg-type]
        self.assertFalse([r for _c, r in sketch.named("circle") if r == WAITING])

    def test_after_a_reset_the_next_touch_is_quiet_and_deals_what_needs_no_guess(self) -> None:
        game = cleared_one_sector(Mode.STANDARD)
        game.dissipate((33, 5))  # one of the wall: it resets
        edge = (15, 5)  # a solved stone beside the stones waiting
        self.assertFalse(game.told(edge), "its number counts traps not dealt yet")
        game.chord(edge)
        self.assertFalse(game.armed, "no chording round a number not shown")
        known_open, known_traps = set(game.dissipated), set(game.traps)
        game.carried_on()  # (past the mistake shown)
        game.point(30.5, 20.5, alt=True)  # (a phone's tap dissipates: nothing to seal yet)
        self.assertTrue(game.armed)
        self.assertEqual(len(game.traps), len(WALLED), "the same number of traps")
        self.assertEqual(game.energy((30, 20)), 0, "a quiet patch")
        self.assertTrue(known_traps <= game.traps)
        self.assertFalse(game.traps & known_open, "none on a stone already dissipated")
        self.assertTrue(game.told(edge))
        columns = Size.SANCTUM.columns
        number = [x + y * columns for x, y in (game.traps)]
        reasoner = Reasoner(columns, Size.SANCTUM.rows, number, 30 + 20 * columns,
                            [x + y * columns for x, y in known_open],
                            [x + y * columns for x, y in known_traps])  # fmt: skip
        self.assertTrue(reasoner.solve(), "no guess, from what was known and the touch")

    def test_the_last_life_ends_it_and_shows_the_traps(self) -> None:
        game = Lock(1, mode=Mode.STANDARD)
        game.dissipate((8, 8))
        for life in range(4, 0, -1):
            game.dissipate(min(game.traps))
            self.assertEqual((game.lives, game.over), (life, False))
            self.assertEqual(game.dissipated, set(), "one sector: the whole lock resets")
            game.dissipate((8, 8))  # (the next touch deals the traps again)
            self.assertFalse(game.won)
        trap = min(game.traps)
        game.dissipate(trap)
        self.assertTrue(game.over and not game.won)
        self.assertEqual((game.lives, game.sprung), (0, trap))

    def test_zen_resets_without_end(self) -> None:
        game = Lock(1, mode=Mode.ZEN)
        game.dissipate((8, 8))
        for _ in range(8):
            game.dissipate(min(game.traps))
            game.dissipate((8, 8))
        self.assertFalse(game.over)
        self.assertIsNone(game.lives)
        self.assertEqual(game.news, News(game.news.where, True, 1, None) if game.news else None)

    def test_a_reset_lock_replays_exactly(self) -> None:
        live = Lock(5, Size.CHEST, mode=Mode.STANDARD)
        live.point(8.5, 8.5, alt=False)
        trap = sorted(live.traps)[0]
        live.point(trap[0] + 0.5, trap[1] + 0.5, alt=False)
        live.step()
        live.point(2.5, 2.5, alt=False)
        live.step()
        again = replay(lambda seed: Lock(seed, Size.CHEST, mode=Mode.STANDARD), 5,
                       live.inputs, live.ticks)  # fmt: skip
        self.assertEqual((again.traps, again.dissipated, again.lives),
                         (live.traps, live.dissipated, live.lives))  # fmt: skip


if __name__ == "__main__":
    unittest.main()
