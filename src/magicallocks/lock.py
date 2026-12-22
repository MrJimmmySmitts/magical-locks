"""A magical lock: dissipate its arcane energies without setting off a trap (no toolkit).

The rules are Minesweeper's. A lock's face is a field of rune stones, some
hiding a trap. Touch a stone to dissipate its energy: a trap goes off;
otherwise the stone shows how strong the energy around it is (how many of its
eight neighbours hide traps), and a stone with none spreads the dissipation to
its neighbours, across the quiet patch. Seal the stones you are sure hide traps
(the second button). Dissipate every stone that isn't a trap to open the lock,
against the clock.

As in the original:

* **The first touch always dissipates**, whichever button (or a tap on the
  phone, where a tap otherwise seals): there's nothing to seal yet.
* **The first stone is always quiet, and no guess is needed.** The traps are
  dealt only after the first touch, none on it or round it, so it opens a patch,
  and only where the lock can be opened by reasoning alone from there
  (:mod:`magicallocks.setting`); the clock starts then too.
* **Chording.** Touching a dissipated number with as many seals around it as
  its number dissipates the rest of its neighbours at once. If a seal was
  wrong, that sets a trap off.
* Opening a lock seals every trap; a trap going off for good shows them all,
  and marks wrong seals.

What's new:

* **Twelve sizes** (:class:`Size`), from the trinket to the archive, and beyond them
  the Vault of the Ancients (:mod:`magicallocks.vault`): the padlock,
  the chest and the door are the original's three difficulties; the rest go
  between and beyond them, so each step up is a small one.
* **Sectors.** Every lock is in sectors (:mod:`magicallocks.sectors`): the big
  ones in squares a chest's size, the rest a single sector the size of the lock.
  One with every safe stone dissipated is solved, its traps shown and sealed,
  and a note (:attr:`Lock.news`) says how many are left.
* **Modes** (:mod:`magicallocks.modes`). In Hardcore a trap going off ends the
  lock. In Standard it costs a life, and in Zen nothing, and either way the lock
  **resets**: the solved sectors stay as they are; every other stone is charged
  again, its seal taken off, and the traps that were there (the lock's, less
  the solved sectors') are dealt afresh on the next touch. That touch is quiet,
  as a first one, and the new deal needs no guess from what's known: the solved
  sectors and that patch. Until it's dealt, the numbers on the solved sectors'
  edges, which count the traps not yet dealt, aren't shown (:meth:`Lock.told`).
  The clock runs on. In Standard, the last life spent ends the lock.
* **A mistake is shown.** When a trap goes off and the lock resets, play stops
  (the clock too) on the lock as it stood (:attr:`Lock.mistake`): the trap that
  went off, every other trap, and the wrong seals crossed out, as a lock left
  shut shows them, so the numbers can be checked against them. The next touch
  only carries on, from the lock as it was reset.

A lock the arcanist can't open yet (:mod:`magicallocks.levels`) is *closed*
(:class:`Closed`): it says how many more of the size before it to open, and
touches do nothing.

The score kept is the number of stones dissipated; the record is the fastest
opening of each size, in each mode.
"""

from __future__ import annotations

import copy
from collections import deque
from collections.abc import Hashable, Iterator
from dataclasses import dataclass
from enum import Enum
from typing import Protocol, Self

from arcadekit.core import STEPS_A_SECOND, ArcadeGame, Phase

from magicallocks.modes import Mode
from magicallocks.sectors import Sector, Sectors
from magicallocks.setting import set_traps

Cell = tuple[int, int]
NEWS_STEPS = 3 * STEPS_A_SECOND // 2  # how long a note over the lock shows (3 s was too long)


class Shape(Protocol):
    """What a lock is made to: a :class:`Size`, or a lesson's own board."""

    @property
    def key(self) -> str:
        """Return the key its records are kept under."""

    @property
    def label(self) -> str:
        """Return its name."""

    @property
    def columns(self) -> int:
        """Return how many stones across."""

    @property
    def rows(self) -> int:
        """Return how many stones down."""

    @property
    def traps(self) -> int:
        """Return how many traps it holds."""

    @property
    def sector(self) -> int:
        """Return its sectors' side, in stones (0: one sector, the whole lock)."""


class Size(Enum):
    """A lock's size: (key, name, columns, rows, traps, sector side; 0: a single sector).

    Smallest first, each opened by clearing the one before it
    (:mod:`magicallocks.levels`). The padlock, the chest and the door keep the
    original's difficulty keys, so records kept under them (by an app that had the
    original) carry on; every size's key stays as it is, for the same reason. The
    trap density climbs from about one stone in nine to 18 in a hundred from the door
    on (one in five before 0.13); the big ones' sectors are each a chest's size, so each
    is a puzzle of its own.
    """

    TRINKET = ("trinket", "Trinket", 6, 6, 4, 0)
    PADLOCK = ("beginner", "Padlock", 9, 9, 10, 0)
    COFFER = ("coffer", "Coffer", 12, 12, 18, 0)
    CHEST = ("intermediate", "Chest", 16, 16, 35, 0)
    STRONGBOX = ("strongbox", "Strongbox", 22, 16, 56, 0)
    DOOR = ("expert", "Door", 30, 16, 85, 0)
    VAULT = ("vault", "Vault", 30, 24, 130, 0)
    RELIQUARY = ("reliquary", "Reliquary", 36, 28, 182, 0)
    SANCTUM = ("sanctum", "Sanctum", 48, 32, 275, 16)
    CITADEL = ("citadel", "Citadel", 64, 48, 550, 16)
    LABYRINTH = ("labyrinth", "Labyrinth", 96, 64, 1100, 16)
    ARCHIVE = ("archive", "Archive", 128, 96, 2200, 16)
    ANCIENTS = ("ancients", "Vault of the Ancients", 576, 576, 59940, 16)

    def __init__(  # noqa: PLR0917 - an enum member's value, unpacked
        self, key: str, label: str, columns: int, rows: int, traps: int, sector: int
    ) -> None:
        """Unpack the member's value into named attributes."""
        self.key = key
        self.label = label
        self.columns = columns
        self.rows = rows
        self.traps = traps
        self.sector = sector

    @property
    def plural(self) -> str:
        """Return more than one, in lower case: ``padlocks``, ``strongboxes``, ``reliquaries``."""
        name = self.label.lower()
        if name.endswith("x"):
            return f"{name}es"
        if name.endswith("y"):
            return f"{name[:-1]}ies"
        return f"{name}s"

    def named(self, count: int) -> str:
        """Return the size's name for ``count`` of it, in lower case: ``padlock``, ``padlocks``."""
        return self.label.lower() if count == 1 else self.plural

    @classmethod
    def from_key(cls, key: object) -> Size:
        """Return the size stored as ``key`` (the padlock if there's none)."""
        return next((size for size in cls if size.key == key), cls.PADLOCK)


SIZES = tuple((size.key, size.label) for size in Size)
"""(key, name) for each size, smallest first: the game's variants."""


@dataclass(frozen=True)
class Closed:
    """Why a lock can't be opened yet: ``more`` of the size ``before`` it to open first."""

    before: Size
    more: int


@dataclass(frozen=True)
class News:
    """What just happened, said for a moment over the stone where it did."""

    where: Cell
    trap: bool  # a trap went off and the lock reset (otherwise a sector was solved)
    sectors_left: int
    lives: int | None  # left, after a trap (None: they never run out)


class Lock(ArcadeGame):
    """One magical lock of a :class:`Size` in a :class:`Mode`.

    ``closed`` says what opens it (``None``: it can be opened).
    """

    def __init__(
        self,
        seed: int,
        size: Shape = Size.PADLOCK,
        closed: Closed | None = None,
        mode: Mode = Mode.HARDCORE,
    ) -> None:
        """Start a quiet lock (its traps are dealt on the first touch)."""
        super().__init__(seed)
        self.size = size
        self.mode = mode
        self.lives = mode.lives  # left (None: they never run out)
        self.closed = closed  # None: the arcanist can open it
        self.width = float(size.columns)
        self.height = float(size.rows)
        self.traps: frozenset[Cell] = frozenset()
        self.to_deal = size.traps  # traps to deal on the next touch
        self.dissipated: set[Cell] = set()
        self.seals: set[Cell] = set()
        self.sprung: Cell | None = None  # the trap that went off and ended it
        self.mistake: Lock | None = None  # the lock as a trap left it, shown till a touch
        side = size.sector or max(size.columns, size.rows)
        self.sectors = Sectors(size.columns, size.rows, side)
        self.solved: set[Sector] = set()
        self._news: tuple[Cell, bool, int] | None = None  # where, a trap?, when
        self._energies: tuple[frozenset[Cell], dict[Cell, int]] = (self.traps, {})

    # ----- what the UI reads -----

    @property
    def armed(self) -> bool:
        """Return whether every trap is dealt (none waits for the next touch)."""
        return self.to_deal == 0

    def armed_at(self, cell: Cell) -> bool:
        """Return whether the traps round ``cell`` are dealt (in a lock, all of them are)."""
        del cell
        return self.armed

    @property
    def most_lives(self) -> int | None:
        """Return the lives a lock starts with (``None``: they never run out)."""
        return self.mode.lives

    @property
    def trap_count(self) -> int:
        """Return how many traps there are (dealt, or to be)."""
        return len(self.traps) + self.to_deal

    @property
    def traps_left(self) -> int:
        """Return the traps less the seals placed (below zero if there are too many seals)."""
        return self.trap_count - len(self.seals)

    @property
    def safe_cells(self) -> int:
        """Return how many stones aren't traps."""
        return self.size.columns * self.size.rows - self.trap_count

    @property
    def news(self) -> News | None:
        """Return, just after a sector is solved or a trap resets the lock, what happened.

        ``None`` otherwise: nothing lately, or the lock is over. A sector solved is
        news only in a lock of more than one.
        """
        if self._news is None or self.over:
            return None
        where, trap, when = self._news
        if self.ticks - when >= NEWS_STEPS:
            return None
        return News(where, trap, len(self.sectors) - len(self.solved), self.lives)

    def look(self) -> Hashable:
        """Return all the drawing shows, to compare one frame with the next.

        The screens redraw the lock only when this changes, so a lock left alone
        costs nothing (between resets, stones are only ever dissipated, so their
        count and the traps to deal say which).
        """
        return (
            len(self.dissipated), frozenset(self.seals), self.traps, self.to_deal, self.sprung,
            self.over, self.won, len(self.solved), self.news, self.closed, self.lives,
            self.mistake is not None,
        )  # fmt: skip

    def exposed(self, cell: Cell) -> bool:
        """Return whether a trap on ``cell`` is shown, and a wrong seal there marked.

        So they are once a lock stays shut, and on :attr:`mistake`, the lock as a
        trap going off left it.
        """
        del cell
        return self.over and not self.won

    def revealed(self, cell: Cell) -> bool:
        """Return whether ``cell`` is a trap shown because its sector is solved.

        (A lock of one sector solved is open: its traps are sealed, not shown.)
        """
        return (
            len(self.sectors) > 1 and cell in self.traps and self.sectors.of(cell) in self.solved
        )

    def told(self, cell: Cell) -> bool:
        """Return whether a dissipated stone's number can be shown.

        Not while traps round it wait to be dealt (just after a reset).
        """
        return self.armed_at(cell) or all(
            n in self.dissipated or n in self.traps for n in self.counted(cell)
        )

    def cells(self) -> Iterator[Cell]:
        """Yield every stone, row by row."""
        for row in range(self.size.rows):
            for column in range(self.size.columns):
                yield column, row

    def neighbours(self, cell: Cell) -> Iterator[Cell]:
        """Yield the (up to eight) stones around ``cell``."""
        x, y = cell
        for ny in range(y - 1, y + 2):
            for nx in range(x - 1, x + 2):
                if (nx, ny) != cell and 0 <= nx < self.size.columns and 0 <= ny < self.size.rows:
                    yield nx, ny

    def counted(self, cell: Cell) -> Iterator[Cell]:
        """Yield the stones ``cell``'s number counts: the stones round it."""
        return self.neighbours(cell)

    def energy(self, cell: Cell) -> int:
        """Return how many traps ``cell``'s number counts (worked out once for each stone)."""
        armed, energies = self._energies
        if armed is not self.traps:  # (newly dealt)
            energies = {}
            self._energies = (self.traps, energies)
        found = energies.get(cell)
        if found is None:
            found = energies[cell] = sum(1 for n in self.counted(cell) if n in self.traps)
        return found

    # ----- input -----

    def step(self) -> None:
        """Move the lock on by one step, unless a mistake is showing (its clock stops too)."""
        if self.mistake is None:
            super().step()

    def carried_on(self) -> bool:
        """Stop showing a mistake, if one is; return whether one was (the touch did that only)."""
        if self.mistake is None:
            return False
        self.mistake = None
        return True

    def pointed(self, x: float, y: float, *, alt: bool) -> None:
        """Dissipate (first button) or seal (second) the stone touched; on a number, chord.

        Before the traps are dealt, either button dissipates: that touch opens. While
        a mistake is showing, any touch only carries on.
        """
        cell = (int(x), int(y))
        if self.carried_on() or self.closed is not None:
            return
        if not (0 <= cell[0] < self.size.columns and 0 <= cell[1] < self.size.rows):
            return
        if cell in self.dissipated:
            self.chord(cell)
        elif alt and self.armed_at(cell):
            self.seal(cell)
        else:
            self.dissipate(cell)

    # ----- the rules -----

    def seal(self, cell: Cell) -> None:
        """Put a seal on a stone still charged, or take it off."""
        if self.over or cell in self.dissipated:
            return
        self.seals ^= {cell}

    def dissipate(self, cell: Cell) -> None:
        """Dissipate a stone (a sealed one is left alone); spread across quiet ones."""
        if self.over or cell in self.dissipated or cell in self.seals:
            return
        if not self.armed_at(cell):
            self._deal(cell)
        if cell in self.traps:
            self._spring(cell)
            return
        self._spread(cell)
        if len(self.dissipated) == self.safe_cells:
            self._open()

    def chord(self, cell: Cell) -> None:
        """Dissipate every unsealed neighbour of a number with at least that many seals round it.

        (Too many seals means one is wrong, and clearing round it may well spring a
        trap.) Not while traps wait to be dealt: the number isn't shown.
        """
        if self.over or cell not in self.dissipated or not self.armed_at(cell):
            return
        around = list(self.counted(cell))
        if sum(1 for n in around if n in self.seals) < self.energy(cell):
            return
        for neighbour in around:
            trap = neighbour in self.traps and neighbour not in self.seals
            self.dissipate(neighbour)
            # (opened, or a trap went off: one touch, one at most, whatever took it)
            if self.over or trap or not self.armed_at(cell):
                return

    def _deal(self, first: Cell) -> None:
        """Deal the traps waiting, round ``first`` and what's known; the first deal starts it."""
        size = self.size
        new = set_traps(self.random, size.columns, size.rows, self.to_deal, first,
                        self.dissipated, self.traps)  # fmt: skip
        self.traps = self.traps | new
        self.to_deal = 0
        self.start()

    def _spread(self, start: Cell) -> None:
        waiting = deque([start])
        while waiting:
            cell = waiting.popleft()
            if cell in self.dissipated or cell in self.seals:
                continue
            self.dissipated.add(cell)
            self.score += 1
            self._cleared(cell)
            if self.energy(cell) == 0:
                waiting.extend(n for n in self.counted(cell) if n not in self.dissipated)

    def _cleared(self, cell: Cell) -> None:
        """Solve ``cell``'s sector if it was the last stone there to clear: seal its traps."""
        sector = self.sectors.of(cell)
        if sector in self.solved:
            return
        stones = list(self.sectors.cells(sector))
        if all(stone in self.dissipated or stone in self.traps for stone in stones):
            self.solved.add(sector)
            self.seals |= {stone for stone in stones if stone in self.traps}
            if len(self.sectors) > 1:
                self._news = (cell, False, self.ticks)

    def _spring(self, cell: Cell) -> None:
        """A trap went off: end the lock, or (with a life to spare) reset it."""
        if self.lives is not None:
            self.lives -= 1
        if not self.mode.resets or self.lives == 0:
            self.sprung = cell
            self.end()
            return
        self.mistake = self._as_sprung(cell)
        self._reset(cell)

    def _as_sprung(self, cell: Cell) -> Self:
        """Return a copy of the lock as it stands, shut by the trap on ``cell``, to be shown.

        Only what a reset changes is copied; the rest is shared, and never changed by it.
        """
        shown = copy.copy(self)
        shown.dissipated = set(self.dissipated)
        shown.seals = set(self.seals)
        shown.solved = set(self.solved)
        shown.sprung = cell
        shown.mistake = None
        shown.phase = Phase.OVER
        shown.won = False
        return shown

    def _reset(self, where: Cell) -> None:
        """Charge every stone outside the solved sectors again; their traps wait to be dealt."""
        kept = self.solved
        count = self.trap_count
        self.dissipated = {cell for cell in self.dissipated if self.sectors.of(cell) in kept}
        self.seals = {cell for cell in self.seals if self.sectors.of(cell) in kept}
        self.traps = frozenset(cell for cell in self.traps if self.sectors.of(cell) in kept)
        self.to_deal = count - len(self.traps)
        self.score = len(self.dissipated)
        self._news = (where, True, self.ticks)

    def _open(self) -> None:
        self.seals = set(self.traps)
        self.won = True
        self.end()
