"""A vault kept between sessions: written compactly, read back whole, anything hostile refused."""

from __future__ import annotations

import base64
import copy
import json
import unittest
import zlib
from pathlib import Path
from typing import Any

from savekit.check import DamagedError

from magicallocks.finds import Kind
from magicallocks.modes import Mode
from magicallocks.vault import START, ZONE, ZONE_TRAPS, Vault
from magicallocks.vaultform import STONES, Stone, from_form, to_form

MIDDLE = (START[0] * ZONE + 30, START[1] * ZONE + 30)
BESIDE = (START[0] + 1, START[1])


def played(mode: Mode = Mode.STANDARD) -> Vault:
    """Return a vault played a while: a zone cleared, a trap set off beside it, seals placed."""
    vault = Vault(7, mode=mode)
    vault.point(MIDDLE[0] + 0.5, MIDDLE[1] + 0.5, alt=False)
    for cell in vault.zone_cells(START):
        if cell not in vault.traps:
            vault.dissipate(cell)
    first = (BESIDE[0] * ZONE + 20, BESIDE[1] * ZONE + 20)
    vault.point(first[0] + 0.5, first[1] + 0.5, alt=False)
    sector = vault.sectors.of(first)
    for cell in vault.sectors.cells(sector):
        if cell not in vault.traps:
            vault.dissipate(cell)
    trap = next(
        c for c in sorted(vault.traps) if vault.zone_of(c) == BESIDE and c not in vault.seals
    )
    vault.dissipate(trap)
    vault.point(first[0] + 0.5, first[1] + 0.5, alt=False)  # (dealt again)
    charged = next(c for c in vault.zone_cells(BESIDE) if c not in vault.dissipated)
    vault.seal(charged)
    for _step in range(90):
        vault.step()
    return vault


def through_json(form: dict[str, Any]) -> Any:
    """Return ``form`` as it's read back from a file."""
    return json.loads(json.dumps(form))


def packed(stones: bytes) -> str:
    """Return ``stones`` written as a form writes them."""
    return base64.b64encode(zlib.compress(stones)).decode("ascii")


class RoundTripTests(unittest.TestCase):
    def test_a_vault_read_back_is_the_vault_kept(self) -> None:
        for mode in Mode:
            kept = played(mode)
            back = from_form(through_json(to_form(kept)), mode)
            label = mode.label
            self.assertEqual(back.traps, kept.traps, label)
            self.assertEqual(back.dissipated, kept.dissipated, label)
            self.assertEqual(back.seals, kept.seals, label)
            self.assertEqual(back.solved, kept.solved, label)
            self.assertEqual(back.uncovered, kept.uncovered, label)
            self.assertEqual(back.zones, kept.zones, label)
            self.assertEqual((back.ticks, back.to_deal, back.score),
                             (kept.ticks, kept.to_deal, kept.score), label)  # fmt: skip
            self.assertEqual(back.seed, kept.seed)
            self.assertEqual((back.here, back.lives), (kept.here, kept.lives), label)

    def test_only_the_zones_touched_are_written_and_each_is_small(self) -> None:
        form = to_form(played())
        self.assertEqual(
            set(form["zones"]), {f"{START[0]},{START[1]}", f"{BESIDE[0]},{BESIDE[1]}"}
        )
        self.assertLess(len(json.dumps(form)), 8_000, "a few kilobytes, not hundreds")

    def test_only_the_zones_changed_since_last_written_are_written_again(self) -> None:
        vault = played()
        written: dict[str, Any] = {"0,0": "as written before"}
        vault.altered = {BESIDE}
        form = to_form(vault, written)
        self.assertEqual(set(form["zones"]), {"0,0", f"{BESIDE[0]},{BESIDE[1]}"})
        self.assertEqual(form["zones"]["0,0"], "as written before", "not written again")
        self.assertEqual(written, form["zones"], "brought up to date")
        self.assertEqual(to_form(played())["zones"][f"{BESIDE[0]},{BESIDE[1]}"],
                         form["zones"][f"{BESIDE[0]},{BESIDE[1]}"])  # fmt: skip

    def test_a_vault_read_back_plays_on_and_its_clock_carries_on(self) -> None:
        kept = played()
        back = from_form(through_json(to_form(kept)), Mode.STANDARD)
        self.assertEqual(back.seconds, kept.seconds)
        far = (START[0] * ZONE + 2, (START[1] - 1) * ZONE + 2)  # (the zone above: uncovered)
        back.point(far[0] + 0.5, far[1] + 0.5, alt=False)
        self.assertTrue(back.armed_at(far), "a new zone is dealt as before")
        self.assertEqual(len(back.traps), len(kept.traps) + ZONE_TRAPS)
        back.step()
        self.assertEqual(back.ticks, kept.ticks + 1, "the clock runs on from where it was")

    def test_a_touch_on_a_zone_already_dealt_starts_the_clock(self) -> None:
        back = from_form(through_json(to_form(played())), Mode.STANDARD)
        self.assertFalse(back.phase.name == "PLAYING")
        stone = next(c for c in back.zone_cells(BESIDE) if c in back.dissipated)
        back.point(stone[0] + 0.5, stone[1] + 0.5, alt=False)
        self.assertEqual(back.phase.name, "PLAYING")


class HostileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.form = through_json(to_form(played()))
        self.zone = f"{BESIDE[0]},{BESIDE[1]}"

    def refused(self, form: Any, mode: Mode = Mode.STANDARD) -> str:
        with self.assertRaises(DamagedError) as caught:
            from_form(form, mode)
        return str(caught.exception)

    def changed(self, **zone: Any) -> dict[str, Any]:
        form = copy.deepcopy(self.form)
        form["zones"][self.zone].update(zone)
        return form

    def test_not_a_vault_of_this_version(self) -> None:
        forms: tuple[object, ...] = (
            None,
            [],
            "vault",
            {"version": 2},
            {**self.form, "version": "1"},
        )
        for form in forms:
            self.refused(form)

    def test_numbers_out_of_range_or_of_the_wrong_kind(self) -> None:
        for key, value in (("seed", -1), ("seed", 2**64), ("seed", "1; DROP TABLE"),
                           ("ticks", -5), ("ticks", 1.5), ("ticks", 10**13)):  # fmt: skip
            self.refused({**self.form, key: value})

    def test_zones_that_arent_real_ones(self) -> None:
        for key in ("9,9", "a,b", "1,2,3", "-1,4", "4" * 50, ""):
            form = copy.deepcopy(self.form)
            form["zones"][key] = form["zones"].pop(self.zone)
            self.refused(form)
        for uncovered in ([[9, 9]], [[0, 0]], [[4]], "everything", [[4, 4]] * 100):
            self.refused({**self.form, "uncovered": uncovered})
        for here in ([9, 9], [4], "4,4", None):
            self.refused({**self.form, "here": here})
        self.refused({**self.form, "zones": {str(n): {} for n in range(100)}})

    def test_lives_out_of_range(self) -> None:
        for lives in (0, 6, -1, None, "3"):  # (6: past the first five, with no heart used)
            self.refused(self.changed(lives=lives))
        self.assertIn("Zen", self.refused(self.form, Mode.ZEN), "lives in Zen")

    def test_traps_that_dont_add_up(self) -> None:
        for to_deal in (ZONE_TRAPS + 1, -1, "all"):
            self.refused(self.changed(to_deal=to_deal))
        to_deal = self.form["zones"][self.zone]["to_deal"]
        self.assertIn("add up", self.refused(self.changed(to_deal=to_deal + 1)))

    def test_a_zone_said_to_be_cleared_that_isnt(self) -> None:
        self.assertIn("cleared", self.refused(self.changed(cleared=True)))
        self.refused(self.changed(cleared="yes"))

    def test_stones_damaged_oversized_or_of_no_kind(self) -> None:
        bomb = packed(bytes(50 * STONES))  # (small, unpacking to fifty zones' worth)
        self.assertLess(len(bomb), 2_000)
        for stones in ("not base64!", packed(bytes(STONES - 1)), bomb, "A" * 100_000, 7,
                       packed(bytes([9]) * STONES), base64.b64encode(b"not zlib").decode(),
                       "'); DROP TABLE vaults; --"):  # fmt: skip
            self.refused(self.changed(stones=stones))

    def test_a_good_zone_with_its_stones_changed_still_has_to_add_up(self) -> None:
        stones = bytearray(STONES)
        stones[0] = Stone.TRAP
        self.assertIn("add up", self.refused(self.changed(stones=packed(bytes(stones)))))


if __name__ == "__main__":
    unittest.main()


class FindsKeptTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vault = played()
        finds = self.vault.hoard.layout.finds
        wards = [sector for sector, find in finds.items() if find.kind is Kind.WARD][:3]
        self.vault.hoard.found |= set(wards)
        self.wards = self.vault.hoard.had(Kind.WARD)
        self.vault.hoard.charms[Kind.WARD] = self.wards - 1
        self.vault.hoard.warded = {START}
        self.form = through_json(to_form(self.vault))

    def test_a_hearts_life_past_the_first_is_kept_but_no_more_than_hearts_gave(self) -> None:
        vault = played()
        hoard = vault.hoard
        self.assertGreaterEqual(hoard.charms[Kind.HEART], 2, "paid by the sectors solved")
        before = vault.zones[vault.here].lives or 0
        self.assertTrue(vault.use(Kind.HEART) and vault.use(Kind.HEART), "two hearts given")
        lives = vault.zones[vault.here].lives
        self.assertEqual(lives, before + 2)
        self.assertGreater(before + 2, 5, "past the first five")
        form = through_json(to_form(vault))
        self.assertEqual(from_form(form, Mode.STANDARD).zones[vault.here].lives, lives,
                         "a vault with a heart's life reads back (it was put aside)")  # fmt: skip
        key = f"{vault.here[0]},{vault.here[1]}"
        used = hoard.had(Kind.HEART) - hoard.charms[Kind.HEART]
        self.assertEqual(used, 2)
        form["zones"][key]["lives"] = 5 + used + 1  # (one more than the hearts used gave)
        with self.assertRaises(DamagedError):
            from_form(form, Mode.STANDARD)

    def test_the_traps_charms_found_are_kept_but_no_more_than_charms_used(self) -> None:
        vault = played()
        start = next(c for c in vault.zone_cells(BESIDE)
                     if c not in vault.dissipated and c not in vault.seals)  # fmt: skip
        vault.point(start[0] + 0.5, start[1] + 0.5, alt=False)  # (the zone dealt again)
        hidden = next(c for c in sorted(vault.traps) if not vault.revealed(c))
        self.assertTrue(vault.use(Kind.SCRY))
        vault.point(hidden[0] + 0.5, hidden[1] + 0.5, alt=False)
        self.assertEqual(len(vault.locked), 1)
        back = from_form(through_json(to_form(vault)), Mode.STANDARD)
        self.assertEqual(back.locked, vault.locked)
        self.assertLessEqual(back.locked, back.seals & back.traps)
        back.seal(next(iter(back.locked)))
        self.assertEqual(back.locked, back.seals & back.locked, "still sealed for good")
        more = next(c for c in sorted(vault.traps) if c not in vault.locked)
        vault.lock_trap(more)  # (sealed for good with no charm used)
        with self.assertRaises(DamagedError):
            from_form(through_json(to_form(vault)), Mode.STANDARD)

    def test_the_finds_found_charms_carried_and_wards_raised_are_kept(self) -> None:
        back = from_form(self.form, Mode.STANDARD)
        self.assertEqual(back.hoard.found, self.vault.hoard.found)
        self.assertEqual(back.hoard.charms, self.vault.hoard.charms)
        self.assertEqual(back.hoard.warded, {START})
        self.assertFalse(back.hoard.scrying, "a scrying stone held up isn't kept")

    def test_a_vault_kept_before_the_middle_runes_and_rods_keeps_its_layout(self) -> None:
        # (vault_v2.json was written by 0.8.1, before both: a seed's layout is never kept)
        kept = json.loads((Path(__file__).parent / "fixtures" / "vault_v2.json").read_text())
        self.assertEqual(kept["version"], 2)
        back = from_form(kept, Mode.STANDARD)
        layout = back.hoard.layout
        self.assertEqual(layout.version, 1)
        middle = [s for s in layout.rules if (s[0] // 4, s[1] // 4) == START]
        self.assertFalse(middle, "no runes in the middle, as it was dealt")
        self.assertNotIn(Kind.DOWSE, {find.kind for find in layout.finds.values()})
        self.assertEqual(back.hoard.found, {(18, 18), (19, 17)})
        self.assertEqual(back.hoard.charms[Kind.SCRY], 1)
        self.assertEqual(back.hoard.charms[Kind.HEART], 1)
        self.assertEqual(back.zones[(START[0] + 1, START[1])].lives, 2, "its lives, as kept")
        again = through_json(to_form(back))
        self.assertEqual((again["version"], again["layout"]), (4, 1), "and it's written so")
        self.assertEqual(from_form(again, Mode.STANDARD).hoard.layout, layout)
        self.assertEqual(from_form(again, Mode.STANDARD).dissipated, back.dissipated)
        self.assertEqual((self.form["version"], self.form["layout"]), (4, 2), "a new one")
        self.assertEqual(from_form(self.form, Mode.STANDARD).hoard.layout.version, 2)

    def test_a_vault_kept_before_sectors_paid_pays_from_now_on(self) -> None:
        # (vault_v3.json was written by 0.12.0: a zone cleared, one part played, one only sealed)
        kept = json.loads((Path(__file__).parent / "fixtures" / "vault_v3.json").read_text())
        self.assertEqual(kept["version"], 3)
        back = from_form(kept, Mode.STANDARD)
        hoard = back.hoard
        self.assertEqual(hoard.charms, {Kind.WARD: 1, Kind.SCRY: 1, Kind.HEART: 0, Kind.DOWSE: 1})
        self.assertEqual((len(back.solved), hoard.given), (19, 0), "those solved give nothing")
        self.assertEqual(hoard.paid, back.solved | hoard.found)
        below = (START[0], START[1] + 1)
        self.assertEqual(back.zones[BESIDE].traps, 820, "a zone dealt keeps its traps")
        self.assertEqual((back.zones[below].traps, back.zones[below].to_deal), (740, 740),
                         "one not dealt gets the fewer")  # fmt: skip
        self.assertEqual(back.zones[(0, 0)].traps, 740)
        for step in (back, from_form(through_json(to_form(back)), Mode.STANDARD)):
            self.assertEqual((step.zones, step.traps, step.locked, step.hoard.paid),
                             (back.zones, back.traps, back.locked, hoard.paid))  # fmt: skip
        sector = next(s for s in back.zone_sectors(BESIDE) if s not in hoard.paid)
        for cell in back.sectors.cells(sector):
            if cell not in back.traps:
                back.dissipate(cell)
        self.assertEqual(hoard.given, hoard.worth(sector), "the next one solved pays")

    def test_a_zone_that_holds_no_number_of_traps_one_ever_did_is_refused(self) -> None:
        key = f"{START[0]},{START[1]}"
        for traps in (0, 741, 10**9, "820", None):
            form = json.loads(json.dumps(self.form))
            form["zones"][key]["traps"] = traps
            with self.subTest(traps=traps), self.assertRaises(DamagedError):
                from_form(form, Mode.STANDARD)

    def test_a_vault_kept_before_the_finds_reads_with_nothing_found(self) -> None:
        old = {key: value for key, value in self.form.items()
               if key not in {"found", "charms", "warded", "layout", "paid", "given"}}  # fmt: skip
        old["version"] = 1
        old["zones"] = {}  # (its zones held other numbers of traps: vault_v3.json has some)
        back = from_form(old, Mode.STANDARD)
        self.assertEqual((back.hoard.found, back.hoard.warded), (set(), set()))
        self.assertEqual(set(back.hoard.charms.values()), {0})

    def test_finds_that_dont_add_up_are_refused(self) -> None:
        finds = self.vault.hoard.layout.finds
        empty = next(s for s in self.vault.sectors if s not in finds)
        too_many = [[0, 0], [1, 0]]  # (with all but one carried)
        for change in (
            {"found": [list(empty)]},  # (where nothing's hidden)
            {"found": [[99, 99]]},
            {"found": "everything"},
            {"charms": {"ward": self.wards + 1}},  # (more than were had)
            {"given": 10**6},  # (more than the sectors paid)
            {"given": -1},
            {"given": None},
            {"paid": "0"},  # (the sectors solved never paid)
            {"paid": "f" * 325},  # (more sectors than there are)
            {"paid": "0x1f"},
            {"paid": "-1"},
            {"paid": ""},
            {"paid": [1]},
            {"layout": 0},
            {"layout": 3},
            {"layout": "2"},
            {"charms": {"ward": 2, "sword": 1}},
            {"charms": ["ward"]},
            {"warded": too_many},  # (one more raised and carried than were found)
            {"warded": [[12, 0]]},
        ):
            with self.subTest(change=change), self.assertRaises(DamagedError):
                from_form({**self.form, **change}, Mode.STANDARD)
