"""Whether a lock can be opened by reasoning alone, from what's known (no toolkit).

A :class:`Reasoner` plays a lock whose traps it is told, but looks only at what
a player would see: the numbers on the stones dissipated so far. It never
guesses. It uses, in turn:

* **One number at a time.** A number with all its traps sealed clears the rest
  round it; one with as many charged stones round it as its number seals them all.
* **Two numbers together.** Where two numbers share charged stones, the traps one
  needs beyond the other may fill exactly the stones it has that the other
  hasn't: those are traps, and the other's own stones are clear.
* **The traps left.** None left clears every stone still charged.

It starts from the first stone touched, and from whatever the player already
knows: after a reset, the cleared sectors, their stones dissipated and their
traps sealed (``known_open``, ``known_traps``). If it opens the lock, the lock
needs no guess (:func:`magicallocks.setting.set_traps` deals only such locks).

It looks again only at the numbers round what changed since it last looked
(the rest would say what they said before), so each round costs what changed,
not the whole border. Where it gets stuck, the dealer moves a trap
(:meth:`Reasoner.move`) and asks again. Rather than start over, it goes back
only to the start of the first round that saw a number the move changes: what
it worked out before then holds either way, as it never looked at those
numbers. On a big lock that saves most of the work. Stones are numbered row by
row (``column + row * columns``), which is quicker than pairs for the many
boards a deal may try.

A number counts the eight stones round it, unless the lock says otherwise
(``counts``: for each stone, the stones its number counts). A number with none
round it clears what it counts, so a stone that counts nothing (a veiled one,
showing no number) tells nothing and clears nothing.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable
from functools import cache

Neighbours = tuple[tuple[int, ...], ...]
Snapshot = tuple[bytes, bytes, int, int, frozenset[int]]
UNSEEN = -1  # the round of a stone not dissipated yet


@cache
def counted_by(counts: Neighbours) -> Neighbours:
    """Return, for each stone, the stones whose numbers count it (``counts`` turned round)."""
    found: list[list[int]] = [[] for _ in counts]
    for cell, around in enumerate(counts):
        for other in around:
            found[other].append(cell)
    return tuple(tuple(cells) for cells in found)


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
    """Plays one lock (``traps`` by number) from ``first`` by reasoning alone.

    ``known_open`` and ``known_traps`` are what the player knows already: stones
    dissipated, and traps sealed (each a trap in ``traps``). ``counts`` says what
    each stone's number counts (by default, the eight round it).
    """

    def __init__(  # noqa: PLR0917 - a lock's shape, its traps and what's known
        self,
        columns: int,
        rows: int,
        traps: Iterable[int],
        first: int,
        known_open: Iterable[int] = (),
        known_traps: Iterable[int] = (),
        counts: Neighbours | None = None,
    ) -> None:
        """Set the lock out, nothing worked out yet."""
        plain = neighbour_table(columns, rows)
        self.neighbours = plain if counts is None else counts  # what each number counts
        self.counted_by = plain if counts is None else counted_by(counts)
        self.size = columns * rows
        self.traps = set(traps)
        self.first = first
        self.known_open = tuple(known_open)
        self.known_traps = tuple(known_traps)
        self.energies = [sum(1 for n in around if n in self.traps) for around in self.neighbours]
        self.opened = bytearray(self.size)
        self.sealed = bytearray(self.size)
        self.safe_left = self.size - len(self.traps)
        self.seals_left = len(self.traps)
        self.active: set[int] = set()  # numbers with charged, unsealed stones round them
        self._dirty: set[int] = set()  # numbers round which something changed since a look
        self._begun = False
        self._round = 0  # the round being worked out (0: what's known, and the first)
        self._round_of = [UNSEEN] * self.size  # the round each stone was dissipated in
        self._rounds: list[Snapshot] = []  # how things stood as each round began, from 1

    def solve(self) -> bool:
        """Reason on from where it stands; return whether the lock opened."""
        if not self._begun:
            self._begin()
        while self.safe_left:
            self._rounds.append(self._snapshot())
            self._round = len(self._rounds)
            if not (self._singles() or self._pairs() or self._count()):
                self._rounds.pop()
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

    def move(self, trap: int, to: int) -> None:
        """Move a trap from ``trap`` to ``to``, going back to before that changed what was seen.

        The numbers round either stone change, and so might ``to`` itself; the
        reasoning goes back to the start of the first round that saw any of them.
        """
        touched = {trap, to, *self.counted_by[trap], *self.counted_by[to]}
        seen = [self._round_of[cell] for cell in touched if self._round_of[cell] != UNSEEN]
        self.traps.discard(trap)
        self.traps.add(to)
        for cell in self.counted_by[trap]:
            self.energies[cell] -= 1
        for cell in self.counted_by[to]:
            self.energies[cell] += 1
        if seen:
            self._go_back(min(seen))

    # ----- going back -----

    def _begin(self) -> None:
        """Lay out what's known, and dissipate the first stone (round 0)."""
        self._begun = True
        self._round = 0
        for cell in self.known_traps:
            self._seal(cell)
        for cell in self.known_open:
            self._open(cell)
        self._open(self.first)

    def _snapshot(self) -> Snapshot:
        return (bytes(self.opened), bytes(self.sealed), self.safe_left, self.seals_left,
                frozenset(self.active))  # fmt: skip

    def _go_back(self, round_: int) -> None:
        """Put things as they were when round ``round_`` began (0: before anything)."""
        if round_ == 0:
            self.opened = bytearray(self.size)
            self.sealed = bytearray(self.size)
            self.safe_left = self.size - len(self.traps)
            self.seals_left = len(self.traps)
            self.active = set()
            self._dirty = set()
            self._round_of = [UNSEEN] * self.size
            self._rounds = []
            self._begun = False
            return
        opened, sealed, self.safe_left, self.seals_left, active = self._rounds[round_ - 1]
        self.opened, self.sealed, self.active = bytearray(opened), bytearray(sealed), set(active)
        self._dirty = set(self.active)  # (look at every number again)
        del self._rounds[round_ - 1 :]
        self._round_of = [UNSEEN if at >= round_ else at for at in self._round_of]

    # ----- what's known -----

    def _charged(self, cell: int) -> bool:
        return not (self.opened[cell] or self.sealed[cell])

    def _unknown(self, cell: int) -> list[int]:
        opened, sealed = (
            self.opened,
            self.sealed,
        )  # (inlined: dealing a zone calls it millions of times)
        return [n for n in self.neighbours[cell] if not (opened[n] or sealed[n])]

    def _need(self, cell: int) -> int:
        sealed = self.sealed
        return self.energies[cell] - sum(sealed[n] for n in self.neighbours[cell])

    def _open(self, start: int) -> None:
        waiting = deque([start])
        while waiting:
            cell = waiting.popleft()
            if not self._charged(cell):
                continue
            self.opened[cell] = 1
            self._round_of[cell] = self._round
            self.safe_left -= 1
            self._changed(cell)
            if self.energies[cell]:
                self.active.add(cell)
                self._dirty.add(cell)
            else:
                waiting.extend(self._unknown(cell))

    def _seal(self, cell: int) -> None:
        if self._charged(cell):
            self.sealed[cell] = 1
            self.seals_left -= 1
            self._changed(cell)

    def _changed(self, cell: int) -> None:
        """Note that the numbers round ``cell`` are worth another look."""
        opened = self.opened
        self._dirty.update(n for n in self.counted_by[cell] if opened[n])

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
        looking, self._dirty = self._dirty & self.active, set()
        for cell in looking:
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
        # (A charged stone is a trap not yet sealed or a safe one not yet dissipated, so with
        # no seals left the rest are safe. With as many seals left as stones, it's open.)
        if self.seals_left:
            return False
        return self._apply({c for c in range(self.size) if self._charged(c)}, set())
