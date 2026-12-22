"""What the arcanist has found in a Vault of the Ancients, and the charms in hand (no toolkit).

A :class:`Hoard` holds a vault's :class:`~magicallocks.finds.Layout` and what's
come of it: the sectors whose finds are found (never found again, even after
their zone is lost), the charms carried, the zones with a ward raised, and
whether a scrying stone waits for a stone to be touched. The keys found open
their sealed zones, and the relics found go to the arcanist's collection.

Every sector solved **pays charms**, once (a zone lost and solved again gives nothing
more): :data:`SECTOR_PAYS`, or :data:`SPECIAL_PAYS` for a guardian or one with a rune.
They come in turn: a ward, a scrying stone, a heart, a dowsing rod. Hearts are paid
only in Standard: Hardcore is one life, and Zen has none to add to.

A charm is the arcanist's until it's used; using one is their choice:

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

SECTOR_PAYS = 1
"""The charms a plain sector pays, solved."""
SPECIAL_PAYS = 3
"""The charms a guardian, or a sector with a rune, pays."""


def _in_turn(count: int, turns: tuple[Kind, ...], kind: Kind) -> int:
    """Return how many of ``count`` charms, dealt in ``turns``, are of ``kind``."""
    if kind not in turns:
        return 0
    return count // len(turns) + (1 if turns.index(kind) < count % len(turns) else 0)


class Hoard:
    """The finds of one vault, and what's been found and used."""

    def __init__(self, layout: Layout, *, hearts: bool = True) -> None:
        """Start with nothing found; ``hearts``: they're among the charms sectors pay."""
        self.layout = layout
        self.found: set[Sector] = set()
        self.charms = dict.fromkeys(CHARMS, 0)
        self.warded: set[Zone] = set()
        self.scrying = False  # a scrying stone held up, waiting for a stone
        self.earned = 0  # charms earned by beating clocks, before 0.13
        self.turns = CHARMS if hearts else tuple(k for k in CHARMS if k is not Kind.HEART)
        self.paid: set[Sector] = set()  # the sectors that have paid their charms
        self.given = 0  # the charms they paid

    def pay(self, sector: Sector) -> tuple[Kind, ...]:
        """Give the charms ``sector`` pays now it's solved (none if it has paid before)."""
        if sector in self.paid:
            return ()
        self.paid.add(sector)
        turns = self.turns
        given = tuple(
            turns[(self.given + turn) % len(turns)] for turn in range(self.worth(sector))
        )
        self.given += len(given)
        for kind in given:
            self.charms[kind] += 1
        return given

    def worth(self, sector: Sector) -> int:
        """Return how many charms solving ``sector`` pays."""
        return SPECIAL_PAYS if self.layout.special(sector) else SECTOR_PAYS

    def had(self, kind: Kind) -> int:
        """Return how many charms of ``kind`` the arcanist has had, used or not."""
        finds = self.layout.finds
        found = sum(1 for sector in self.found if finds[sector].kind is kind)
        earned = _in_turn(self.earned, self.layout.charms, kind)
        return found + earned + _in_turn(self.given, self.turns, kind)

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
        """Find the key or relic ``sector`` hides, if there's one not found; return it."""
        found = self.layout.finds.get(sector)
        if found is None or found.kind in CHARMS or sector in self.found:
            return None
        self.found.add(sector)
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
