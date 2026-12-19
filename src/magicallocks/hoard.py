"""What the arcanist has found in a Vault of the Ancients, and the charms in hand (no toolkit).

A :class:`Hoard` holds a vault's :class:`~magicallocks.finds.Layout` and what's
come of it: the sectors whose finds are found (never found again, even after
their zone is lost), the charms carried, the zones with a ward raised, and
whether a scrying stone waits for a stone to be touched. The keys found open
their sealed zones, and the relics found go to the arcanist's collection.

A charm found is the arcanist's until it's used; using one is their choice:

* **Ward**: raised in a zone, it soaks up the next trap there (no life lost, no
  reset) and is gone. A zone holds one raised ward at a time.
* **Scrying stone**: held up, the next stone touched in a dealt zone finds one trap
  in its sector, at random.

A trap a charm finds (the scrying stone's, a dowsing rod's, the one a ward soaks
up) is sealed for good, shown as a solved sector's traps are: its seal can't be
taken off, and a life lost keeps it (losing the zone doesn't).
* **Heart**: a life more for a zone, even past what it started with. Zen's zones
  have no lives, so there a heart can't be used (it's kept, unused).
"""

from __future__ import annotations

from magicallocks.finds import CHARMS, Find, Kind, Layout
from magicallocks.vaultmap import Sector, Zone


class Hoard:
    """The finds of one vault, and what's been found and used."""

    def __init__(self, layout: Layout) -> None:
        """Start with nothing found."""
        self.layout = layout
        self.found: set[Sector] = set()
        self.charms = dict.fromkeys(CHARMS, 0)
        self.warded: set[Zone] = set()
        self.scrying = False  # a scrying stone held up, waiting for a stone
        self.earned = 0  # charms earned by beating timed sectors' clocks

    def earn(self) -> Find:
        """Earn a charm for beating a clock (a ward, a scrying stone, ..., in turn)."""
        charms = self.layout.charms
        kind = charms[self.earned % len(charms)]
        self.earned += 1
        self.charms[kind] += 1
        return Find(kind)

    def earned_of(self, kind: Kind) -> int:
        """Return how many charms of ``kind`` beating clocks has earned."""
        charms = self.layout.charms
        if kind not in charms:
            return 0
        turn = charms.index(kind)
        return self.earned // len(charms) + (1 if turn < self.earned % len(charms) else 0)

    @property
    def keys(self) -> frozenset[Zone]:
        """Return the sealed zones whose keys are found."""
        finds = self.layout.finds
        return frozenset(
            find.opens for sector in self.found
            if (find := finds[sector]).kind is Kind.KEY and find.opens is not None
        )  # fmt: skip

    @property
    def relics(self) -> frozenset[str]:
        """Return the keys of the relics and lore pages found."""
        finds = self.layout.finds
        return frozenset(
            find.relic for sector in self.found if (find := finds[sector]).kind is Kind.RELIC
        )

    def sealed(self, zone: Zone) -> bool:
        """Return whether ``zone`` is sealed, its key not yet found."""
        return zone in self.layout.sealed and zone not in self.keys

    def find(self, sector: Sector) -> Find | None:
        """Find what ``sector`` hides, if anything not found before; return it."""
        found = self.layout.finds.get(sector)
        if found is None or sector in self.found:
            return None
        self.found.add(sector)
        if found.kind in self.charms:
            self.charms[found.kind] += 1
        return found

    def ready(self, kind: Kind) -> bool:
        """Return whether a charm of ``kind`` can be used (or, a scrying stone, put down)."""
        return self.charms[kind] > 0 or (kind is Kind.SCRY and self.scrying)

    def spend(self, kind: Kind) -> bool:
        """Use a charm of ``kind``, if there's one; return whether there was."""
        if self.charms.get(kind, 0) <= 0:
            return False
        self.charms[kind] -= 1
        return True

    def raise_ward(self, zone: Zone) -> bool:
        """Raise a ward in ``zone``, if there's one to raise and none is raised there."""
        if zone in self.warded or not self.spend(Kind.WARD):
            return False
        self.warded.add(zone)
        return True

    def soak(self, zone: Zone) -> bool:
        """Let ``zone``'s ward soak up a trap, if one is raised there; return whether it did."""
        if zone not in self.warded:
            return False
        self.warded.discard(zone)
        return True
