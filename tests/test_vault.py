"""The Vault of the Ancients: zones walled apart, dealt one at a time, with lives of their own."""

from __future__ import annotations

import unittest

from magicallocks.drawing.lock import lives_text
from magicallocks.levels import make_lock
from magicallocks.lock import Size
from magicallocks.modes import Mode
from magicallocks.runes import counts_table
from magicallocks.setting import quiet_patch
from magicallocks.solver import Reasoner
from magicallocks.vault import START, ZONE, ZONE_LIVES, ZONE_TRAPS, ZONES, Vault, ZoneNews
from magicallocks.words import news_text

MIDDLE = (START[0] * ZONE + 30, START[1] * ZONE + 30)


def touched(mode: Mode = Mode.STANDARD, seed: int = 1) -> Vault:
    """Return a vault with its middle zone dealt by a touch."""
    vault = Vault(seed, mode=mode)
    vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
    return vault


def a_trap(vault: Vault) -> tuple[int, int]:
    """Return a trap not sealed (so a touch sets it off)."""
    return next(cell for cell in sorted(vault.traps) if cell not in vault.seals)


def clear_zone(vault: Vault, zone: tuple[int, int]) -> None:
    """Dissipate every stone of ``zone`` that isn't a trap (dealing it first)."""
    left, top = zone[0] * ZONE, zone[1] * ZONE
    vault.dissipate((left + 30, top + 30))
    for cell in vault.zone_cells(zone):
        if cell not in vault.traps:
            vault.dissipate(cell)


class ShapeTests(unittest.TestCase):
    def test_the_vault_is_as_agreed(self) -> None:
        self.assertEqual((ZONE, ZONES, ZONE_TRAPS, START), (64, 9, 820, (4, 4)))
        self.assertEqual(ZONE_LIVES, {Mode.STANDARD: 5, Mode.ZEN: None, Mode.HARDCORE: 1})
        size = Size.ANCIENTS
        self.assertEqual((size.columns, size.rows), (ZONE * ZONES, ZONE * ZONES))
        self.assertEqual(size.traps, ZONE_TRAPS * ZONES * ZONES)
        self.assertEqual(len(Vault(1).sectors), (ZONES * 4) ** 2, "sectors of 16, four a zone")

    def test_it_is_open_from_the_start_and_made_as_a_vault(self) -> None:
        from magicallocks.arcanist import Arcanist

        new = make_lock(1, "ancients.standard", Arcanist())
        self.assertIsInstance(new, Vault)
        self.assertIsNone(new.closed, "no archive needed")
        zen = make_lock(1, "ancients.zen", Arcanist())
        self.assertIsNone(zen.closed)
        self.assertIs(zen.mode, Mode.ZEN)


class ZoneTests(unittest.TestCase):
    def test_only_the_middle_zone_is_open_and_a_covered_one_takes_no_touch(self) -> None:
        vault = Vault(1)
        self.assertEqual(vault.uncovered, {START})
        vault.point(10.5, 10.5, alt=False)
        self.assertEqual(vault.dissipated, set())
        self.assertFalse(vault.armed_at((10, 10)))

    def test_a_touch_deals_its_zone_alone_quiet_and_with_no_guess(self) -> None:
        for seed in range(3):
            vault = touched(seed=seed)
            self.assertEqual(len(vault.traps), ZONE_TRAPS)
            self.assertTrue(all(vault.zone_of(trap) == START for trap in vault.traps))
            self.assertEqual(vault.energy(MIDDLE), 0)
            self.assertGreater(len(vault.dissipated), 1, "a patch opens")
            self.assertEqual(vault.to_deal, Size.ANCIENTS.traps - ZONE_TRAPS)
            left, top = START[0] * ZONE, START[1] * ZONE
            local = [x - left + (y - top) * ZONE for x, y in vault.traps]
            start = MIDDLE[0] - left + (MIDDLE[1] - top) * ZONE
            rules = vault.hoard.layout.rules
            side = ZONE // vault.sectors.side
            table = counts_table({(s[0] % side, s[1] % side): rules[s]
                                  for s in vault.zone_sectors(START) if s in rules})  # fmt: skip
            first = (start % ZONE, start // ZONE)
            patch = [x + y * ZONE for x, y in quiet_patch(ZONE, ZONE, first, table)]
            reasoner = Reasoner(ZONE, ZONE, local, start, patch, (), table)
            self.assertTrue(reasoner.solve(), f"seed {seed}: no guess, runes and all")

    def test_walls_stop_the_numbers_and_the_spreading(self) -> None:
        vault = Vault(1)
        edge = (START[0] * ZONE, START[1] * ZONE + 5)  # the middle zone's left edge
        self.assertNotIn((edge[0] - 1, edge[1]), list(vault.neighbours(edge)))
        self.assertEqual(len(list(vault.neighbours(edge))), 5, "as at a lock's edge")
        vault.traps = frozenset({(edge[0] - 1, edge[1])})  # (in the zone beside it)
        self.assertEqual(vault.energy(edge), 0, "a trap past the wall isn't counted")

    def test_a_touch_off_the_vault_does_nothing_and_the_look_follows_the_zones(self) -> None:
        vault = touched()
        look = vault.look()
        vault.point(-3.0, 9_000.0, alt=False)
        self.assertEqual(vault.look(), look)
        vault.uncovered.add((0, 0))
        self.assertNotEqual(vault.look(), look, "a zone uncovered is drawn")

    def test_a_sector_solved_says_how_many_are_left_in_its_zone(self) -> None:
        vault = touched()
        sector = vault.sectors.of(MIDDLE)
        for cell in vault.sectors.cells(sector):
            if cell not in vault.traps:
                vault.dissipate(cell)
        news = vault.news
        assert news is not None
        self.assertEqual(news_text(news), f"Sector solved · {news.sectors_left} left in this zone")
        self.assertLess(news.sectors_left, 16)

    def test_clearing_a_zone_uncovers_the_zones_beside_it(self) -> None:
        vault = touched()
        clear_zone(vault, START)
        self.assertTrue(vault.zones[START].cleared)
        across, down = START
        beside = {(across - 1, down), (across + 1, down), (across, down - 1), (across, down + 1)}
        self.assertEqual(vault.uncovered, {START} | beside, "not the corners")
        news = vault.news
        assert isinstance(news, ZoneNews)
        self.assertEqual((news.trap, news.sectors_left, news.zones_left), (False, 0, 80))
        self.assertFalse(vault.over, "the vault opens only once every zone is cleared")
        self.assertTrue(news_text(news).startswith("Zone cleared · 80 left"))


class LivesTests(unittest.TestCase):
    def test_a_trap_costs_its_zone_a_life_and_resets_the_zone_alone(self) -> None:
        vault = touched()
        beside = (START[0] + 1, START[1])
        vault.uncovered.add(beside)  # (as if a zone next to it were cleared)
        vault.dissipate((beside[0] * ZONE + 30, beside[1] * ZONE + 30))
        theirs = {cell for cell in vault.dissipated if vault.zone_of(cell) == beside}
        trap = next(cell for cell in sorted(vault.traps) if vault.zone_of(cell) == START)
        vault.point(trap[0] + 0.5, trap[1] + 0.5, alt=False)
        self.assertEqual((vault.zones[START].lives, vault.lives), (4, 4))
        self.assertEqual(vault.zones[beside].lives, 5, "the zone beside keeps its lives")
        self.assertEqual({c for c in vault.dissipated if vault.zone_of(c) == beside}, theirs)
        self.assertFalse(any(vault.zone_of(cell) == START for cell in vault.dissipated))
        self.assertFalse(vault.armed_at(MIDDLE), "its traps wait for the next touch")
        self.assertEqual(lives_text(vault), "4/5")
        self.assertEqual(news_text(vault.news), "A trap went off · 4 lives left in this zone")  # type: ignore[arg-type]
        vault.dissipate(MIDDLE)
        self.assertEqual(len(vault.traps), 2 * ZONE_TRAPS, "dealt again, as many")

    def test_a_reset_keeps_the_zones_solved_sectors(self) -> None:
        vault = touched()
        sector = vault.sectors.of(MIDDLE)
        for cell in vault.sectors.cells(sector):
            if cell not in vault.traps:
                vault.dissipate(cell)
        self.assertIn(sector, vault.solved)
        kept = {cell for cell in vault.sectors.cells(sector) if cell in vault.traps}
        vault.dissipate(a_trap(vault))
        self.assertIn(sector, vault.solved)
        self.assertEqual(set(vault.traps), kept, "the solved sector's traps stay")

    def test_the_last_life_loses_the_zone_its_solved_sectors_and_all(self) -> None:
        vault = touched()
        sector = vault.sectors.of(MIDDLE)
        for cell in vault.sectors.cells(sector):
            if cell not in vault.traps:
                vault.dissipate(cell)
        elsewhere = (START[0] * ZONE + 60, START[1] * ZONE + 60)  # (outside the solved sector)
        for _life in range(5):
            vault.dissipate(elsewhere)  # (dealt again)
            vault.dissipate(a_trap(vault))
        self.assertNotIn(sector, vault.solved)
        self.assertEqual((vault.dissipated, vault.traps, vault.seals), (set(), frozenset(), set()))
        self.assertEqual(vault.zones[START].lives, 5, "it starts again with its lives back")
        self.assertEqual(vault.to_deal, Size.ANCIENTS.traps)
        self.assertFalse(vault.over)
        self.assertEqual(news_text(vault.news), "The zone's last life is gone · it starts again")  # type: ignore[arg-type]

    def test_hardcore_loses_a_zone_at_its_first_trap_and_zen_never(self) -> None:
        hard = touched(Mode.HARDCORE)
        hard.dissipate(a_trap(hard))
        self.assertEqual(hard.dissipated, set())
        self.assertFalse(hard.over, "a zone is lost, not the vault")
        zen = touched(Mode.ZEN)
        for _trap in range(5):
            zen.dissipate(MIDDLE)
            zen.dissipate(a_trap(zen))
        self.assertIsNone(zen.zones[START].lives)
        self.assertEqual(lives_text(zen), "∞")
        self.assertEqual(news_text(zen.news), "A trap went off · the zone resets")  # type: ignore[arg-type]

    def test_a_cleared_zone_stays_cleared(self) -> None:
        vault = touched()
        clear_zone(vault, START)
        safe = {cell for cell in vault.zone_cells(START) if cell not in vault.traps}
        for trap in [cell for cell in vault.traps if vault.zone_of(cell) == START][:3]:
            vault.dissipate(trap)  # (sealed when its sector was solved: nothing happens)
        self.assertTrue(safe <= vault.dissipated)
        self.assertTrue(vault.zones[START].cleared)


if __name__ == "__main__":
    unittest.main()
