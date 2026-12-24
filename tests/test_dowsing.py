"""A dowsing rod: it seals only a trap the numbers shown prove, nearest the player."""

from __future__ import annotations

import unittest

from magicallocks.dowsing import nearest_trap, proven_traps
from magicallocks.finds import Kind
from magicallocks.lock import Cell, Lock
from magicallocks.modes import Mode
from magicallocks.vault import START, ZONE, Vault
from magicallocks.vaultnews import Event
from magicallocks.vaultuse import use_charm
from magicallocks.vaultwords import zone_news_text
from magicallocks.zonecharms import VAULT_CHARMS

MIDDLE = (START[0] * ZONE + 30, START[1] * ZONE + 30)


def padlock(traps: set[Cell], charged: set[Cell]) -> Lock:
    """Return a padlock dealt ``traps``, every stone dissipated but ``charged`` (and traps)."""
    game = Lock(1, mode=Mode.STANDARD)
    game.traps = frozenset(traps)
    game.to_deal = 0
    game.start()
    game.dissipated = {cell for cell in game.cells() if cell not in charged | traps}
    return game


class ReasoningTests(unittest.TestCase):
    def test_one_number_with_as_many_unknowns_as_traps_proves_them(self) -> None:
        game = padlock({(0, 0)}, set())  # (the 1s round the corner see only it)
        self.assertEqual(proven_traps(game, game.cells()), {(0, 0)})

    def test_two_numbers_together_prove_what_neither_does_alone(self) -> None:
        # Row 0: three unknowns at the left, then (3, 0) dissipated, then five more.
        # (1, 1) needs one trap of three; (0, 1) needs none of its two: so it's (2, 0).
        charged = {(0, 0), (1, 0), *((x, 0) for x in range(4, 9))}
        game = padlock({(2, 0)}, charged)
        singles = [cell for cell in game.dissipated if game.told(cell)
                   and 0 < len([n for n in game.counted(cell) if n not in game.dissipated])
                   == game.energy(cell)]  # fmt: skip
        self.assertEqual(singles, [], "no number proves it alone")
        self.assertEqual(proven_traps(game, game.cells()), {(2, 0)})

    def test_a_trap_behind_stones_still_to_clear_isnt_proven_yet(self) -> None:
        # A 2 by 2 corner, its trap in the corner: the numbers shown clear the other three,
        # but say nothing of the corner until they're dissipated and their numbers show.
        game = padlock({(0, 0)}, {(1, 0), (0, 1), (1, 1)})
        self.assertEqual(proven_traps(game, game.cells()), set())

    def test_the_players_seals_arent_trusted_and_a_sealed_trap_isnt_chosen(self) -> None:
        game = padlock({(0, 0), (8, 8)}, set())
        game.seals = {(0, 0), (4, 4)}  # (one right, one wrong: (4, 4) is dissipated anyway)
        self.assertEqual(proven_traps(game, game.cells()), {(0, 0), (8, 8)})
        self.assertEqual(nearest_trap(game, game.cells(), (0, 0)), (8, 8), "not sealed yet")
        game.seals.add((8, 8))
        self.assertIsNone(nearest_trap(game, game.cells(), (0, 0)))

    def test_the_nearest_is_chosen(self) -> None:
        game = padlock({(0, 0), (8, 8)}, set())
        self.assertEqual(nearest_trap(game, game.cells(), (7, 6)), (8, 8))
        self.assertEqual(nearest_trap(game, game.cells(), (1, 2)), (0, 0))


class VaultTests(unittest.TestCase):
    def test_a_rod_seals_a_proven_trap_in_the_zone_and_says_so(self) -> None:
        vault = Vault(1)
        vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
        vault.hoard.charms[Kind.DOWSE] = 1
        before = set(vault.seals)
        proven = proven_traps(vault, vault.zone_cells(START))
        self.assertEqual(use_charm(vault, Kind.DOWSE), "")
        sealed = vault.seals - before
        self.assertEqual(len(sealed), 1)
        (trap,) = sealed
        self.assertIn(trap, vault.traps)
        self.assertEqual(vault.zone_of(trap), START)
        self.assertIn(trap, proven, "proven")
        self.assertIn(trap, vault.locked, "sealed for good")
        vault.seal(trap)
        self.assertIn(trap, vault.seals, "its seal can't be taken off")
        self.assertNotIn(trap, proven_traps(vault, vault.zone_cells(START)), "known now")
        self.assertEqual(vault.hoard.charms[Kind.DOWSE], 0, "spent")
        news = vault.news
        assert news is not None
        self.assertEqual((news.event, news.where), (Event.DOWSED, trap))
        said = "The dowsing rod found a trap · it's sealed for good"
        self.assertEqual(zone_news_text(news), said)
        self.assertEqual(use_charm(vault, Kind.DOWSE), VAULT_CHARMS[Kind.DOWSE].kept, "none left")

    def test_a_rod_with_nothing_to_find_is_kept(self) -> None:
        vault = Vault(1)  # (not touched: nothing dissipated, nothing proven)
        vault.hoard.charms[Kind.DOWSE] = 1
        self.assertFalse(vault.use(Kind.DOWSE))
        self.assertEqual(vault.hoard.charms[Kind.DOWSE], 1)
        self.assertEqual(vault.seals, set())


if __name__ == "__main__":
    unittest.main()
