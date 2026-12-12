"""Whether a lock can be opened by reasoning alone, from its first stone (no toolkit).

A :class:`Reasoner` plays a lock whose traps it is told, but looks only at what
a player would see: the numbers on the stones dissipated so far. It never
guesses. It uses, in turn:

* **One number at a time.** A number with all its traps sealed clears the rest
  round it; one with as many charged stones round it as its number seals them all.
* **Two numbers together.** Where two numbers share charged stones, the traps one
  needs beyond the other may fill exactly the stones it has that the other
  hasn't: those are traps, and the other's own stones are clear.
* **The traps left.** None left clears every stone; as many as the stones left
  seals them.

If it opens the lock, the lock needs no guess (:func:`magicallocks.setting.set_traps`
deals only such locks). Stones are numbered row by row (``column + row * columns``),
which is quicker than pairs for the many boards a deal may try.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable
from functools import cache

Neighbours = tuple[tuple[int, ...], ...]


@cache
def neighbour_table(columns: int, rows: int) -> Neighbours:
    """Return the stones round each stone of a ``columns`` by ``rows`` lock (by number)."""
    table = []
    for row in range(rows):
        for column in range(columns):
            table.append(tuple(
                ny * columns + nx
                for ny in range(max(row - 1, 0), min(row + 2, rows))
                for nx in range(max(column - 1, 0), min(column + 2, columns))
                if (nx, ny) != (column, row)
            ))  # fmt: skip
    return tuple(table)


class Reasoner:
    """Plays one lock (``traps`` by number) from ``first`` by reasoning alone."""

    def __init__(self, columns: int, rows: int, traps: Iterable[int], first: int) -> None:
        """Set the lock out, nothing dissipated yet."""
        self.neighbours = neighbour_table(columns, rows)
        self.size = columns * rows
        self.traps = frozenset(traps)
        self.first = first
        self.energies = [sum(1 for n in around if n in self.traps) for around in self.neighbours]
        self.opened = bytearray(self.size)
        self.sealed = bytearray(self.size)
        self.safe_left = self.size - len(self.traps)
        self.seals_left = len(self.traps)
        self.active: set[int] = set()  # numbers with charged, unsealed stones round them

    def solve(self) -> bool:
        """Play as far as reasoning goes; return whether the lock opened."""
        self._open(self.first)
        while self.safe_left:
            if not (self._singles() or self._pairs() or self._count()):
                return False
        return True

    def stuck(self) -> tuple[list[int], list[int]]:
        """Return, once :meth:`solve` stops, the charged stones beside numbers and the rest.

        The first are where it got stuck (the border of what's known); the rest are
        out of sight, beyond it.
        """
        border = {n for cell in self.active for n in self._unknown(cell)}
        unseen = [c for c in range(self.size) if self._charged(c) and c not in border]
        return sorted(border), unseen

    # ----- what's known -----

    def _charged(self, cell: int) -> bool:
        return not (self.opened[cell] or self.sealed[cell])

    def _unknown(self, cell: int) -> list[int]:
        return [n for n in self.neighbours[cell] if self._charged(n)]

    def _need(self, cell: int) -> int:
        return self.energies[cell] - sum(self.sealed[n] for n in self.neighbours[cell])

    def _open(self, start: int) -> None:
        waiting = deque([start])
        while waiting:
            cell = waiting.popleft()
            if not self._charged(cell):
                continue
            self.opened[cell] = 1
            self.safe_left -= 1
            if self.energies[cell]:
                self.active.add(cell)
            else:
                waiting.extend(n for n in self.neighbours[cell] if self._charged(n))

    def _seal(self, cell: int) -> None:
        if self._charged(cell):
            self.sealed[cell] = 1
            self.seals_left -= 1

    def _apply(self, clear: set[int], seal: set[int]) -> bool:
        for cell in seal:
            self._seal(cell)
        for cell in clear:
            self._open(cell)
        return bool(clear or seal)

    # ----- the reasoning -----

    def _singles(self) -> bool:
        clear: set[int] = set()
        seal: set[int] = set()
        for cell in list(self.active):
            unknown = self._unknown(cell)
            if not unknown:
                self.active.discard(cell)
                continue
            need = self._need(cell)
            if need == 0:
                clear.update(unknown)
            elif need == len(unknown):
                seal.update(unknown)
        return self._apply(clear, seal)

    def _pairs(self) -> bool:
        facts = {cell: (frozenset(self._unknown(cell)), self._need(cell)) for cell in self.active}
        beside: dict[int, list[int]] = {}
        for cell, (unknown, _need) in facts.items():
            for stone in unknown:
                beside.setdefault(stone, []).append(cell)
        clear: set[int] = set()
        seal: set[int] = set()
        for cell, (mine, need) in facts.items():
            others = {other for stone in mine for other in beside[stone] if other != cell}
            for other in others:
                theirs, their_need = facts[other]
                only_theirs = theirs - mine
                if their_need - need == len(only_theirs):
                    seal |= only_theirs
                    clear |= mine - theirs
        return self._apply(clear, seal)

    def _count(self) -> bool:
        left = [c for c in range(self.size) if self._charged(c)]
        if self.seals_left == 0:
            return self._apply(set(left), set())
        if self.seals_left == len(left):
            return self._apply(set(), set(left))
        return False
