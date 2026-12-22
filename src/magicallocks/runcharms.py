"""The charms a run of The Hourglass carries, one from each sector cleared (no toolkit).

They come in turn (:data:`CHARMS`), and are used by one touch on their button, or a number
key, as a vault's are:

* **Ward**: raised, it soaks up the next trap: no life lost. One is raised at a time.
* **Scrying stone**: held up, the next stone touched finds a trap in its sector.
* **Dowsing rod**: it seals a trap the numbers prove, nearest the last stone touched
  (:mod:`magicallocks.dowsing`); with none to find, it's kept.
* **Hourglass**: :data:`GLASS_SECONDS` more.

There are no hearts: a run's lives come from its upgrades. :class:`Pouch` is what's carried;
:class:`RunCharms` is the part of the run that uses it.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from arcadekit.core import STEPS_A_SECOND, Phase

from magicallocks.dowsing import nearest_trap
from magicallocks.lock import Cell, Lock, News

GLASS_SECONDS = 10  # an hourglass's sand


class Charm(Enum):
    """A run's charms."""

    WARD = "ward"
    SCRY = "scry"
    DOWSE = "dowse"
    GLASS = "glass"


CHARMS = tuple(Charm)
"""The charms, in the turn they're given."""


class Moment(Enum):
    """What just happened in a run."""

    CLEARED = "cleared"  # a sector
    TRAP = "trap"  # a trap went off, and took a life
    TOLL = "toll"  # a trap went off, and took sand
    LOW = "low"  # the sand's running out
    LAST = "last"  # it ran out, and the last grains turned back
    SOAKED = "soaked"  # a ward took a trap
    FOUND = "found"  # a charm found a trap
    NOTHING = "nothing"  # a charm had nothing to find, and is kept
    POURED = "poured"  # an hourglass turned


@dataclass(frozen=True)
class RunNews(News):
    """What just happened: its moment, the seconds turned back or taken, and a charm given."""

    moment: Moment = Moment.CLEARED
    seconds: int = 0
    charm: Charm | None = None


class Pouch:
    """The charms carried, a ward raised and a scrying stone held up."""

    def __init__(self) -> None:
        """Start with none."""
        self.held = dict.fromkeys(CHARMS, 0)
        self.given = 0
        self.warded = False
        self.scrying = False

    def give(self) -> Charm:
        """Give the next charm in turn; return it."""
        charm = CHARMS[self.given % len(CHARMS)]
        self.given += 1
        self.held[charm] += 1
        return charm

    def ready(self, charm: Charm) -> bool:
        """Return whether ``charm`` can be used (a second ward can't be raised)."""
        return self.held[charm] > 0 and not (charm is Charm.WARD and self.warded)


class RunCharms(Lock):
    """A run's charms, used."""

    if TYPE_CHECKING:  # (the run's own, set by it)
        pouch: Pouch
        locked: set[Cell]
        touched: Cell
        sand: int

        def _say(
            self, where: Cell, moment: Moment, seconds: int = 0, charm: Charm | None = None
        ) -> None: ...

    def use(self, charm: Charm) -> bool:
        """Use ``charm``, if there's one ready; return whether it was used, or held up."""
        pouch = self.pouch
        if self.phase is not Phase.PLAYING or not pouch.ready(charm):
            return False
        if charm is Charm.SCRY:  # (spent once it finds something)
            pouch.scrying = not pouch.scrying
            return pouch.scrying
        if charm is Charm.DOWSE and not self._dowse():
            return False
        pouch.held[charm] -= 1
        if charm is Charm.WARD:
            pouch.warded = True
        elif charm is Charm.GLASS:
            self.sand += GLASS_SECONDS * STEPS_A_SECOND
            self._say(self.touched, Moment.POURED, GLASS_SECONDS)
        return True

    def find(self, cell: Cell) -> None:
        """Show the trap ``cell`` and seal it for good."""
        self.locked.add(cell)
        self.seals.add(cell)

    def hidden_in(self, cell: Cell) -> list[Cell]:
        """Return the traps of ``cell``'s sector not shown yet, those not sealed first."""
        stones = self.sectors.cells(self.sectors.of(cell))
        hidden = [stone for stone in stones if stone in self.traps and not self.revealed(stone)]
        return sorted(hidden, key=lambda stone: (stone in self.seals, stone))

    def _dowse(self) -> bool:
        cells = self.sectors.cells(self.sectors.of(self.touched))
        trap = nearest_trap(self, cells, self.touched)
        if trap is None:
            self._say(self.touched, Moment.NOTHING)
            return False
        self.find(trap)
        self._say(trap, Moment.FOUND)
        return True

    def _scry(self, cell: Cell) -> None:
        """Find a trap in ``cell``'s sector with the scrying stone held up.

        A sector not dealt yet, or with none left to find, keeps the stone, put down.
        """
        self.pouch.scrying = False
        hidden = self.hidden_in(cell)
        if not hidden:
            self._say(cell, Moment.NOTHING)
            return
        unsealed = [stone for stone in hidden if stone not in self.seals]
        self.pouch.held[Charm.SCRY] -= 1
        trap = self.random.choice(unsealed or hidden)
        self.find(trap)
        self._say(trap, Moment.FOUND)
