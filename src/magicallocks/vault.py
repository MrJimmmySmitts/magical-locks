"""The Vault of the Ancients: a lock of locks, opened a zone at a time (no toolkit).

The vault is :attr:`~magicallocks.lock.Size.ANCIENTS`, a face of 576 by 576 stones
in :data:`ZONES` by :data:`ZONES` **zones**, each :data:`ZONE` stones a side and
in sectors of 16 as the big locks are. The rules are a lock's, with three changes:

* **Walls.** A zone is a chamber of its own: a stone's number counts only the
  traps in its zone, and a quiet patch spreads no further than its walls. So each
  zone is dealt as a lock of its own, on the first touch in it (a fraction of a
  second, where dealing the whole vault at once would take minutes), and never
  needs a guess.
* **The zones are uncovered as they're cleared.** Only the middle zone is open at
  first; clearing every sector of a zone opens the zones beside it (above, below,
  left and right). A covered zone takes no touch.
* **Lives are a zone's.** Each zone has its own (:data:`ZONE_LIVES`, by the mode).
  A trap going off costs one, and the zone resets as a lock does: its solved
  sectors stay, and its other traps are dealt afresh on the next touch there. The
  last life spent, the zone is lost: every sector solved in it is charged again,
  and it starts again from nothing, with its lives back. The rest of the vault is
  untouched, and a cleared zone stays cleared. The vault never stays shut: it's
  opened by clearing every zone.

It's played over many sessions, so it's handed to ``keep`` as it changes
(:mod:`magicallocks.vaultform` says how it's written): at most once every
:data:`KEEP_STEPS` while something changes, every :data:`CLOCK_STEPS` while it's
played anyway (so its clock loses no more than that when the game is closed), and
at once when a zone is cleared or lost, or the vault opens. The clock starts at
any touch, so a vault brought back from where it was kept carries on timing where
it left off.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterator
from dataclasses import dataclass
from enum import Enum

from arcadekit.core import STEPS_A_SECOND

from magicallocks.finds import Find, Kind, lay_out
from magicallocks.hoard import Hoard
from magicallocks.lock import NEWS_STEPS, Cell, Closed, Lock, News, Size
from magicallocks.modes import Mode
from magicallocks.sectors import Sector
from magicallocks.setting import set_traps
from magicallocks.vaultmap import START, ZONE, ZONES, Zone, beside, zone_sectors

__all__ = ["START", "ZONE", "ZONES", "Zone"]  # (the ground's, from :mod:`magicallocks.vaultmap`)

ZONE_TRAPS = 820
"""The traps in each zone: about one stone in five, as in the archive."""
ZONE_LIVES = {Mode.STANDARD: 3, Mode.ZEN: None, Mode.HARDCORE: 1}
"""Each zone's lives, by the mode (``None``: they never run out)."""
KEEP_STEPS = STEPS_A_SECOND
"""The least time between keeping the vault, while it changes: a second."""
CLOCK_STEPS = 5 * STEPS_A_SECOND
"""The most time between keeping it while it's played, changed or not (for its clock)."""


class Event(Enum):
    """Something a charm did, said for a moment."""

    SOAKED = "soaked"  # a ward soaked up a trap
    SCRIED = "scried"  # a sector's traps were shown
    UNDEALT = "undealt"  # a scrying stone touched a zone not dealt yet
    WARDED = "warded"  # a ward was raised
    MENDED = "mended"  # a heart gave a life


@dataclass(frozen=True)
class ZoneNews(News):
    """What just happened in a zone: a sector or the zone cleared, or a trap.

    ``sectors_left`` counts the zone's sectors; ``zones_left`` is set when the
    zone is cleared, ``lost`` when a trap took its last life, ``found`` when a
    sector solved held something, and ``event`` when a charm did something.
    """

    zones_left: int | None = None
    lost: bool = False
    found: Find | None = None
    event: Event | None = None


@dataclass
class ZoneState:
    """How one zone stands: its lives left, the traps it waits to deal, cleared or not."""

    lives: int | None
    to_deal: int = ZONE_TRAPS
    cleared: bool = False


class Vault(Lock):
    """The Vault of the Ancients, in a :class:`~magicallocks.modes.Mode`.

    ``closed`` says what opens it (``None``: it can be opened); ``keep`` is handed it
    as it changes, to keep it between sessions (``None``: it isn't kept).
    """

    def __init__(
        self,
        seed: int,
        closed: Closed | None = None,
        mode: Mode = Mode.STANDARD,
        keep: Callable[[Vault], None] | None = None,
    ) -> None:
        """Start the vault: every zone quiet, the middle one open."""
        super().__init__(seed, Size.ANCIENTS, closed, mode)
        self.zones = {
            (across, down): ZoneState(ZONE_LIVES[mode])
            for down in range(ZONES)
            for across in range(ZONES)
        }
        self.uncovered: set[Zone] = {START}
        self.here = START  # the zone last touched: its lives and traps show
        self.touched: Cell = (START[0] * ZONE + ZONE // 2, START[1] * ZONE + ZONE // 2)
        self.hoard = Hoard(lay_out(seed))  # what's hidden, found and carried
        self.lives = ZONE_LIVES[mode]  # (the zone last touched: its lives show)
        self._said: tuple[ZoneNews, int] | None = None  # what happened, and when
        self._keep = keep
        self.altered: set[Zone] = set()  # the zones changed since it was last kept
        self._changed = False  # since it was last kept
        self._kept_at = 0  # the step it was last kept at

    # ----- what the UI reads -----

    @property
    def most_lives(self) -> int | None:
        """Return the lives each zone starts with."""
        return ZONE_LIVES[self.mode]

    @property
    def traps_left(self) -> int:
        """Return the traps in the zone last touched, less the seals placed there."""
        return ZONE_TRAPS - sum(1 for cell in self.zone_cells(self.here) if cell in self.seals)

    @property
    def zones_left(self) -> int:
        """Return how many zones aren't cleared yet."""
        return sum(1 for state in self.zones.values() if not state.cleared)

    @property
    def news(self) -> ZoneNews | None:
        """Return, just after a sector or a zone is cleared or a trap goes off, what happened."""
        if self._said is None or self.over:
            return None
        news, when = self._said
        return news if self.ticks - when < NEWS_STEPS else None

    def look(self) -> Hashable:
        """Return all the drawing shows, the zones uncovered among it."""
        hoard = self.hoard
        return (super().look(), len(self.uncovered), len(hoard.found), frozenset(hoard.warded),
                hoard.scrying, tuple(hoard.charms.values()))  # fmt: skip

    def zone_of(self, cell: Cell) -> Zone:
        """Return the zone ``cell`` is in."""
        return cell[0] // ZONE, cell[1] // ZONE

    def is_covered(self, zone: Zone) -> bool:
        """Return whether ``zone`` is still covered: no zone beside it cleared, or sealed."""
        return zone not in self.uncovered or self.hoard.sealed(zone)

    def armed_at(self, cell: Cell) -> bool:
        """Return whether the traps of ``cell``'s zone are dealt."""
        return self.zones[self.zone_of(cell)].to_deal == 0

    def neighbours(self, cell: Cell) -> Iterator[Cell]:
        """Yield the (up to eight) stones around ``cell`` in its zone: walls stop the rest."""
        x, y = cell
        left, top = x // ZONE * ZONE, y // ZONE * ZONE
        for ny in range(max(y - 1, top), min(y + 2, top + ZONE)):
            for nx in range(max(x - 1, left), min(x + 2, left + ZONE)):
                if (nx, ny) != cell:
                    yield nx, ny

    def zone_cells(self, zone: Zone) -> Iterator[Cell]:
        """Yield every stone in ``zone``, row by row."""
        left, top = zone[0] * ZONE, zone[1] * ZONE
        for row in range(top, top + ZONE):
            for column in range(left, left + ZONE):
                yield column, row

    def zone_sectors(self, zone: Zone) -> Iterator[Sector]:
        """Yield the sectors of ``zone``."""
        return zone_sectors(zone)

    # ----- input and the rules -----

    def pointed(self, x: float, y: float, *, alt: bool) -> None:
        """Play the stone touched as a lock does, unless its zone is covered."""
        cell = (int(x), int(y))
        if not (0 <= cell[0] < self.size.columns and 0 <= cell[1] < self.size.rows):
            return
        zone = self.zone_of(cell)
        if self.is_covered(zone):
            return
        self.here = zone
        self.touched = cell
        self.lives = self.zones[zone].lives
        if self.hoard.scrying and self.closed is None and not self.over:
            self._scry(cell)
            return
        if self.closed is None:
            self.start()  # (any touch: a vault brought back has its zones dealt already)
        before = self.look()
        super().pointed(x, y, alt=alt)
        if self.look() != before:
            self._changed = True
            self.altered.add(zone)
        if self.over:
            self.kept()

    def update(self) -> None:
        """Keep the vault, if it's changed and was last kept long enough ago."""
        since = self.ticks - self._kept_at
        if (self._changed and since >= KEEP_STEPS) or since >= CLOCK_STEPS:
            self.kept()

    def forget(self) -> None:
        """Stop handing the vault to ``keep``: it's been abandoned."""
        self._keep = None

    def kept(self) -> None:
        """Hand the vault to ``keep`` now (if there's one), as it stands."""
        self._changed = False
        self._kept_at = self.ticks
        if self._keep is not None:
            self._keep(self)
        self.altered.clear()

    def _deal(self, first: Cell) -> None:
        """Deal the traps ``first``'s zone waits for, as a lock of its own round what's known."""
        zone = self.zone_of(first)
        state = self.zones[zone]
        left, top = zone[0] * ZONE, zone[1] * ZONE
        cells = list(self.zone_cells(zone))
        known_open = [(x - left, y - top) for x, y in cells if (x, y) in self.dissipated]
        known_traps = [(x - left, y - top) for x, y in cells if (x, y) in self.traps]
        local = (first[0] - left, first[1] - top)
        new = set_traps(self.random, ZONE, ZONE, state.to_deal, local, known_open, known_traps)
        self.traps = self.traps | {(x + left, y + top) for x, y in new}
        self.to_deal -= state.to_deal
        state.to_deal = 0
        self.start()

    def _cleared(self, cell: Cell) -> None:
        """Solve ``cell``'s sector if it was its last stone to clear, and its zone with it."""
        sector = self.sectors.of(cell)
        if sector in self.solved:
            return
        stones = list(self.sectors.cells(sector))
        if not all(stone in self.dissipated or stone in self.traps for stone in stones):
            return
        self.solved.add(sector)
        self.seals |= {stone for stone in stones if stone in self.traps}
        zone = self.zone_of(cell)
        state = self.zones[zone]
        found = self.hoard.find(sector)
        if found is not None:
            self._keep_soon()
        left = sum(1 for each in self.zone_sectors(zone) if each not in self.solved)
        if left:
            self._say(ZoneNews(cell, False, left, state.lives, found=found))
            return
        state.cleared = True
        self.uncovered.update(beside(zone))
        self._say(ZoneNews(cell, False, 0, state.lives, zones_left=self.zones_left, found=found))

    def _spring(self, cell: Cell) -> None:
        """A trap went off: its zone loses a life and resets, or with none left, is lost."""
        zone = self.zone_of(cell)
        state = self.zones[zone]
        if self.hoard.soak(zone):  # (a ward raised there: the trap is only shown)
            self.seals.add(cell)
            left = sum(1 for each in self.zone_sectors(zone) if each not in self.solved)
            self._say(ZoneNews(cell, True, left, state.lives, event=Event.SOAKED))
            return
        if state.lives is not None:
            state.lives -= 1
        lost = state.lives == 0
        if lost:
            state.lives = ZONE_LIVES[self.mode]
        kept = set() if lost else set(self.zone_sectors(zone)) & self.solved
        self._recharge(zone, kept)
        self.lives = state.lives
        left = sum(1 for each in self.zone_sectors(zone) if each not in self.solved)
        self._say(ZoneNews(cell, True, left, state.lives, lost=lost))

    def _recharge(self, zone: Zone, kept: set[Sector]) -> None:
        """Charge ``zone``'s stones outside the ``kept`` sectors; their traps wait to be dealt."""
        state = self.zones[zone]
        traps = set(self.traps)
        for cell in self.zone_cells(zone):
            if self.sectors.of(cell) in kept:
                continue
            self.dissipated.discard(cell)
            self.seals.discard(cell)
            if cell in traps:
                traps.discard(cell)
                state.to_deal += 1
                self.to_deal += 1
        self.solved -= set(self.zone_sectors(zone)) - kept
        self.traps = frozenset(traps)
        self.score = len(self.dissipated)

    def _say(self, news: ZoneNews) -> None:
        self._said = (news, self.ticks)
        if news.zones_left is not None or news.lost:  # (a zone cleared or lost: keep it now)
            self._keep_soon()

    def _keep_soon(self) -> None:
        """Have the vault kept at the next step."""
        self._changed = True
        self._kept_at = -KEEP_STEPS

    # ----- the charms -----

    def raise_ward(self) -> bool:
        """Raise a ward in the zone last touched; return whether one was raised."""
        if not self._can_use() or not self.hoard.raise_ward(self.here):
            return False
        self._used(Event.WARDED)
        return True

    def hold_scrying(self) -> bool:
        """Hold up a scrying stone (or put it down); return whether it's held up now."""
        hoard = self.hoard
        hoard.scrying = not hoard.scrying and self._can_use() and hoard.charms[Kind.SCRY] > 0
        return hoard.scrying

    def mend(self) -> bool:
        """Give the zone last touched a life from a heart; return whether it was given."""
        state = self.zones[self.here]
        if not self._can_use() or state.lives is None or not self.hoard.spend(Kind.HEART):
            return False
        state.lives += 1
        self.lives = state.lives
        self._used(Event.MENDED)
        return True

    def _can_use(self) -> bool:
        return self.closed is None and not self.over

    def _scry(self, cell: Cell) -> None:
        """Show the traps of ``cell``'s sector, with the scrying stone held up."""
        zone = self.zone_of(cell)
        state = self.zones[zone]
        left = sum(1 for each in self.zone_sectors(zone) if each not in self.solved)
        if not self.armed_at(cell):
            self._say(ZoneNews(cell, False, left, state.lives, event=Event.UNDEALT))
            return
        self.hoard.scrying = False
        self.hoard.spend(Kind.SCRY)
        self.seals |= {stone for stone in self.sectors.cells(self.sectors.of(cell))
                       if stone in self.traps}  # fmt: skip
        self.altered.add(zone)
        self._changed = True
        self._say(ZoneNews(cell, False, left, state.lives, event=Event.SCRIED))

    def _used(self, event: Event) -> None:
        """Note a charm used in the zone last touched."""
        state = self.zones[self.here]
        left = sum(1 for each in self.zone_sectors(self.here) if each not in self.solved)
        self.altered.add(self.here)
        self._keep_soon()
        self._say(ZoneNews(self.touched, False, left, state.lives, event=event))
