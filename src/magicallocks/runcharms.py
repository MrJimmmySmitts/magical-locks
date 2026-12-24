"""What a sector cleared in The Hourglass gives: a charm to carry, or a bonus at once (no toolkit).

They come in turn (:data:`GIFTS`). A charm is kept for when it's needed, and used by one
press of its button, or a number key:

* **Scrying stone**: finds a trap somewhere in an open sector.
* **Tuning fork**: finds a trap along an open edge: beside a stone already dissipated.
* **Stopwatch**: the sand stands still for :data:`WATCH_SECONDS` seconds.

The two that find look in the sector last touched, or if there's nothing left there, in the
nearest open one with something; with none anywhere, they're kept. A bonus (more sand, or a
lost life back) isn't worth keeping for later, so it's added there and then. With no life
lost, it's :data:`BONUS_XP` XP instead: lives never pile up. :class:`Pouch` is what's
carried, :data:`RUN_CHARMS` what each does, and :class:`RunCharms` the part of the run that
uses them, the tutorial's as well (:mod:`magicallocks.runlesson`).
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Any

from arcadekit.core import STEPS_A_SECOND, Phase

from magicallocks import charms
from magicallocks.lock import Cell, Lock, News

if TYPE_CHECKING:
    from magicallocks.sectors import Sector

WATCH_SECONDS = 12  # a stopwatch's: the sand stands still
BONUS_SECONDS = 10  # a bonus of sand
BONUS_XP = 15  # in place of a life, with none lost: about a sector's


class Charm(Enum):
    """A run's charms."""

    SCRY = "scry"
    FORK = "fork"
    WATCH = "watch"


class Bonus(Enum):
    """What's added at once."""

    SAND = "sand"
    LIFE = "life"
    XP = "xp"  # a life's, with none lost


CHARMS = tuple(Charm)
"""The charms, in the order of their buttons."""
Gift = Charm | Bonus
GIFTS: tuple[Gift, ...] = (
    Charm.SCRY, Charm.FORK, Bonus.SAND, Charm.WATCH,
    Charm.SCRY, Charm.FORK, Bonus.LIFE, Charm.WATCH,
)  # fmt: skip
"""What sectors give, in turn, then round again."""


class Moment(Enum):
    """What just happened in a run."""

    CLEARED = "cleared"  # a sector
    TRAP = "trap"  # a trap went off, and took a life
    SPARED = "spared"  # a trap went off, and cost nothing
    LOW = "low"  # the sand's running out
    LAST = "last"  # it ran out, and the last grains turned back
    FOUND = "found"  # a charm found a trap
    NOTHING = "nothing"  # a charm had nothing to find, and is kept
    STOPPED = "stopped"  # a stopwatch stopped the sand


@dataclass(frozen=True)
class RunNews(News):
    """What just happened: its moment, the seconds turned back, and what was given."""

    moment: Moment = Moment.CLEARED
    seconds: int = 0
    gift: Gift | None = None


class Pouch:
    """The charms carried."""

    def __init__(self) -> None:
        """Start with none."""
        self.held = dict.fromkeys(CHARMS, 0)


class RunCharms(Lock):
    """A run's charms, used."""

    if TYPE_CHECKING:  # (the run's own, set by it)
        pouch: Pouch
        locked: set[Cell]
        touched: Cell
        still: int
        dealt: dict[Sector, int]

        def _say(
            self, where: Cell, moment: Moment, seconds: int = 0, gift: Gift | None = None
        ) -> None: ...

    def use(self, charm: Charm) -> bool:
        """Use ``charm``, if one's carried; return whether it was used."""
        if self.phase is not Phase.PLAYING or not self.pouch.held[charm]:
            return False
        if not RUN_CHARMS[charm].use(self):
            self._say(self.touched, Moment.NOTHING)
            return False
        self.pouch.held[charm] -= 1
        return True

    def stop_sand(self, seconds: int) -> None:
        """Have the sand stand still for ``seconds`` more, and say so."""
        self.still += seconds * STEPS_A_SECOND
        self._say(self.touched, Moment.STOPPED, seconds)

    def found(self, trap: Cell) -> None:
        """Show ``trap``, sealed for good, and say so."""
        self.find(trap)
        self._say(trap, Moment.FOUND)

    def find(self, cell: Cell) -> None:
        """Show the trap ``cell`` and seal it for good."""
        self.locked.add(cell)
        self.seals.add(cell)

    def hidden_in(self, cell: Cell) -> list[Cell]:
        """Return the traps of ``cell``'s sector not shown yet, those not sealed first."""
        stones = self.sectors.cells(self.sectors.of(cell))
        hidden = [stone for stone in stones if stone in self.traps and not self.revealed(stone)]
        return sorted(hidden, key=lambda stone: (stone in self.seals, stone))

    def open_traps(self) -> Iterator[list[Cell]]:
        """Yield each open sector's traps to find, the nearest the last stone touched first.

        Those the player hasn't sealed, or if there are none, those they have.
        """
        x, y = self.sectors.of(self.touched)
        near = sorted(self.dealt, key=lambda at: (abs(at[0] - x) + abs(at[1] - y), at))
        for sector in near:
            left, top, _width, _height = self.sectors.box(sector)
            hidden = self.hidden_in((left, top))
            if hidden:
                yield [stone for stone in hidden if stone not in self.seals] or hidden

    def to_find(self) -> list[Cell]:
        """Return the traps a scrying stone could find: the nearest open sector's with any."""
        return next(self.open_traps(), [])


class Fork(charms.Charm[RunCharms]):
    """A tuning fork: finds a trap beside a dissipated stone, the nearest."""

    def ready(self, by: RunCharms) -> bool:
        """Return whether there's one."""
        return self._nearest(by) is not None

    def land(self, by: RunCharms) -> None:
        """Find it."""
        trap = self._nearest(by)
        if trap is not None:
            by.found(trap)

    @staticmethod
    def _nearest(by: RunCharms) -> Cell | None:
        x, y = by.touched
        for hidden in by.open_traps():
            edge = [
                stone for stone in hidden
                if any(n in by.dissipated for n in by.neighbours(stone))
            ]  # fmt: skip
            if edge:
                return min(edge, key=lambda at: ((at[0] - x) ** 2 + (at[1] - y) ** 2, at))
        return None


class Watch(charms.Charm[RunCharms]):
    """A stopwatch: the sand stands still."""

    def land(self, by: RunCharms) -> None:
        """Stop it."""
        by.stop_sand(WATCH_SECONDS)


RUN_CHARMS: Mapping[Charm, charms.Charm[Any]] = {
    Charm.SCRY: charms.Scry(
        key=Charm.SCRY.value,
        name="Scrying stone",
        short="Scry",
        tip="Finds a trap in an open sector",
    ),
    Charm.FORK: Fork(
        key=Charm.FORK.value, name="Tuning fork", tip="Finds a trap along an open edge"
    ),
    Charm.WATCH: Watch(
        key=Charm.WATCH.value,
        name="Stopwatch",
        tip=f"Stops the sand for {WATCH_SECONDS} seconds",
    ),
}
"""What each of a run's charms does."""
