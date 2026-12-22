"""A Vault of the Ancients as it's kept between sessions, and read back, checked (no toolkit).

A vault is played over many evenings, so it's kept as it stands: its seed and
time, the zones uncovered and the one last played, and each zone touched so far:
its lives, the traps it waits to deal, whether it's cleared, and its stones.
A zone's stones are one byte each (:class:`Stone`), 4,096 of them, compressed and
written as text: a few hundred bytes a zone where a list of stones would be tens of kilobytes. The
sectors solved aren't kept; they're worked out again (a sector is solved when
none of its stones is left but traps).

Read back, a form is hostile until checked (:func:`from_form`): its shape and
sizes, each zone's stones (decompressed no further than a zone's worth, so a
small file can't unpack into a huge one), and that it all adds up (each zone's
traps and traps to deal make as many as it holds; a seal only
on a stone still charged; a cleared zone wholly cleared). Anything else is
refused with :class:`~savekit.check.DamagedError`, saying why.
"""

from __future__ import annotations

import base64
import binascii
import zlib
from collections.abc import Callable, Mapping
from enum import IntEnum
from typing import Any

from savekit import check
from savekit.check import DamagedError

from magicallocks.finds import CHARMS, LAYOUT, Kind
from magicallocks.hoard import SPECIAL_PAYS
from magicallocks.lock import Closed
from magicallocks.modes import Mode
from magicallocks.runes import Rule
from magicallocks.vault import (
    OLD_ZONE_TRAPS,
    START,
    ZONE,
    ZONE_LIVES,
    ZONE_TRAPS,
    ZONES,
    Vault,
    Zone,
)
from magicallocks.vaultclocks import TIMED_STEPS
from magicallocks.vaultmap import SIDE, Sector

VERSION = 4
VERSIONS = (1, 2, 3, VERSION)  # (1: before the finds, read as nothing found)
LAYOUTS = {1: 1, 2: 1, 3: 2}
"""The layout (:func:`~magicallocks.finds.lay_out`) of a vault kept in each version before 4:
until 3, none had runes in the middle zone. A vault keeps the layout it was begun with, so
from version 4 the form says which it is."""
ACROSS = ZONES * SIDE  # the vault's side, in sectors
MOST_CHARMS = SPECIAL_PAYS * ACROSS * ACROSS + 1000  # (1000: found and earned before 0.13)
MOST_TICKS = 10**12  # far beyond any time played
MOST_SEED = 2**63
STONES = ZONE * ZONE  # in a zone
LONGEST_STONES = 64 * 1024  # a zone's stones, written: a few hundred bytes, at worst a few kB


class Stone(IntEnum):
    """What a stone is, as it's kept: one byte."""

    CHARGED = 0
    SEALED = 1  # charged, with a seal on it
    DISSIPATED = 2
    TRAP = 3  # dealt, not sealed
    SEALED_TRAP = 4
    LOCKED_TRAP = 5  # sealed for good: a charm found it


def to_form(vault: Vault, written: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return ``vault`` as JSON can hold it: only the zones touched so far.

    ``written`` is the zones as last written: then only the zones changed since
    (:attr:`~magicallocks.vault.Vault.altered`) are written again, and ``written``
    is brought up to date (a zone takes about a millisecond; a vault far into its
    play, a hundred).
    """
    zones = written if written is not None else {}
    for zone in vault.altered if written is not None else vault.zones:
        key = f"{zone[0]},{zone[1]}"
        zones.pop(key, None)
        state = vault.zones[zone]
        stones = _stones(vault, zone)
        untouched = state.to_deal == state.traps == ZONE_TRAPS
        fresh = untouched and state.lives == ZONE_LIVES[vault.mode]
        if fresh and not any(stones):
            continue
        zones[key] = {
            "lives": state.lives,
            "to_deal": state.to_deal,
            "traps": state.traps,
            "cleared": state.cleared,
            "stones": base64.b64encode(zlib.compress(stones, 9)).decode("ascii"),
        }
    return {
        "version": VERSION,
        "layout": vault.hoard.layout.version,
        "seed": vault.seed,
        "ticks": vault.ticks,
        "uncovered": sorted([list(zone) for zone in vault.uncovered]),
        "here": list(vault.here),
        "found": sorted([list(sector) for sector in vault.hoard.found]),
        "charms": {kind.value: count for kind, count in vault.hoard.charms.items()},
        "warded": sorted([list(zone) for zone in vault.hoard.warded]),
        "earned": vault.hoard.earned,
        "paid": _paid_text(vault.hoard.paid),
        "given": vault.hoard.given,
        "clocks": sorted([*sector, due - vault.ticks] for sector, due in vault.clocks.due.items()),
        "zones": dict(zones),
    }


def _stones(vault: Vault, zone: Zone) -> bytes:
    """Return ``zone``'s stones, a byte each, row by row."""
    codes = bytearray(STONES)
    for at, cell in enumerate(vault.zone_cells(zone)):
        sealed = cell in vault.seals
        if cell in vault.locked:
            codes[at] = Stone.LOCKED_TRAP
        elif cell in vault.traps:
            codes[at] = Stone.SEALED_TRAP if sealed else Stone.TRAP
        elif cell in vault.dissipated:
            codes[at] = Stone.DISSIPATED
        elif sealed:
            codes[at] = Stone.SEALED
    return bytes(codes)


def from_form(
    data: object,
    mode: Mode,
    closed: Closed | None = None,
    keep: Callable[[Vault], None] | None = None,
) -> Vault:
    """Return the vault ``data`` holds, in ``mode``, checked (handed to ``keep`` as it changes).

    Raises:
        DamagedError: if it isn't a vault of this version that adds up.
    """
    if not isinstance(data, Mapping):
        raise DamagedError("not a vault")
    if data.get("version") not in VERSIONS:
        raise DamagedError(f"version {data.get('version')!r}, not one of {VERSIONS}")
    seed = check.whole(data.get("seed"), "seed", MOST_SEED)
    ticks = check.whole(data.get("ticks", 0), "ticks", MOST_TICKS)
    version = data["version"]
    layout = LAYOUTS.get(version) or check.whole(data.get("layout"), "layout", LAYOUT)
    if layout == 0:
        raise DamagedError("layout 0, which there never was")
    vault = Vault(seed, closed, mode, keep, layout)
    vault.random.seed(seed * 1_000_003 + ticks)  # (not the deals a new vault of the seed makes)
    vault.uncovered = _uncovered(data)
    zones = data.get("zones", {})
    if not isinstance(zones, Mapping) or len(zones) > ZONES * ZONES:
        raise DamagedError("zones isn't a table of at most every zone")
    for key, kept in zones.items():
        _restore(vault, _zone(key), kept, old=version < VERSION)
    vault.to_deal = sum(state.to_deal for state in vault.zones.values())
    vault.score = len(vault.dissipated)
    vault.ticks = ticks
    vault.here = _pair(data.get("here", list(START)))
    vault.lives = vault.zones[vault.here].lives
    for sector in vault.sectors:
        stones = vault.sectors.cells(sector)
        if all(cell in vault.dissipated or cell in vault.traps for cell in stones):
            vault.solved.add(sector)
    _restore_hoard(vault, data, old=version < VERSION)
    _restore_clocks(vault, data)  # (after the sectors solved: none of theirs may run)
    return vault


def _restore_hoard(vault: Vault, data: Mapping[str, Any], *, old: bool) -> None:
    """Put the finds found, charms carried and wards raised into ``vault``, if they add up.

    No more charms were paid than the sectors that paid are worth (in a vault kept before
    sectors paid, ``old``, those solved or found by then count as paid: they give nothing);
    no more of a charm is carried, raised or not, than its kind has been had; the
    zones have no more lives past their first than the hearts used gave them; and no
    more traps are sealed for good than charms that find one were used (each finds one).
    """
    hoard = vault.hoard
    finds = hoard.layout.finds
    hearts_used = 0
    finders_used = 0  # (wards, scrying stones and dowsing rods: each finds a trap)
    for item in check.items(data, "found", len(finds)):
        sector = _sector(item)
        if sector not in finds:
            raise DamagedError("a find is said found where there's none")
        hoard.found.add(sector)
    hoard.warded = {_pair(item) for item in check.items(data, "warded", ZONES * ZONES)}
    hoard.earned = check.whole(data.get("earned", 0), "earned", len(finds))
    if old:
        hoard.paid = vault.solved | hoard.found
    else:
        hoard.paid = _paid(data.get("paid"))
        worth = sum(hoard.worth(sector) for sector in hoard.paid)
        hoard.given = check.whole(data.get("given"), "given", worth)
        if not vault.solved <= hoard.paid:
            raise DamagedError("a sector is solved that never paid its charms")
    charms = data.get("charms", {})
    if not isinstance(charms, Mapping) or set(charms) - {kind.value for kind in CHARMS}:
        raise DamagedError("charms isn't a table of the charms")
    for kind in CHARMS:
        hoard.charms[kind] = check.whole(charms.get(kind.value, 0), "charms", MOST_CHARMS)
        found = hoard.had(kind)
        raised = len(hoard.warded) if kind is Kind.WARD else 0
        if hoard.charms[kind] + raised > found:
            raise DamagedError(f"more {kind.value} charms than were found")
        if kind is Kind.HEART:
            hearts_used = found - hoard.charms[kind]
        else:
            finders_used += found - hoard.charms[kind] - raised
    if len(vault.locked) > finders_used:
        raise DamagedError("more traps are sealed for good than charms found them")
    most = ZONE_LIVES[vault.mode]
    if most is not None:
        given = sum(max((state.lives or 0) - most, 0) for state in vault.zones.values())
        if given > hearts_used:
            raise DamagedError("the zones have more lives than hearts gave them")


def _paid_text(paid: set[Sector]) -> str:
    """Return the sectors in ``paid`` as one hexadecimal number, a bit each, row by row."""
    return f"{sum(1 << (down * ACROSS + across) for across, down in paid):x}"


def _paid(text: object) -> set[Sector]:
    """Return the sectors ``text`` (from :func:`_paid_text`) says have paid."""
    if not isinstance(text, str) or not 0 < len(text) <= ACROSS * ACROSS // 4:
        raise DamagedError("the sectors paid aren't text of a vault's size")
    if set(text) - set("0123456789abcdef"):
        raise DamagedError("the sectors paid aren't a hexadecimal number")
    bits = int(text, 16)
    return {(at % ACROSS, at // ACROSS) for at in range(ACROSS * ACROSS) if bits >> at & 1}


def _restore_clocks(vault: Vault, data: Mapping[str, Any]) -> None:
    """Start again the timed sectors' clocks that were running, with the time they had left.

    Each must be a timed sector not solved, with no more time left than a clock gives.
    """
    rules = vault.hoard.layout.rules
    for item in check.items(data, "clocks", len(rules)):
        if not isinstance(item, list) or len(item) != 3:  # (across, down, steps left)
            raise DamagedError("a clock isn't a sector and its time")
        sector = _sector(item[:2])
        if rules.get(sector) is not Rule.TIMED or sector in vault.solved:
            raise DamagedError("a clock runs where there's no timed sector to solve")
        steps = check.whole(item[2], "a clock's time", TIMED_STEPS)
        vault.clocks.start(sector, vault.ticks, steps)


def _sector(item: object) -> Sector:
    """Return the sector ``item`` (two whole numbers) names, if it's in the vault."""
    if not isinstance(item, list) or len(item) != 2:  # (across and down)
        raise DamagedError("a sector isn't two numbers")
    most = ZONES * SIDE - 1
    return check.whole(item[0], "sector", most), check.whole(item[1], "sector", most)


def _uncovered(data: Mapping[str, Any]) -> set[Zone]:
    """Return the zones uncovered: real zones, the middle one among them."""
    found = check.items(data, "uncovered", ZONES * ZONES)
    uncovered = {_pair(item) for item in found}
    if START not in uncovered:
        raise DamagedError("the middle zone isn't uncovered")
    return uncovered


def _zone(key: object) -> Zone:
    """Return the zone a key such as ``"4,5"`` names."""
    if not isinstance(key, str) or len(key) > 8:  # ("8,8", and room to spare)
        raise DamagedError("a zone's key isn't short text")
    return _pair(key.split(","))


def _pair(item: object) -> Zone:
    """Return the zone ``item`` (two whole numbers, or their digits) names, if it's a real one."""
    if not isinstance(item, list | tuple) or len(item) != 2:  # (across and down)
        raise DamagedError("a zone isn't two numbers")
    across, down = (int(part) if isinstance(part, str) and part.isdigit() else part
                    for part in item)  # fmt: skip
    return (check.whole(across, "zone", ZONES - 1), check.whole(down, "zone", ZONES - 1))


def _restore(vault: Vault, zone: Zone, kept: object, *, old: bool) -> None:
    """Put ``kept``, one zone's form, into ``vault``, if it adds up.

    A zone kept before 0.13 (``old``) holds the traps zones did then, unless none is dealt
    yet: then it's dealt as a new one.
    """
    if not isinstance(kept, Mapping):
        raise DamagedError("a zone isn't a table")
    state = vault.zones[zone]
    most = ZONE_LIVES[vault.mode]
    lives = kept.get("lives")
    if most is None:
        if lives is not None:
            raise DamagedError("a zone has lives in Zen")
    else:
        # (a heart gives a life past the first: checked against the hearts used, with the hoard)
        state.lives = check.whole(lives, "lives", most + MOST_CHARMS)
        if state.lives == 0:
            raise DamagedError("a zone has no lives left")
    holds = OLD_ZONE_TRAPS if old else kept.get("traps")
    state.traps = check.whole(holds, "traps", OLD_ZONE_TRAPS)
    if state.traps not in {ZONE_TRAPS, OLD_ZONE_TRAPS}:
        raise DamagedError("a zone holds no number of traps one ever did")
    state.to_deal = check.whole(kept.get("to_deal"), "to_deal", state.traps)
    cleared = kept.get("cleared")
    if not isinstance(cleared, bool):
        raise DamagedError("cleared isn't true or false")
    state.cleared = cleared
    stones = _unpack(kept.get("stones"))
    traps = set()
    for code, cell in zip(stones, vault.zone_cells(zone), strict=True):
        if code in {Stone.TRAP, Stone.SEALED_TRAP, Stone.LOCKED_TRAP}:
            traps.add(cell)
        if code == Stone.LOCKED_TRAP:
            vault.locked.add(cell)
        elif code == Stone.DISSIPATED:
            vault.dissipated.add(cell)
        if code in {Stone.SEALED, Stone.SEALED_TRAP, Stone.LOCKED_TRAP}:
            vault.seals.add(cell)
    vault.traps = vault.traps | traps
    if len(traps) + state.to_deal != state.traps:
        raise DamagedError("a zone's traps don't add up")
    if old and not traps:
        state.traps = state.to_deal = ZONE_TRAPS
    charged = any(code in {Stone.CHARGED, Stone.SEALED} for code in stones)
    if cleared and (state.to_deal or charged):
        raise DamagedError("a zone said to be cleared isn't")


def _unpack(text: object) -> bytes:
    """Return a zone's stones from their text, a byte each, every one a :class:`Stone`."""
    if not isinstance(text, str) or len(text) > LONGEST_STONES:
        raise DamagedError("a zone's stones aren't text of a zone's size")
    try:
        packed = base64.b64decode(text, validate=True)
        unpacking = zlib.decompressobj()
        stones = unpacking.decompress(packed, STONES + 1)  # (no further than a zone's worth)
    except (binascii.Error, zlib.error) as error:
        raise DamagedError(f"a zone's stones can't be read ({error})") from error
    if len(stones) != STONES or unpacking.unconsumed_tail:
        raise DamagedError("a zone's stones aren't a zone's worth")
    if max(stones) > max(Stone):
        raise DamagedError("a stone is none of the kinds")
    return stones
