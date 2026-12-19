"""A trap going off stops play on the mistake, shown until the next touch."""

from __future__ import annotations

import unittest

from arcadekit.core import Phase, replay
from test_drawing import Recorder
from test_finds import MIDDLE, a_trap

from magicallocks.drawing.lock import TRAP
from magicallocks.drawing.zones import draw
from magicallocks.lock import Lock, Size
from magicallocks.modes import Mode
from magicallocks.vault import START, ZONE, Vault
from magicallocks.words import CARRY_ON, says

CORNER = frozenset({(0, 0), (1, 0), (0, 1), (8, 4)})  # (as test_lock's)


def standard_padlock() -> Lock:
    """Return a started Standard padlock with :data:`CORNER`'s traps and a wrong seal."""
    game = Lock(1, mode=Mode.STANDARD)
    game.traps = CORNER
    game.to_deal = 0
    game.start()
    game.dissipate((2, 0))  # (a number: nothing spreads)
    game.seal((2, 2))  # wrong: no trap there
    return game


def trap_marks(game: Lock) -> int:
    """Return how many traps the drawing shows."""
    sketch = Recorder()
    draw(sketch, game)  # type: ignore[arg-type]
    return sum(1 for _centre, radius in sketch.named("circle") if radius == TRAP)


class LockMistakeTests(unittest.TestCase):
    def test_a_trap_shows_the_lock_as_it_stood_then_resets_it(self) -> None:
        game = standard_padlock()
        before = set(game.dissipated)
        game.point(8.5, 4.5, alt=False)
        shown = game.mistake
        assert shown is not None
        self.assertEqual(shown.sprung, (8, 4))
        self.assertEqual((shown.dissipated, shown.seals), (before, {(2, 2)}))
        self.assertTrue(all(shown.exposed(cell) for cell in CORNER), "every trap shown")
        self.assertTrue(shown.exposed((2, 2)), "the wrong seal marked")
        self.assertEqual((game.lives, game.dissipated, game.to_deal), (4, set(), 4), "reset")
        self.assertIsNone(game.sprung, "the lock itself plays on")
        self.assertFalse(game.exposed((0, 0)))

    def test_the_clock_stops_and_the_next_touch_only_carries_on(self) -> None:
        game = standard_padlock()
        game.point(8.5, 4.5, alt=False)
        ticks = game.ticks
        for _ in range(100):
            game.step()
        self.assertEqual(game.ticks, ticks, "the clock waits")
        self.assertIn(CARRY_ON, says(game))
        look = game.look()
        game.point(4.5, 4.5, alt=False)
        self.assertIsNone(game.mistake)
        self.assertEqual((game.dissipated, game.to_deal), (set(), 4), "nothing played")
        self.assertNotEqual(game.look(), look, "drawn again")
        game.step()
        self.assertEqual(game.ticks, ticks + 1, "the clock runs again")
        game.point(4.5, 4.5, alt=False)
        self.assertTrue(game.dissipated, "and play goes on")

    def test_the_drawing_shows_the_traps_until_it_carries_on(self) -> None:
        game = standard_padlock()
        self.assertEqual(trap_marks(game), 0)
        game.point(8.5, 4.5, alt=False)
        self.assertEqual(trap_marks(game), len(CORNER))
        game.point(4.5, 4.5, alt=False)
        self.assertEqual(trap_marks(game), 0)

    def test_hardcore_ends_as_ever_with_no_mistake_to_carry_on_from(self) -> None:
        game = Lock(1, mode=Mode.HARDCORE)
        game.traps, game.to_deal = CORNER, 0
        game.start()
        game.point(8.5, 4.5, alt=False)
        self.assertIsNone(game.mistake)
        self.assertIs(game.phase, Phase.OVER)

    def test_a_lock_with_a_mistake_carried_on_replays_exactly(self) -> None:
        def make(seed: int) -> Lock:
            return Lock(seed, Size.CHEST, mode=Mode.STANDARD)

        live = make(5)
        live.point(8.5, 8.5, alt=False)
        live.step()
        trap = sorted(live.traps)[0]
        live.point(trap[0] + 0.5, trap[1] + 0.5, alt=False)
        for _ in range(30):
            live.step()  # (looking at the mistake: no time passes)
        live.point(2.5, 2.5, alt=False)
        live.step()
        live.point(2.5, 2.5, alt=False)
        live.step()
        again = replay(make, 5, live.inputs, live.ticks)
        self.assertEqual((again.traps, again.dissipated, again.lives, again.ticks),
                         (live.traps, live.dissipated, live.lives, live.ticks))  # fmt: skip


class VaultMistakeTests(unittest.TestCase):
    def test_only_the_zones_traps_are_shown_and_it_is_kept_at_once(self) -> None:
        kept: list[int | None] = []
        vault = Vault(1, keep=lambda kept_vault: kept.append(kept_vault.zones[START].lives))
        vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
        kept.clear()
        trap = a_trap(vault)
        vault.point(trap[0] + 0.5, trap[1] + 0.5, alt=False)
        shown = vault.mistake
        assert isinstance(shown, Vault)
        self.assertEqual(kept, [4], "kept as reset, so closing now can't undo it")
        self.assertTrue(shown.exposed(trap))
        beyond = (trap[0] + ZONE, trap[1])
        self.assertFalse(shown.exposed(beyond), "not another zone's")
        self.assertEqual(shown.zones[START].lives, 5, "as it stood")
        ticks = vault.ticks
        vault.step()
        self.assertEqual(vault.ticks, ticks)
        vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
        self.assertIsNone(vault.mistake)
        self.assertFalse(vault.armed_at(MIDDLE), "the touch only carried on")


if __name__ == "__main__":
    unittest.main()
