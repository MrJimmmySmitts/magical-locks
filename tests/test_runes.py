"""The vault's guardians, runes and timed sectors: laid out, dealt guess-free, played, kept."""

from __future__ import annotations

import collections
import json
import unittest
from typing import Any
from unittest import mock

from savekit.check import DamagedError
from test_drawing import Recorder

from magicallocks import finds
from magicallocks.drawing.zones import draw
from magicallocks.finds import (
    ALTERED_A_ZONE,
    CHARMS,
    GUARDIAN_TRAPS,
    LAYOUT,
    START_RUNES,
    Kind,
    lay_out,
)
from magicallocks.modes import Mode
from magicallocks.relics import RELICS
from magicallocks.runes import DEALT, RESTING, RUNES, Rune, counted, counts_table, reach, veiled
from magicallocks.setting import quiet_patch, set_traps
from magicallocks.solver import Reasoner, counted_by, neighbour_table
from magicallocks.vault import START, ZONE, ZONES, Event, Vault, ZoneNews
from magicallocks.vaultclocks import TIMED_STEPS, Clocks
from magicallocks.vaultform import from_form, to_form
from magicallocks.vaultmap import SECTOR, SIDE, Sector, Zone, every_zone, zone_sectors
from magicallocks.vaultwords import zone_news_text

NEAR: Zone = (START[0] + 1, START[1])  # (a zone beside the middle, with runes)


def zone_of_sector(sector: Sector) -> Zone:
    """Return the zone ``sector`` is in."""
    return sector[0] // SIDE, sector[1] // SIDE


def sector_with(vault: Vault, zone: Zone, rune: Rune | None, *, guardian: bool = False) -> Sector:
    """Return a sector of ``zone`` with ``rune`` (or the guardian), or fail the test."""
    layout = vault.hoard.layout
    for sector in zone_sectors(zone):
        if guardian and sector in layout.guardians:
            return sector
        if not guardian and rune is not None and layout.runes.get(sector) is rune:
            return sector
    raise unittest.SkipTest(f"no {rune or 'guardian'} in {zone} for this seed")


def vault_with(rune: Rune, mode: Mode = Mode.STANDARD) -> tuple[Vault, Sector]:
    """Return a vault with a ``rune`` sector in an uncovered zone, and that sector.

    A resting rune is laid out for it all the same, as it will be once it's back.
    """
    for seed in range(40):
        with mock.patch.object(finds, "RESTING", frozenset()):
            vault = Vault(seed, mode=mode)
        for zone in every_zone():
            if zone == START:
                continue
            for sector in zone_sectors(zone):
                if vault.hoard.layout.runes.get(sector) is rune:
                    vault.uncovered.add(zone)
                    return vault, sector
    raise AssertionError(f"no {rune}")  # pragma: no cover - every vault has each rune


def touch(vault: Vault, cell: tuple[int, int]) -> None:
    vault.point(cell[0] + 0.5, cell[1] + 0.5, alt=False)


def middle_of(sector: Sector) -> tuple[int, int]:
    return sector[0] * SECTOR + SECTOR // 2, sector[1] * SECTOR + SECTOR // 2


def solve(vault: Vault, sector: Sector) -> None:
    for cell in vault.sectors.cells(sector):
        if cell not in vault.traps:
            vault.dissipate(cell)


class RuleTests(unittest.TestCase):
    def test_what_each_rule_counts(self) -> None:
        self.assertEqual(len(reach(None)), 8)
        self.assertEqual(set(reach(Rune.CROSS)), {(0, -1), (-1, 0), (1, 0), (0, 1)})
        self.assertEqual(len(reach(Rune.FAR)), 24)
        self.assertEqual(len(reach(Rune.TIMED)), 8, "a timed sector's numbers are plain")
        self.assertEqual(reach(Rune.VEILED, (0, 0)), (), "a veiled stone counts nothing")
        self.assertEqual(len(reach(Rune.VEILED, (1, 0))), 8, "the rest of its sector count")

    def test_a_third_of_a_veiled_sector_is_veiled_in_diagonals(self) -> None:
        stones = [(x, y) for y in range(SECTOR) for x in range(SECTOR)]
        dark = [stone for stone in stones if veiled(stone)]
        self.assertAlmostEqual(len(dark) / len(stones), 1 / 3, delta=0.01)
        self.assertTrue(veiled((0, 0)) and veiled((1, 1)) and veiled((2, 2)))
        self.assertFalse(veiled((1, 0)) or veiled((0, 1)))

    def test_a_number_never_counts_past_its_zones_walls(self) -> None:
        corner = (ZONE, ZONE)  # (a zone's top left stone)
        self.assertEqual(len(list(counted(corner, None))), 3)
        self.assertEqual(len(list(counted(corner, Rune.FAR))), 8)
        self.assertTrue(all(x >= ZONE and y >= ZONE for x, y in counted(corner, Rune.FAR)))

    def test_a_zone_without_runes_counts_as_a_plain_lock(self) -> None:
        self.assertEqual(counts_table({}), neighbour_table(ZONE, ZONE))

    def test_counted_by_turns_what_counts_round(self) -> None:
        table = counts_table({(0, 0): Rune.FAR, (1, 0): Rune.CROSS, (2, 0): Rune.VEILED})
        back = counted_by(table)
        for cell, around in enumerate(table):
            for other in around:
                self.assertIn(cell, back[other])
        self.assertEqual(sum(map(len, table)), sum(map(len, back)))


class LayoutTests(unittest.TestCase):
    def test_every_zone_but_the_middle_has_a_guardian_and_two_runes(self) -> None:
        for seed in range(6):
            layout = lay_out(seed)
            guardians = collections.Counter(zone_of_sector(s) for s in layout.guardians)
            runes = collections.Counter(zone_of_sector(s) for s in layout.runes)
            others = set(every_zone()) - {START}
            self.assertEqual(set(guardians), others, seed)
            self.assertEqual(set(guardians.values()), {1})
            self.assertLessEqual({runes[zone] for zone in others}, set(range(ALTERED_A_ZONE + 1)))
            self.assertFalse(layout.guardians & set(layout.runes), "a guardian has no rune")
            outside = [rune for s, rune in layout.runes.items() if zone_of_sector(s) != START]
            kinds = collections.Counter(outside)
            self.assertEqual(set(kinds), set(DEALT), "no rune resting")
            altered = (ZONES * ZONES - 1) * ALTERED_A_ZONE
            self.assertEqual(set(kinds.values()), {altered // len(RUNES)}, "even")

    def test_a_resting_rune_leaves_its_sectors_plain_and_the_rest_as_they_were(self) -> None:
        self.assertEqual(RESTING, {Rune.VEILED})
        for seed in range(6):
            with mock.patch.object(finds, "RESTING", frozenset()):
                every = lay_out(seed)
            now = lay_out(seed)
            kept = {s: r for s, r in every.runes.items() if r not in RESTING}
            self.assertEqual(dict(now.runes), kept)
            self.assertLess(len(now.runes), len(every.runes))
            self.assertEqual((now.finds, now.sealed, now.guardians),
                             (every.finds, every.sealed, every.guardians))  # fmt: skip

    def test_the_middle_zone_has_one_of_each_rune_but_timed_and_no_guardian(self) -> None:
        self.assertEqual(START_RUNES, (Rune.CROSS, Rune.VEILED, Rune.FAR))
        for seed in range(6):
            layout = lay_out(seed)
            middle = {s: rune for s, rune in layout.runes.items() if zone_of_sector(s) == START}
            dealt = [rune for rune in START_RUNES if rune not in RESTING]
            self.assertEqual(sorted(middle.values(), key=RUNES.index), dealt)
            self.assertFalse(set(middle) & set(layout.finds), "never where a find is")

    def test_a_vault_of_the_old_layout_has_no_middle_runes_and_the_rest_the_same(self) -> None:
        for seed in range(6):
            old, new = lay_out(seed, 1), lay_out(seed)
            self.assertEqual((old.version, new.version), (1, LAYOUT))
            self.assertFalse([s for s in old.runes if zone_of_sector(s) == START])
            outside = {s: r for s, r in new.runes.items() if zone_of_sector(s) != START}
            self.assertEqual(old.runes, outside, "the rest laid out as it was")
            self.assertEqual((set(old.finds), old.sealed, old.guardians),
                             (set(new.finds), new.sealed, new.guardians))  # fmt: skip
            lasting = {Kind.KEY, Kind.RELIC}
            kept_old = {s: f for s, f in old.finds.items() if f.kind in lasting}
            kept_new = {s: f for s, f in new.finds.items() if f.kind in lasting}
            self.assertEqual(kept_old, kept_new, "the keys and relics where they were")
            charms = {f.kind for f in old.finds.values()} - lasting
            self.assertEqual(charms, set(CHARMS[:3]),
                             "the old layout's charms: no dowsing rods")  # fmt: skip
            self.assertIn(Kind.DOWSE, {f.kind for f in new.finds.values()})

    def test_the_relics_are_held_by_guardians_and_keys_never(self) -> None:
        for seed in range(6):
            layout = lay_out(seed)
            relics = {s for s, f in layout.finds.items() if f.kind is Kind.RELIC}
            keys = {s for s, f in layout.finds.items() if f.kind is Kind.KEY}
            self.assertEqual(len(relics), len(RELICS))
            self.assertLessEqual(relics, layout.guardians)
            self.assertFalse(keys & layout.guardians)
            self.assertLessEqual(layout.guardians, set(layout.finds), "each holds a find")


class DealTests(unittest.TestCase):
    def test_a_zone_with_runes_and_a_guardian_deals_guess_free_with_its_share(self) -> None:
        vault = Vault(3)
        vault.uncovered.add(NEAR)
        guardian = sector_with(vault, NEAR, None, guardian=True)
        veiled_sector = next(
            (s for s in zone_sectors(NEAR) if vault.hoard.layout.runes.get(s) is Rune.VEILED),
            next(s for s in zone_sectors(NEAR) if s in vault.hoard.layout.runes),
        )
        first = next(c for c in vault.sectors.cells(veiled_sector) if veiled(c))
        touch(vault, first)
        traps = {c for c in vault.traps if vault.zone_of(c) == NEAR}
        self.assertEqual(len(traps), 740)
        self.assertEqual(sum(1 for c in vault.sectors.cells(guardian) if c in traps),
                         GUARDIAN_TRAPS)  # fmt: skip
        self.assertGreater(len(vault.dissipated), 9, "a patch opened, even on a veiled stone")
        side = ZONE // SECTOR
        runes = vault.hoard.layout.runes
        table = counts_table({(s[0] % side, s[1] % side): runes[s]
                              for s in zone_sectors(NEAR) if s in runes})  # fmt: skip
        left, top = NEAR[0] * ZONE, NEAR[1] * ZONE
        local = (first[0] - left, first[1] - top)
        patch = [x + y * ZONE for x, y in quiet_patch(ZONE, ZONE, local, table)]
        reasoner = Reasoner(ZONE, ZONE, {(x - left) + (y - top) * ZONE for x, y in traps},
                            local[0] + local[1] * ZONE, patch, (), table)  # fmt: skip
        self.assertTrue(reasoner.solve(), "no guess needed")

    def test_a_heavy_region_keeps_its_share_while_mending(self) -> None:
        import random

        region = [(x, y) for y in range(8) for x in range(8)]
        traps = set_traps(random.Random(5), 24, 24, 90, (20, 20), heavy=(region, 20))
        self.assertEqual(len(traps), 90)
        self.assertEqual(sum(1 for t in traps if t in set(region)), 20)

    def test_a_stone_only_traps_count_is_freed_by_mending_not_a_new_deal(self) -> None:
        # (A zone's corner in a Veiled sector can shut a safe stone in behind traps and
        # veiled stones; dealing the whole zone again for it made the slowest deals.)
        from unittest import mock

        from magicallocks import setting

        made = mock.Mock(wraps=setting.Reasoner)
        touches = [
            (1, (8, 2), (526, 168)),
            (1, (4, 7), (260, 484)),
            (1, (4, 2), (309, 182)),
            (1, (4, 0), (298, 7)),
            (0, (8, 7), (530, 504)),
        ]  # (each dealt twice before)
        for seed, zone, first in touches:
            vault = Vault(seed)
            vault.uncovered.add(zone)  # (as if one beside it were cleared)
            with mock.patch.object(setting, "Reasoner", made):
                vault.pointed(*first, alt=False)
            self.assertEqual(vault.zones[zone].to_deal, 0, "dealt")
        self.assertEqual(made.call_count, len(touches), "each zone dealt once, and mended")


class PlayTests(unittest.TestCase):
    def test_a_veiled_stone_shows_nothing_and_spreads_nothing(self) -> None:
        vault, sector = vault_with(Rune.VEILED)
        cell = next(c for c in vault.sectors.cells(sector) if veiled(c))
        self.assertEqual(list(vault.counted(cell)), [])
        self.assertEqual(vault.energy(cell), 0)
        plain = next(c for c in vault.sectors.cells(sector)
                     if not veiled(c) and 0 < c[0] % SECTOR < SECTOR - 1
                     and 0 < c[1] % SECTOR < SECTOR - 1)  # fmt: skip
        self.assertEqual(len(list(vault.counted(plain))), 8)

    def test_cross_and_far_sight_numbers_count_what_they_say(self) -> None:
        vault, sector = vault_with(Rune.CROSS)
        self.assertEqual(len(list(vault.counted(middle_of(sector)))), 4)
        vault, sector = vault_with(Rune.FAR)
        self.assertEqual(len(list(vault.counted(middle_of(sector)))), 24)


class TimedTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vault, self.sector = vault_with(Rune.TIMED)
        touch(self.vault, middle_of(self.sector))
        self.zone = zone_of_sector(self.sector)

    def test_the_clock_starts_with_the_first_stone_and_shows(self) -> None:
        self.assertIn(self.sector, self.vault.clocks.due)
        self.assertEqual(self.vault.clocks.seconds_left(self.vault.ticks)[self.sector], 90)

    def test_run_out_it_costs_a_life_and_resets_the_zone(self) -> None:
        vault = self.vault
        vault.ticks = vault.clocks.due[self.sector]
        vault.update()
        news = vault.news
        assert isinstance(news, ZoneNews)
        self.assertEqual(news.event, Event.TIMED_OUT)
        self.assertEqual(vault.zones[self.zone].lives, 4)
        self.assertNotIn(self.sector, vault.clocks.due, "forgotten: it starts again when touched")
        self.assertIn("The clock ran out", zone_news_text(news))

    def test_solved_in_time_it_gives_a_charm(self) -> None:
        vault = self.vault
        before = sum(vault.hoard.charms.values())
        solve(vault, self.sector)
        self.assertIn(self.sector, vault.solved)
        self.assertEqual(sum(vault.hoard.charms.values()), before + 3)
        news = vault.news
        assert isinstance(news, ZoneNews)
        self.assertEqual(news.event, Event.BEAT)
        self.assertNotIn(self.sector, vault.clocks.due)

    def test_zen_has_no_clock(self) -> None:
        vault, sector = vault_with(Rune.TIMED, Mode.ZEN)
        touch(vault, middle_of(sector))
        self.assertEqual(vault.clocks.due, {})

    def test_beating_the_clock_is_said(self) -> None:
        news = ZoneNews((0, 0), False, 3, 3, charms=CHARMS[:3], event=Event.BEAT)
        self.assertEqual(zone_news_text(news), "Beat the clock · +Ward +Scry +Heart · 3 left")


class ClockTests(unittest.TestCase):
    def test_a_clock_runs_out_once_and_a_late_solve_earns_nothing(self) -> None:
        clocks = Clocks()
        clocks.start((1, 1), 0)
        clocks.start((1, 1), 50)  # (already running: kept)
        self.assertEqual(clocks.expired(TIMED_STEPS - 1), [])
        self.assertEqual(clocks.expired(TIMED_STEPS), [(1, 1)])
        self.assertEqual(clocks.expired(TIMED_STEPS + 1), [])
        clocks.start((2, 2), 0)
        self.assertFalse(clocks.stop((2, 2), TIMED_STEPS), "too late")
        self.assertFalse(clocks.stop((3, 3), 0), "never started")


class KeptTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vault, self.sector = vault_with(Rune.TIMED)
        touch(self.vault, middle_of(self.sector))
        self.vault.ticks += 600
        self.vault.hoard.earned = 1  # (a clock beaten before 0.13)
        self.vault.hoard.charms[Kind.WARD] += 1
        self.form: dict[str, Any] = json.loads(json.dumps(to_form(self.vault)))

    def test_clocks_and_charms_earned_are_kept(self) -> None:
        back = from_form(self.form, Mode.STANDARD)
        left = self.vault.clocks.due[self.sector] - self.vault.ticks
        self.assertEqual(back.clocks.due[self.sector] - back.ticks, left)
        self.assertEqual(back.hoard.earned, 1)
        self.assertEqual(back.hoard.charms[Kind.WARD], self.vault.hoard.charms[Kind.WARD])

    def test_clocks_that_dont_add_up_are_refused(self) -> None:
        plain = next(s for s in zone_sectors(START))
        for clocks in (
            [[*plain, 100]],  # (no timed sector there)
            [[*self.sector, TIMED_STEPS + 1]],  # (more time than a clock gives)
            [[*self.sector]],
            "soon",
        ):
            with self.subTest(clocks=clocks), self.assertRaises(DamagedError):
                from_form({**self.form, "clocks": clocks}, Mode.STANDARD)
        with self.assertRaises(DamagedError):  # (charms earned that weren't)
            from_form({**self.form, "earned": 0}, Mode.STANDARD)


class DrawnTests(unittest.TestCase):
    def test_special_sectors_are_named_while_readable_and_veiled_stones_dotted(self) -> None:
        vault, sector = vault_with(Rune.VEILED)
        touch(vault, middle_of(sector))
        zone = zone_of_sector(sector)
        left, top = zone[0] * ZONE, zone[1] * ZONE
        sketch = Recorder(seen=(left, top, left + ZONE, top + ZONE), points=20.0)
        draw(sketch, vault)  # type: ignore[arg-type]
        words = sketch.words()
        self.assertIn("Veiled", words)
        self.assertIn("Guardian", words)
        dots = [kw for kind, _a, kw in sketch.marks
                if kind == "box" and kw.get("fill") == sketch.colours.purple]  # fmt: skip
        dark = [c for c in vault.dissipated if veiled(c) and vault.sectors.of(c) == sector]
        self.assertEqual(len(dots), len(dark))


if __name__ == "__main__":
    unittest.main()
