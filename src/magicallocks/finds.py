"""What's hidden in the Vault of the Ancients, and where: its finds and sealed zones (no toolkit).

A vault's seed lays out the same finds every time (:func:`lay_out`), so they're
never kept, only which have been found. Each hides in a sector and is found when
that sector is solved (never under a trap, and a zone reset can't give it twice):

* **Charms**, about two a zone in all with the rest, in turn: a **ward** (raised in
  a zone, it soaks up the next trap there), a **scrying stone** (it shows the traps
  of a sector), a **heart** (a life more for a zone).
* **Keys**: :data:`SEALED` zones stay covered, even beside a cleared zone, until
  their key is found. Each key hides in a zone that can be reached without opening
  any sealed zone (never the middle one), so no key is ever behind another's door,
  and the zones that aren't sealed all join up with the middle one.
* **Relics and lore pages** (:mod:`magicallocks.relics`), one of each in the vault,
  kept in the arcanist's collection once found.
"""

from __future__ import annotations

import random
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum

from magicallocks.relics import BY_KEY, RELICS
from magicallocks.vaultmap import SIDE, START, ZONES, Sector, Zone, beside, every_zone

SEALED = 6
"""How many zones are sealed, each opened by a key."""
FINDS_A_ZONE = 2
"""The sectors with something in them, in each zone."""
SALT = 7919  # (so the finds' randomness isn't the traps')


class Kind(Enum):
    """What a find is."""

    WARD = "ward"
    SCRY = "scry"
    HEART = "heart"
    KEY = "key"
    RELIC = "relic"


CHARMS = (Kind.WARD, Kind.SCRY, Kind.HEART)
"""The charms, carried until used."""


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
            Kind.KEY: "a key to a sealed zone",
        }[self.kind]


@dataclass(frozen=True)
class Layout:
    """Where a vault's finds are (by sector), and its sealed zones."""

    finds: Mapping[Sector, Find]
    sealed: frozenset[Zone]


def lay_out(seed: int) -> Layout:
    """Return the finds and sealed zones of the vault dealt from ``seed``."""
    chance = random.Random(seed * SALT + 1)  # noqa: S311 - a game's, not a secret  # nosec B311
    sealed = _sealed(chance)
    slots = {zone: chance.sample(range(SIDE * SIDE), FINDS_A_ZONE) for zone in every_zone()}
    places = [(zone, at) for zone, ats in slots.items() for at in ats]
    chance.shuffle(places)
    finds: dict[Sector, Find] = {}
    key_places = [place for place in places if place[0] not in sealed and place[0] != START]
    for zone, place in zip(sorted(sealed), key_places, strict=False):
        finds[_sector(*place)] = Find(Kind.KEY, opens=zone)
    rest = [place for place in places if _sector(*place) not in finds]
    for relic, place in zip(RELICS, rest, strict=False):
        finds[_sector(*place)] = Find(Kind.RELIC, relic=relic.key)
    rest = [place for place in rest if _sector(*place) not in finds]
    for turn, place in enumerate(rest):
        finds[_sector(*place)] = Find(CHARMS[turn % len(CHARMS)])
    return Layout(finds, sealed)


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
