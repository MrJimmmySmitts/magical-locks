"""A magical lock: dissipate its arcane energies without setting off a trap (no toolkit).

The rules are Minesweeper's. A lock's face is a field of rune stones, some
hiding a trap. Touch a stone to dissipate its energy: a trap goes off and the
lock stays shut; otherwise the stone shows how strong the energy around it is
(how many of its eight neighbours hide traps), and a stone with none spreads
the dissipation to its neighbours, across the quiet patch. Seal the stones you
are sure hide traps (the second button). Dissipate every stone that isn't a
trap to open the lock, against the clock.

As in the original:

* **The first touch always dissipates**, whichever button (or a tap on the
  phone, where a tap otherwise seals): there's nothing to seal yet.
* **The first stone is always quiet, and no guess is needed.** The traps are
  set only after the first touch, none on it or round it, so it opens a patch,
  and only where the lock can be opened by reasoning alone from there
  (:mod:`magicallocks.setting`); the clock starts then too.
* **Chording.** Touching a dissipated number with as many seals around it as
  its number dissipates the rest of its neighbours at once. If a seal was
  wrong, that sets a trap off.
* **Five sizes** (:class:`Size`): the padlock, the chest and the door are the
  original's three difficulties; the vault and the sanctum are bigger.
* **Sectors.** The sanctum is split into sectors (:mod:`magicallocks.sectors`):
  one with every safe stone dissipated is solved, its traps shown and sealed,
  and a note (:attr:`Lock.news`) says how many are left.
* Opening a lock seals every trap; a trap going off shows them all, and marks
  wrong seals.

A lock the arcanist can't open yet (:mod:`magicallocks.levels`) is *closed*:
it says at which level it opens, and touches do nothing.

The score kept is the number of stones dissipated; the record is the fastest
opening of each size.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Hashable, Iterator
from enum import Enum

from arcadekit.core import STEPS_A_SECOND, ArcadeGame

from magicallocks.sectors import Sector, Sectors
from magicallocks.setting import set_traps

Cell = tuple[int, int]
NEWS_STEPS = 3 * STEPS_A_SECOND  # how long a solved sector's note shows


class Size(Enum):
    """A lock's size: (key, name, columns, rows, traps, sector side; 0: no sectors).

    The first three keep the original's difficulty keys, so records kept under
    them (by an app that had the original) carry on. The sanctum's sectors are
    each a chest's size, so each is a puzzle of its own.
    """

    PADLOCK = ("beginner", "Padlock", 9, 9, 10, 0)
    CHEST = ("intermediate", "Chest", 16, 16, 40, 0)
    DOOR = ("expert", "Door", 30, 16, 99, 0)
    VAULT = ("vault", "Vault", 30, 24, 150, 0)
    SANCTUM = ("sanctum", "Sanctum", 48, 32, 320, 16)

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

    @classmethod
    def from_key(cls, key: object) -> Size:
        """Return the size stored as ``key`` (the padlock if there's none)."""
        return next((size for size in cls if size.key == key), cls.PADLOCK)


SIZES = tuple((size.key, size.label) for size in Size)
"""(key, name) for each size, smallest first: the game's variants."""


class Lock(ArcadeGame):
    """One magical lock of a :class:`Size`; ``closed_until`` is the level that opens it."""

    def __init__(
        self, seed: int, size: Size = Size.PADLOCK, closed_until: int | None = None
    ) -> None:
        """Start a quiet lock (its traps are set on the first touch)."""
        super().__init__(seed)
        self.size = size
        self.closed_until = closed_until  # None: the arcanist can open it
        self.width = float(size.columns)
        self.height = float(size.rows)
        self.traps: frozenset[Cell] = frozenset()
        self.dissipated: set[Cell] = set()
        self.seals: set[Cell] = set()
        self.sprung: Cell | None = None  # the trap that went off
        self.sectors = Sectors(size.columns, size.rows, size.sector) if size.sector else None
        self.solved: set[Sector] = set()
        self._news: tuple[Cell, int] | None = None  # where and when a sector was last solved
        self._energies: tuple[frozenset[Cell], dict[Cell, int]] = (self.traps, {})

    # ----- what the UI reads -----

    @property
    def armed(self) -> bool:
        """Return whether the traps have been set (after the first touch)."""
        return bool(self.traps)

    @property
    def trap_count(self) -> int:
        """Return how many traps there are (or will be, once set)."""
        return len(self.traps) if self.armed else self.size.traps

    @property
    def traps_left(self) -> int:
        """Return the traps less the seals placed (below zero if there are too many seals)."""
        return self.trap_count - len(self.seals)

    @property
    def safe_cells(self) -> int:
        """Return how many stones aren't traps."""
        return self.size.columns * self.size.rows - self.trap_count

    @property
    def news(self) -> tuple[Cell, int] | None:
        """Return, just after a sector is solved, the stone that solved it and the sectors left.

        ``None`` otherwise: no sectors, none solved lately, or the lock is over.
        """
        if self._news is None or self.over or self.sectors is None:
            return None
        where, when = self._news
        if self.ticks - when >= NEWS_STEPS:
            return None
        return where, len(self.sectors) - len(self.solved)

    def look(self) -> Hashable:
        """Return all the drawing shows, to compare one frame with the next.

        The phone redraws the lock only when this changes, so a lock left alone costs
        nothing (stones are only ever dissipated, so their count says which).
        """
        return (
            len(self.dissipated), frozenset(self.seals), self.traps, self.sprung,
            self.over, self.won, len(self.solved), self.news, self.closed_until,
        )  # fmt: skip

    def revealed(self, cell: Cell) -> bool:
        """Return whether ``cell`` is a trap shown because its sector is solved."""
        return (
            self.sectors is not None
            and cell in self.traps
            and self.sectors.of(cell) in self.solved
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

    def energy(self, cell: Cell) -> int:
        """Return how many traps are around ``cell`` (worked out once for each stone)."""
        armed, energies = self._energies
        if armed is not self.traps:  # (newly set)
            energies = {}
            self._energies = (self.traps, energies)
        found = energies.get(cell)
        if found is None:
            found = energies[cell] = sum(1 for n in self.neighbours(cell) if n in self.traps)
        return found

    # ----- input -----

    def pointed(self, x: float, y: float, *, alt: bool) -> None:
        """Dissipate (first button) or seal (second) the stone touched; on a number, chord.

        Before the traps are set, either button dissipates: the first touch opens.
        """
        cell = (int(x), int(y))
        if self.closed_until is not None:
            return
        if not (0 <= cell[0] < self.size.columns and 0 <= cell[1] < self.size.rows):
            return
        if cell in self.dissipated:
            self.chord(cell)
        elif alt and self.armed:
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
        if not self.armed:
            self._set_traps(cell)
            self.start()
        if cell in self.traps:
            self._spring(cell)
            return
        self._spread(cell)
        if len(self.dissipated) == self.safe_cells:
            self._open()

    def chord(self, cell: Cell) -> None:
        """Dissipate every unsealed neighbour of a number with at least that many seals round it.

        (Too many seals means one is wrong, and clearing round it may well spring a trap.)
        """
        if self.over or cell not in self.dissipated:
            return
        around = list(self.neighbours(cell))
        if sum(1 for n in around if n in self.seals) < self.energy(cell):
            return
        for neighbour in around:
            self.dissipate(neighbour)
            if self.over:
                return

    def _set_traps(self, first: Cell) -> None:
        size = self.size
        self.traps = set_traps(self.random, size.columns, size.rows, size.traps, first)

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
                waiting.extend(n for n in self.neighbours(cell) if n not in self.dissipated)

    def _cleared(self, cell: Cell) -> None:
        """Solve ``cell``'s sector if it was the last stone there to clear: seal its traps."""
        if self.sectors is None:
            return
        sector = self.sectors.of(cell)
        if sector in self.solved:
            return
        stones = list(self.sectors.cells(sector))
        if all(stone in self.dissipated or stone in self.traps for stone in stones):
            self.solved.add(sector)
            self.seals |= {stone for stone in stones if stone in self.traps}
            self._news = (cell, self.ticks)

    def _spring(self, cell: Cell) -> None:
        self.sprung = cell
        self.end()

    def _open(self) -> None:
        self.seals = set(self.traps)
        self.won = True
        self.end()
