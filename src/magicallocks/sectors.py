"""A big lock's sectors: square parts solved one at a time (no toolkit).

The biggest lock is too big to see whole on a phone, so it's split into
:class:`Sectors` a few times the size of a padlock, as in the endless versions
of the game. Once every stone in a sector that isn't a trap is dissipated, the
sector is *solved*: its traps are shown and sealed, and a note says how many
sectors are left (:class:`~magicallocks.lock.Lock`). That tells the player
nothing they couldn't have worked out, so a lock that needs no guess still
needs none; it saves sealing by hand, and shows how far they've come.
"""

from __future__ import annotations

from collections.abc import Iterator

Cell = tuple[int, int]
Sector = tuple[int, int]  # (across, down), counted in sectors


class Sectors:
    """A ``columns`` by ``rows`` lock in sectors of ``side`` by ``side`` stones.

    A lock that isn't a whole number of sectors across or down has narrower
    ones along its right and bottom edges.
    """

    def __init__(self, columns: int, rows: int, side: int) -> None:
        """Split the lock (``side`` at least 1)."""
        self.columns = columns
        self.rows = rows
        self.side = max(side, 1)
        self.across = -(-columns // self.side)
        self.down = -(-rows // self.side)

    def __len__(self) -> int:
        """Return how many sectors there are."""
        return self.across * self.down

    def __iter__(self) -> Iterator[Sector]:
        """Yield every sector, row by row."""
        for down in range(self.down):
            for across in range(self.across):
                yield across, down

    def of(self, cell: Cell) -> Sector:
        """Return the sector ``cell`` is in."""
        return cell[0] // self.side, cell[1] // self.side

    def box(self, sector: Sector) -> tuple[int, int, int, int]:
        """Return a sector's left, top, width and height, in stones."""
        left, top = sector[0] * self.side, sector[1] * self.side
        return left, top, min(self.side, self.columns - left), min(self.side, self.rows - top)

    def cells(self, sector: Sector) -> Iterator[Cell]:
        """Yield every stone in ``sector``, row by row."""
        left, top, width, height = self.box(sector)
        for row in range(top, top + height):
            for column in range(left, left + width):
                yield column, row
