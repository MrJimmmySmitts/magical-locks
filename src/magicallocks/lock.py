"""A magical lock: dissipate its arcane energies without setting off a trap (no toolkit).

The rules are Minesweeper's. A lock's face is a field of rune stones, some
hiding a trap. Touch a stone to dissipate its energy: a trap goes off and the
lock stays shut; otherwise the stone shows how strong the energy around it is
(how many of its eight neighbours hide traps), and a stone with none spreads
the dissipation to its neighbours, across the quiet patch. Seal the stones you
are sure hide traps (the second button). Dissipate every stone that isn't a
trap to open the lock, against the clock.

As in the original:

* **The first stone is never a trap.** The traps are set only after the first
  touch, around it; the clock starts then too (sealing doesn't start it).
* **Chording.** Touching a dissipated number with as many seals around it as
  its number dissipates the rest of its neighbours at once. If a seal was
  wrong, that sets a trap off.
* **Four sizes** (:class:`Size`): the padlock, the chest and the door are the
  original's three difficulties; the vault is bigger.
* Opening a lock seals every trap; a trap going off shows them all, and marks
  wrong seals.

A lock the arcanist can't open yet (:mod:`magicallocks.levels`) is *closed*:
it says at which level it opens, and touches do nothing.

The score kept is the number of stones dissipated; the record is the fastest
opening of each size.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterator
from enum import Enum

from arcadekit.core import ArcadeGame

Cell = tuple[int, int]


class Size(Enum):
    """A lock's size: (key, name, columns, rows, traps).

    The first three keep the original's difficulty keys, so records kept under
    them (by an app that had the original) carry on.
    """

    PADLOCK = ("beginner", "Padlock", 9, 9, 10)
    CHEST = ("intermediate", "Chest", 16, 16, 40)
    DOOR = ("expert", "Door", 30, 16, 99)
    VAULT = ("vault", "Vault", 30, 24, 150)

    def __init__(self, key: str, label: str, columns: int, rows: int, traps: int) -> None:
        """Unpack the member's value into named attributes."""
        self.key = key
        self.label = label
        self.columns = columns
        self.rows = rows
        self.traps = traps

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
        """Dissipate (first button) or seal (second) the stone touched; on a number, chord."""
        cell = (int(x), int(y))
        if self.closed_until is not None:
            return
        if not (0 <= cell[0] < self.size.columns and 0 <= cell[1] < self.size.rows):
            return
        if cell in self.dissipated:
            self.chord(cell)
        elif alt:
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
        spaces = [cell for cell in self.cells() if cell != first]
        self.traps = frozenset(self.random.sample(spaces, self.size.traps))

    def _spread(self, start: Cell) -> None:
        waiting = deque([start])
        while waiting:
            cell = waiting.popleft()
            if cell in self.dissipated or cell in self.seals:
                continue
            self.dissipated.add(cell)
            self.score += 1
            if self.energy(cell) == 0:
                waiting.extend(n for n in self.neighbours(cell) if n not in self.dissipated)

    def _spring(self, cell: Cell) -> None:
        self.sprung = cell
        self.end()

    def _open(self) -> None:
        self.seals = set(self.traps)
        self.won = True
        self.end()
