"""What's hidden in the Vault of the Ancients, and where: its finds and sealed zones (no toolkit).

A vault's seed lays out the same finds every time (:func:`lay_out`), so they're
never kept, only which have been found. Each hides in a sector and is found when
that sector is solved (never under a trap, and a zone reset can't give it twice):

* **Charms**, in turn, in the rest: a **ward** (raised in
  a zone, it soaks up the next trap there), a **scrying stone** (it shows the traps
  of a sector), a **heart** (a life more for a zone), a **dowsing rod** (it seals a
  trap the numbers shown prove: :mod:`magicallocks.dowsing`). A vault laid out
  before the dowsing rod (:attr:`Layout.version` 1) deals the first three, as it did.
  Since 0.13 every sector pays charms (:mod:`magicallocks.hoard`), so these are no longer
  found: they stay laid out to check the charms an older vault says it found there.
* **Keys**: :data:`SEALED` zones stay covered, even beside a cleared zone, until
  their key is found. Each key hides in a zone that can be reached without opening
  any sealed zone (never the middle one), so no key is ever behind another's door,
  and the zones that aren't sealed all join up with the middle one.
* **Relics and lore pages** (:mod:`magicallocks.relics`), one of each in the vault,
  kept in the arcanist's collection once found. They're held by **guardians**.

Every zone but the middle one has a **guardian sector**, dealt about a quarter
more traps than a plain one (:data:`GUARDIAN_TRAPS`), and holding one of the
zone's two finds: the relics and lore pages first, then charms. It has two
**altered sectors** too, each marked with a rune (:mod:`magicallocks.runes`):
Cross, Veiled, Far-sight and Timed, in turn across the vault (a rune resting,
:data:`~magicallocks.runes.RESTING`, leaves its sector plain). The middle zone
has no guardian, so the start stays gentle, but it has three runes
(:data:`START_RUNES`): one each of Cross, Veiled and Far-sight, never Timed, so
each way of counting is met before the first zone is cleared and no clock costs
a life there. A vault begun before that (:attr:`Layout.version` 1) has none in
the middle, as it was dealt: its layout is the seed's, never kept, so it's laid
out as it was. The middle's runes are placed by randomness of their own, so the
rest of a vault is laid out the same either way.
"""

from __future__ import annotations

import random
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum

from magicallocks.relics import BY_KEY, RELICS
from magicallocks.runes import RESTING, RUNES, Rune
from magicallocks.vaultmap import SIDE, START, ZONES, Sector, Zone, beside, every_zone

SEALED = 6
"""How many zones are sealed, each opened by a key."""
FINDS_A_ZONE = 2
"""The sectors with something in them, in each zone (one of them its guardian)."""
ALTERED_A_ZONE = 2
"""The sectors with a rune on them, in each zone but the middle one."""
START_RUNES = (Rune.CROSS, Rune.VEILED, Rune.FAR)
"""The runes in the middle zone (a layout of version 2 on): no clock at the start."""
LAYOUT = 2
"""The layout new vaults are dealt (1: no runes in the middle zone)."""
GUARDIAN_TRAPS = 58
"""The traps in a guardian sector (a plain one has about 45). Before 0.13 it was 38, when a
plain one had about 52: a guardian was the easy one."""
SALT = 7919  # (so the finds' randomness isn't the traps')


class Kind(Enum):
    """What a find is."""

    WARD = "ward"
    SCRY = "scry"
    HEART = "heart"
    DOWSE = "dowse"
    KEY = "key"
    RELIC = "relic"


CHARMS = (Kind.WARD, Kind.SCRY, Kind.HEART, Kind.DOWSE)
"""The charms, carried until used."""
CHARMS_OF = {1: CHARMS[:3], 2: CHARMS}
"""The charms dealt in turn in a layout of each version (1: before the dowsing rod)."""


@dataclass(frozen=True)
class Find:
    """One find: a charm, a key (to the zone ``opens``), or a relic (``relic``, its key)."""

    kind: Kind
    opens: Zone | None = None
    relic: str = ""

    @property
    def name(self) -> str:
        """Return what it's called when it's found."""
        if self.kind is Kind.RELIC:
            return BY_KEY[self.relic].name
        return {
            Kind.WARD: "a ward",
            Kind.SCRY: "a scrying stone",
            Kind.HEART: "a heart",
            Kind.DOWSE: "a dowsing rod",
            Kind.KEY: "a key to a locked zone",
        }[self.kind]


@dataclass(frozen=True)
class Layout:
    """Where a vault's finds are (by sector), its sealed zones, guardians and runes."""

    finds: Mapping[Sector, Find]
    sealed: frozenset[Zone]
    guardians: frozenset[Sector] = frozenset()
    runes: Mapping[Sector, Rune] = field(default_factory=dict)
    version: int = LAYOUT  # (1: no runes in the middle zone, nor dowsing rods)

    @property
    def charms(self) -> tuple[Kind, ...]:
        """Return the charms found and earned in turn in this layout, before 0.13."""
        return CHARMS_OF[self.version]

    def special(self, sector: Sector) -> bool:
        """Return whether ``sector`` is a guardian or has a rune (it pays more charms)."""
        return sector in self.guardians or sector in self.runes


def lay_out(seed: int, version: int = LAYOUT) -> Layout:
    """Return the finds, sealed zones, guardians and runes of the vault dealt from ``seed``.

    ``version`` is the layout's: 1 has no runes in the middle zone and no dowsing
    rods (vaults begun before they were added are laid out as they were).
    """
    chance = random.Random(seed * SALT + 1)  # noqa: S311 - a game's, not a secret  # nosec B311
    sealed = _sealed(chance)
    guardians: list[Sector] = []
    plain: list[Sector] = []  # the other sectors with a find
    altered: list[Sector] = []
    for zone in every_zone():
        if zone == START:  # (the start stays gentle: its finds, nothing else)
            ats = chance.sample(range(SIDE * SIDE), FINDS_A_ZONE)
            plain += [_sector(zone, at) for at in ats]
            continue
        ats = chance.sample(range(SIDE * SIDE), FINDS_A_ZONE + ALTERED_A_ZONE)
        guardians.append(_sector(zone, ats[0]))  # (a guardian holds one of the finds)
        altered += [_sector(zone, at) for at in ats[1 : 1 + ALTERED_A_ZONE]]
        plain += [_sector(zone, at) for at in ats[1 + ALTERED_A_ZONE :]]
    chance.shuffle(guardians)
    chance.shuffle(plain)
    turns = [RUNES[turn % len(RUNES)] for turn in range(len(altered))]  # (as many of each)
    chance.shuffle(turns)
    runes = dict(zip(altered, turns, strict=True))
    if version >= 2:  # (by randomness of their own: the rest is laid out as before)
        runes |= _start_runes(seed, set(plain))
    runes = {sector: rune for sector, rune in runes.items() if rune not in RESTING}
    finds: dict[Sector, Find] = {}
    reachable = [s for s in plain if _zone(s) not in sealed and _zone(s) != START]
    for zone, sector in zip(sorted(sealed), reachable, strict=False):
        finds[sector] = Find(Kind.KEY, opens=zone)
    for relic, sector in zip(RELICS, guardians, strict=False):
        finds[sector] = Find(Kind.RELIC, relic=relic.key)
    rest = [sector for sector in guardians + plain if sector not in finds]
    charms = CHARMS_OF[version]
    for turn, sector in enumerate(rest):
        finds[sector] = Find(charms[turn % len(charms)])
    return Layout(finds, sealed, frozenset(guardians), runes, version)


def _start_runes(seed: int, finds: set[Sector]) -> dict[Sector, Rune]:
    """Return the middle zone's runes: :data:`START_RUNES`, in sectors without a find."""
    chance = random.Random(seed * SALT + 2)  # noqa: S311 - a game's, not a secret  # nosec B311
    free = [s for s in (_sector(START, at) for at in range(SIDE * SIDE)) if s not in finds]
    return dict(zip(chance.sample(free, len(START_RUNES)), START_RUNES, strict=True))


def _zone(sector: Sector) -> Zone:
    """Return the zone ``sector`` is in."""
    return sector[0] // SIDE, sector[1] // SIDE


def _sector(zone: Zone, at: int) -> Sector:
    """Return the sector at ``at`` (0 to 15, row by row) in ``zone``."""
    return zone[0] * SIDE + at % SIDE, zone[1] * SIDE + at // SIDE


def _sealed(chance: random.Random) -> frozenset[Zone]:
    """Return :data:`SEALED` zones two or more from the middle, leaving the rest joined up."""
    far = [zone for zone in every_zone() if max(abs(zone[0] - START[0]),
                                                abs(zone[1] - START[1])) >= 2]  # fmt: skip
    while True:
        sealed = frozenset(chance.sample(far, SEALED))
        if len(_reached(sealed)) == ZONES * ZONES - SEALED:
            return sealed


def _reached(sealed: frozenset[Zone]) -> set[Zone]:
    """Return the zones reached from the middle without passing through a sealed one."""
    reached = {START}
    waiting = [START]
    while waiting:
        for near in beside(waiting.pop()):
            if near not in reached and near not in sealed:
                reached.add(near)
                waiting.append(near)
    return reached
