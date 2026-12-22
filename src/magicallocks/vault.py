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
  opened by clearing every zone. The mistake is shown as a lock's is
  (:attr:`~magicallocks.lock.Lock.mistake`), with only that zone's traps.
* **Some sectors are different** (:mod:`magicallocks.finds` lays them out): a
  guardian, with more traps, and runes (:mod:`magicallocks.runes`) that change
  what a number counts, or put a sector on a clock (:mod:`magicallocks.vaultclocks`).
  A zone with runes opens its whole patch on its first touch, so even a first
  stone showing no number needs no guess.

It's played over many sessions, so it's handed to ``keep`` as it changes
(:mod:`magicallocks.vaultform` says how it's written): at most once every
:data:`KEEP_STEPS` while something changes, every :data:`CLOCK_STEPS` while it's
played anyway (so its clock loses no more than that when the game is closed), and
at once when a zone is cleared or lost, or the vault opens. The clock starts at
any touch, so a vault brought back from where it was kept carries on timing where
it left off.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Hashable, Iterator
from dataclasses import dataclass, replace
from typing import Self

from arcadekit.core import STEPS_A_SECOND

from magicallocks.finds import GUARDIAN_TRAPS, LAYOUT, lay_out
from magicallocks.hoard import Hoard
from magicallocks.lock import NEWS_STEPS, Cell, Closed, Size
from magicallocks.modes import Mode
from magicallocks.runes import Rule, counted, counts_table
from magicallocks.sectors import Sector
from magicallocks.setting import quiet_patch, set_traps
from magicallocks.vaultcharms import CharmsInHand
from magicallocks.vaultclocks import Clocks
from magicallocks.vaultmap import START, ZONE, ZONES, Zone, beside, zone_sectors
from magicallocks.vaultnews import Event, ZoneNews

# (the ground's, from :mod:`magicallocks.vaultmap`; the news, from :mod:`~.vaultnews`)
__all__ = ["START", "ZONE", "ZONES", "Event", "Zone", "ZoneNews"]

ZONE_TRAPS = 740
"""The traps in each zone: about 18 in a hundred stones, as in the archive."""
OLD_ZONE_TRAPS = 820
"""The traps in a zone dealt before 0.13 (one stone in five): it keeps them."""
ZONE_LIVES = {Mode.STANDARD: 5, Mode.ZEN: None, Mode.HARDCORE: 1}
"""Each zone's lives, by the mode (``None``: they never run out)."""
KEEP_STEPS = STEPS_A_SECOND
"""The least time between keeping the vault, while it changes: a second."""
CLOCK_STEPS = 5 * STEPS_A_SECOND
"""The most time between keeping it while it's played, changed or not (for its clock)."""


@dataclass
class ZoneState:
    """How one zone stands: its lives left, the traps it waits to deal, cleared or not.

    ``traps`` is how many it holds, dealt or waiting.
    """

    lives: int | None
    to_deal: int = ZONE_TRAPS
    cleared: bool = False
    traps: int = ZONE_TRAPS


class Vault(CharmsInHand):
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
        layout: int = LAYOUT,
    ) -> None:
        """Start the vault: every zone quiet, the middle one open.

        ``layout`` is the version of :func:`~magicallocks.finds.lay_out` it's laid out by
        (an older vault read back keeps its own).
        """
        super().__init__(seed, Size.ANCIENTS, closed, mode)
        self.zones = {
            (across, down): ZoneState(ZONE_LIVES[mode])
            for down in range(ZONES)
            for across in range(ZONES)
        }
        self.uncovered: set[Zone] = {START}
        self.here = START  # the zone last touched: its lives and traps show
        self.touched: Cell = (START[0] * ZONE + ZONE // 2, START[1] * ZONE + ZONE // 2)
        # What's hidden, found and carried (hearts only where lives can be added to).
        self.hoard = Hoard(lay_out(seed, layout), hearts=mode is Mode.STANDARD)
        self.clocks = Clocks()  # the timed sectors' clocks running
        self.locked: set[Cell] = set()  # traps a charm found: sealed for good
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
        """Return the traps in the zone last touched, less the seals placed there.

        Counted over the seals, not the zone's 4,096 stones: it's the score bar's
        figure, asked every frame.
        """
        here = self.here
        sealed = sum(1 for cell in self.seals if self.zone_of(cell) == here)
        return self.zones[here].traps - sealed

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
        clocks = tuple(sorted(self.clocks.seconds_left(self.ticks).items()))
        return (super().look(), len(self.uncovered), len(hoard.found), frozenset(hoard.warded),
                hoard.scrying, tuple(hoard.charms.values()), clocks)  # fmt: skip

    def exposed(self, cell: Cell) -> bool:
        """Return whether a trap on ``cell`` is shown: on a mistake, in the zone it was made in."""
        sprung = self.sprung
        return (
            super().exposed(cell)
            and sprung is not None
            and (self.zone_of(cell) == self.zone_of(sprung))
        )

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

    def rule_at(self, cell: Cell) -> Rule | None:
        """Return the rune on ``cell``'s sector (``None``: a plain sector)."""
        return self.hoard.layout.rules.get(self.sectors.of(cell))

    def counted(self, cell: Cell) -> Iterator[Cell]:
        """Yield the stones ``cell``'s number counts, by its sector's rune, in its zone."""
        return counted(cell, self.rule_at(cell))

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

    def revealed(self, cell: Cell) -> bool:
        """Return whether ``cell`` is a trap shown: its sector solved, or a charm found it."""
        return cell in self.locked or super().revealed(cell)

    def seal(self, cell: Cell) -> None:
        """Put a seal on a stone, or take it off; a trap a charm found stays sealed."""
        if cell not in self.locked:
            super().seal(cell)

    def lock_trap(self, cell: Cell) -> None:
        """Seal the trap ``cell`` for good: a charm found it."""
        self.locked.add(cell)
        self.seals.add(cell)

    def pointed(self, x: float, y: float, *, alt: bool) -> None:
        """Play the stone touched as a lock does, unless its zone is covered.

        While a mistake is showing, any touch only carries on.
        """
        if self.carried_on():
            return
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
        self._start_clocks(zone)
        if self.look() != before:
            self._changed = True
            self.altered.add(zone)
        if self.over or self.mistake is not None:  # (kept now: the clock stops on a mistake)
            self.kept()

    def update(self) -> None:
        """Run out the timed sectors' clocks due; keep the vault if it's changed a while ago."""
        for sector in self.clocks.expired(self.ticks):
            self._time_out(sector)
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
        side = ZONE // self.sectors.side
        rules = self.hoard.layout.rules
        runes = {
            (sector[0] % side, sector[1] % side): rules[sector]
            for sector in self.zone_sectors(zone) if sector in rules
        }  # fmt: skip
        counts = counts_table(runes) if runes else None
        guardians = [s for s in self.zone_sectors(zone) if s in self.hoard.layout.guardians]
        heavy: tuple[list[Cell], int] = ([], 0)
        if guardians and guardians[0] not in self.solved:  # (a solved one's traps are known)
            stones = self.sectors.cells(guardians[0])
            heavy = ([(x - left, y - top) for x, y in stones], GUARDIAN_TRAPS)
        new = set_traps(self.random, ZONE, ZONE, state.to_deal, local, known_open, known_traps,
                        counts, heavy)  # fmt: skip
        self.traps = self.traps | {(x + left, y + top) for x, y in new}
        self.to_deal -= state.to_deal
        state.to_deal = 0
        self.start()
        if counts is not None:  # (round a rune, the first touch opens its patch at once)
            for x, y in quiet_patch(ZONE, ZONE, local, counts):
                self._spread((x + left, y + top))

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
        found, charms = self.hoard.find(sector), self.hoard.pay(sector)
        event = Event.BEAT if self.clocks.stop(sector, self.ticks) else None
        self._keep_soon()
        left = sum(1 for each in self.zone_sectors(zone) if each not in self.solved)
        if left:
            self._say(ZoneNews(cell, False, left, state.lives, found=found, event=event,
                               charms=charms))  # fmt: skip
            return
        state.cleared = True
        self.uncovered.update(beside(zone))
        self._say(ZoneNews(cell, False, 0, state.lives, zones_left=self.zones_left, found=found,
                           charms=charms))  # fmt: skip

    def _spring(self, cell: Cell) -> None:
        """A trap went off: its zone loses a life and resets, or with none left, is lost."""
        zone = self.zone_of(cell)
        state = self.zones[zone]
        if self.hoard.soak(zone):  # (a ward raised there: the trap is only shown)
            self.lock_trap(cell)
            left = sum(1 for each in self.zone_sectors(zone) if each not in self.solved)
            self._say(ZoneNews(cell, True, left, state.lives, event=Event.SOAKED))
            return
        self.mistake = self._as_sprung(cell)
        self._lose_life(zone, cell)

    def _as_sprung(self, cell: Cell) -> Self:
        """Return a copy of the vault as it stands, shut by the trap on ``cell``, to be shown."""
        shown = super()._as_sprung(cell)
        shown.zones = {zone: replace(state) for zone, state in self.zones.items()}
        shown.locked = set(self.locked)
        shown.clocks = copy.deepcopy(self.clocks)
        return shown

    def _start_clocks(self, zone: Zone) -> None:
        """Start the clock of each timed sector in ``zone`` with a stone newly dissipated."""
        if self.mode is Mode.ZEN or self.over:
            return
        rules = self.hoard.layout.rules
        for sector in self.zone_sectors(zone):
            if rules.get(sector) is not Rule.TIMED or sector in self.solved:
                continue
            if sector not in self.clocks.due and any(
                stone in self.dissipated for stone in self.sectors.cells(sector)
            ):
                self.clocks.start(sector, self.ticks)

    def _time_out(self, sector: Sector) -> None:
        """A timed sector's clock ran out: its zone loses a life, as for a trap."""
        if sector in self.solved or self.over:
            return
        cell = next(iter(self.sectors.cells(sector)))
        self._lose_life(self.zone_of(cell), cell, Event.TIMED_OUT)
        self._changed = True
        self.altered.add(self.zone_of(cell))

    def _lose_life(self, zone: Zone, cell: Cell, event: Event | None = None) -> None:
        """Take a life from ``zone`` and reset it, or with none left, lose it."""
        state = self.zones[zone]
        if state.lives is not None:
            state.lives -= 1
        lost = state.lives == 0
        if lost:
            state.lives = ZONE_LIVES[self.mode]
        kept = set() if lost else set(self.zone_sectors(zone)) & self.solved
        if lost:  # (the traps charms found go with the rest; a life lost keeps them)
            self.locked -= set(self.zone_cells(zone))
        self._recharge(zone, kept)
        self.lives = state.lives
        left = sum(1 for each in self.zone_sectors(zone) if each not in self.solved)
        self._say(ZoneNews(cell, True, left, state.lives, lost=lost, event=event))

    def _recharge(self, zone: Zone, kept: set[Sector]) -> None:
        """Charge ``zone``'s stones outside the ``kept`` sectors; their traps wait to be dealt.

        A trap a charm found stays, sealed, and the rest are dealt round it.
        """
        state = self.zones[zone]
        traps = set(self.traps)
        for cell in self.zone_cells(zone):
            if self.sectors.of(cell) in kept or cell in self.locked:
                continue
            self.dissipated.discard(cell)
            self.seals.discard(cell)
            if cell in traps:
                traps.discard(cell)
                state.to_deal += 1
                self.to_deal += 1
        self.solved -= set(self.zone_sectors(zone)) - kept
        self.clocks.forget(set(self.zone_sectors(zone)) - kept)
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
