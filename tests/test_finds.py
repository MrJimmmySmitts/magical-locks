"""What's hidden in the Vault of the Ancients: laid out from the seed, found, and used."""

from __future__ import annotations

import collections
import unittest

from magicallocks.finds import CHARMS, FINDS_A_ZONE, SEALED, Find, Kind, lay_out
from magicallocks.modes import Mode
from magicallocks.relics import RELICS
from magicallocks.vault import START, ZONE, ZONE_TRAPS, ZONES, Event, Vault, ZoneNews
from magicallocks.vaultmap import SIDE, Sector, Zone, beside, every_zone, zone_sectors
from magicallocks.vaultwords import relic_lines, zone_news_text


def zone_of_sector(sector: Sector) -> Zone:
    """Return the zone ``sector`` is in."""
    return sector[0] // SIDE, sector[1] // SIDE


MIDDLE = (START[0] * ZONE + 30, START[1] * ZONE + 30)


def touched(mode: Mode = Mode.STANDARD, seed: int = 1) -> Vault:
    """Return a vault with its middle zone dealt by a touch."""
    vault = Vault(seed, mode=mode)
    vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
    return vault


def solve(vault: Vault, sector: tuple[int, int]) -> None:
    """Dissipate every stone of ``sector`` that isn't a trap."""
    for cell in vault.sectors.cells(sector):
        if cell not in vault.traps:
            vault.dissipate(cell)


def a_trap(vault: Vault, zone: tuple[int, int] = START) -> tuple[int, int]:
    """Return a trap in ``zone`` not sealed."""
    return next(
        c for c in sorted(vault.traps) if vault.zone_of(c) == zone and c not in vault.seals
    )


class LayoutTests(unittest.TestCase):
    def test_the_finds_are_as_agreed_for_any_seed(self) -> None:
        for seed in range(12):
            layout = lay_out(seed)
            kinds = collections.Counter(find.kind for find in layout.finds.values())
            self.assertEqual(len(layout.finds), FINDS_A_ZONE * ZONES * ZONES, seed)
            self.assertEqual((kinds[Kind.KEY], kinds[Kind.RELIC]), (SEALED, len(RELICS)))
            charms = [kinds[kind] for kind in CHARMS]
            self.assertLessEqual(max(charms) - min(charms), 1, "charms in turn")
            relics = [find.relic for find in layout.finds.values() if find.kind is Kind.RELIC]
            self.assertEqual(sorted(relics), sorted(relic.key for relic in RELICS), "each once")
            per_zone = collections.Counter(zone_of_sector(s) for s in layout.finds)
            self.assertEqual(set(per_zone.values()), {FINDS_A_ZONE})

    def test_sealed_zones_are_far_out_and_leave_the_rest_joined_up(self) -> None:
        for seed in range(12):
            sealed = lay_out(seed).sealed
            self.assertEqual(len(sealed), SEALED)
            for zone in sealed:
                self.assertGreaterEqual(max(abs(zone[0] - START[0]), abs(zone[1] - START[1])), 2)
            reached, waiting = {START}, [START]
            while waiting:
                for near in beside(waiting.pop()):
                    if near not in reached and near not in sealed:
                        reached.add(near)
                        waiting.append(near)
            self.assertEqual(reached, set(every_zone()) - sealed, seed)

    def test_each_key_opens_its_own_zone_and_is_never_behind_a_seal(self) -> None:
        for seed in range(12):
            layout = lay_out(seed)
            keys = {s: f for s, f in layout.finds.items() if f.kind is Kind.KEY}
            self.assertEqual({f.opens for f in keys.values()}, set(layout.sealed))
            for sector in keys:
                self.assertNotIn(zone_of_sector(sector), layout.sealed | {START})

    def test_a_seed_lays_out_the_same_finds_and_another_seed_others(self) -> None:
        self.assertEqual(lay_out(5), lay_out(5))
        self.assertNotEqual(lay_out(5).finds, lay_out(6).finds)


class FindingTests(unittest.TestCase):
    def test_every_sector_pays_a_charm_and_a_special_one_three_once_only(self) -> None:
        vault = touched()
        hoard = vault.hoard
        rune = next(s for s in zone_sectors(START) if hoard.layout.special(s))
        plain = next(s for s in zone_sectors(START)
                     if not hoard.layout.special(s) and s not in vault.solved)  # fmt: skip
        before = sum(hoard.charms.values())
        solve(vault, plain)
        self.assertEqual(sum(hoard.charms.values()), before + 1)
        solve(vault, rune)
        self.assertEqual(sum(hoard.charms.values()), before + 4)
        news = vault.news
        assert isinstance(news, ZoneNews)
        self.assertEqual(len(news.charms), 3)
        self.assertLessEqual(max(hoard.charms.values()) - min(hoard.charms.values()), 1, "in turn")
        self.assertEqual(hoard.found, set(), "no charm is hidden now")
        had = dict(hoard.charms)
        while plain in vault.solved:  # (till the zone's lost, and the sector charged again)
            vault.carried_on()
            vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
            vault.dissipate(a_trap(vault))
        vault.carried_on()
        vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
        solve(vault, plain)
        self.assertIn(plain, vault.solved)
        self.assertEqual(hoard.charms, had, "not paid twice")

    def test_a_vault_pays_about_1700_charms_in_all_and_hearts_only_in_standard(self) -> None:
        for mode, kinds in ((Mode.STANDARD, 4), (Mode.ZEN, 3), (Mode.HARDCORE, 3)):
            vault = Vault(1, mode=mode)
            for sector in vault.sectors:
                vault.hoard.pay(sector)
            charms = vault.hoard.charms
            self.assertEqual(sum(charms.values()), 1296 + 2 * 202)
            self.assertEqual(sum(1 for count in charms.values() if count), kinds, mode)
            self.assertEqual(charms[Kind.HEART] > 0, mode is Mode.STANDARD)
            self.assertEqual({kind: vault.hoard.had(kind) for kind in CHARMS}, charms)

    def test_a_key_or_a_relic_is_said_with_its_charms_counted(self) -> None:
        key = Find(Kind.KEY, opens=(0, 0))
        news = ZoneNews((0, 0), False, 4, 5, found=key, charms=(Kind.WARD,))
        self.assertEqual(
            zone_news_text(news),
            "Sector cleared · found a key to a locked zone, +1 charm · 4 left",
        )
        relic = Find(Kind.RELIC, relic="relic-03")
        news = ZoneNews((0, 0), False, 4, 5, found=relic, charms=CHARMS[:3])
        self.assertIn("found Relic 3, +3 charms", zone_news_text(news))

    def test_a_guardian_holds_more_traps_than_any_plain_sector_does_on_average(self) -> None:
        zone = (START[0] + 1, START[1])
        vault = Vault(3)
        vault.uncovered.add(zone)
        vault.point(zone[0] * ZONE + 30.5, zone[1] * ZONE + 30.5, alt=False)
        counts = {s: sum(c in vault.traps for c in vault.sectors.cells(s))
                  for s in zone_sectors(zone)}  # fmt: skip
        (guardian,) = set(counts) & vault.hoard.layout.guardians
        plain = [count for sector, count in counts.items() if sector != guardian]
        self.assertGreater(counts[guardian], 1.2 * sum(plain) / len(plain))

    def test_a_sealed_zone_stays_covered_till_its_key_is_found(self) -> None:
        vault = Vault(1)
        sealed = sorted(vault.hoard.layout.sealed)[0]
        vault.uncovered.add(sealed)  # (as if a zone beside it were cleared)
        self.assertTrue(vault.is_covered(sealed))
        vault.point(sealed[0] * ZONE + 5.5, sealed[1] * ZONE + 5.5, alt=False)
        self.assertFalse(vault.armed_at((sealed[0] * ZONE + 5, sealed[1] * ZONE + 5)))
        key = next(s for s, f in vault.hoard.layout.finds.items() if f.opens == sealed)
        vault.hoard.find(key)
        self.assertFalse(vault.is_covered(sealed))
        self.assertEqual(Find(Kind.KEY, opens=sealed).name, "a key to a locked zone")


class CharmTests(unittest.TestCase):
    def test_a_raised_ward_soaks_up_the_next_trap_in_its_zone(self) -> None:
        vault = touched()
        self.assertFalse(vault.use(Kind.WARD), "none carried")
        vault.hoard.charms[Kind.WARD] = 2
        self.assertTrue(vault.use(Kind.WARD))
        self.assertFalse(vault.use(Kind.WARD), "one at a time in a zone")
        self.assertEqual(vault.hoard.charms[Kind.WARD], 1)
        opened = set(vault.dissipated)
        trap = a_trap(vault)
        vault.point(trap[0] + 0.5, trap[1] + 0.5, alt=False)
        self.assertEqual(vault.lives, 5, "no life lost")
        self.assertEqual(vault.dissipated, opened, "no reset")
        self.assertIn(trap, vault.seals, "the trap is shown")
        self.assertIn(trap, vault.locked, "sealed for good")
        news = vault.news
        assert news is not None
        self.assertEqual(news.event, Event.SOAKED)
        vault.dissipate(a_trap(vault))
        self.assertEqual(vault.lives, 4, "the ward is gone")

    def test_a_scrying_stone_finds_one_trap_of_the_sector_for_good(self) -> None:
        vault = touched()
        self.assertFalse(vault.use(Kind.SCRY), "none carried")
        vault.hoard.charms[Kind.SCRY] = 1
        self.assertTrue(vault.use(Kind.SCRY))
        self.assertFalse(vault.use(Kind.SCRY), "put down")
        self.assertEqual(vault.hoard.charms[Kind.SCRY], 1, "putting it down spends nothing")
        vault.use(Kind.SCRY)
        far = (START[0] * ZONE + 60, START[1] * ZONE + 60)
        sector = vault.sectors.of(far)
        before = set(vault.seals)
        vault.point(far[0] + 0.5, far[1] + 0.5, alt=False)
        found = vault.seals - before
        self.assertEqual(len(found), 1, "one trap, not the sector's")
        (trap,) = found
        self.assertEqual((trap in vault.traps, vault.sectors.of(trap)), (True, sector))
        self.assertEqual(vault.locked, {trap})
        self.assertTrue(vault.revealed(trap), "shown as the lock shows a solved sector's")
        vault.seal(trap)
        self.assertIn(trap, vault.seals, "its seal can't be taken off")
        self.assertNotIn(far, vault.dissipated, "the touch scried, it didn't dissipate")
        self.assertEqual((vault.hoard.charms[Kind.SCRY], vault.hoard.scrying), (0, False))
        news = vault.news
        assert isinstance(news, ZoneNews)
        self.assertEqual(zone_news_text(news), "A trap is found · it's sealed for good")

    def test_scrying_finds_a_trap_not_sealed_yet_and_keeps_the_stone_if_none(self) -> None:
        vault = touched()
        far = (START[0] * ZONE + 60, START[1] * ZONE + 60)
        traps = sorted(c for c in vault.sectors.cells(vault.sectors.of(far)) if c in vault.traps)
        for trap in traps[1:]:
            vault.seal(trap)  # (the arcanist's own seals, on all but one)
        vault.hoard.charms[Kind.SCRY] = len(traps) + 1
        vault.use(Kind.SCRY)
        vault.point(far[0] + 0.5, far[1] + 0.5, alt=False)
        self.assertEqual(vault.locked, {traps[0]}, "the one not sealed")
        for _ in traps[1:]:
            vault.use(Kind.SCRY)
            vault.point(far[0] + 0.5, far[1] + 0.5, alt=False)
        self.assertEqual(vault.locked, set(traps), "then those sealed by hand")
        vault.use(Kind.SCRY)
        vault.point(far[0] + 0.5, far[1] + 0.5, alt=False)
        news = vault.news
        assert isinstance(news, ZoneNews)
        self.assertEqual(news.event, Event.NONE_SCRIED)
        self.assertEqual((vault.hoard.charms[Kind.SCRY], vault.hoard.scrying), (1, False))

    def test_a_life_lost_keeps_the_traps_found_and_losing_the_zone_doesnt(self) -> None:
        vault = touched()
        found = a_trap(vault)
        vault.lock_trap(found)
        vault.dissipate(a_trap(vault))
        self.assertEqual(vault.lives, 4)
        self.assertIn(found, vault.locked)
        self.assertEqual((found in vault.traps, found in vault.seals), (True, True))
        self.assertTrue(vault.carried_on(), "the mistake was showing")
        vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)  # (dealt again round it)
        self.assertIn(found, vault.traps, "the rest were dealt round it")
        self.assertEqual(sum(1 for c in vault.traps if vault.zone_of(c) == START),
                         ZONE_TRAPS, "no more traps than a zone has")  # fmt: skip
        while vault.zones[START].lives != 5 or found in vault.locked:
            vault.carried_on()
            vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
            vault.dissipate(a_trap(vault))
        self.assertEqual(vault.locked, set(), "the zone was lost, and them with it")

    def test_scrying_a_zone_not_dealt_says_so_and_keeps_the_stone(self) -> None:
        vault = touched()
        vault.uncovered.add((START[0] + 1, START[1]))
        vault.hoard.charms[Kind.SCRY] = 1
        vault.use(Kind.SCRY)
        vault.point((START[0] + 1) * ZONE + 3.5, START[1] * ZONE + 3.5, alt=False)
        news = vault.news
        assert isinstance(news, ZoneNews)
        self.assertEqual(news.event, Event.UNDEALT)
        self.assertEqual((vault.hoard.charms[Kind.SCRY], vault.hoard.scrying), (1, True))

    def test_a_heart_gives_a_life_even_past_the_first_five_but_not_in_zen(self) -> None:
        vault = touched()
        vault.hoard.charms[Kind.HEART] = 1
        self.assertTrue(vault.use(Kind.HEART))
        self.assertEqual((vault.lives, vault.zones[START].lives), (6, 6))
        self.assertFalse(vault.use(Kind.HEART), "none left")
        zen = touched(Mode.ZEN)
        zen.hoard.charms[Kind.HEART] = 1
        self.assertFalse(zen.use(Kind.HEART))
        self.assertEqual(zen.hoard.charms[Kind.HEART], 1, "kept")

    def test_no_charm_works_on_a_vault_not_open_or_over(self) -> None:
        vault = touched()
        vault.hoard.charms = dict.fromkeys(CHARMS, 1)
        vault.end()
        self.assertEqual((vault.use(Kind.WARD), vault.use(Kind.SCRY), vault.use(Kind.HEART)),
                         (False, False, False))  # fmt: skip


class CollectionTests(unittest.TestCase):
    def test_the_collection_shows_whats_found_and_hides_the_rest(self) -> None:
        lines = relic_lines({"relic-03", "nothing-real"})
        self.assertEqual(lines[0], f"Relics and lore pages found: 1 of {len(RELICS)}")
        self.assertIn("Relic 3: Still to be written.", lines)
        self.assertEqual(lines.count("? Still hidden"), len(RELICS) - 1)


if __name__ == "__main__":
    unittest.main()
