"""What the numbers in sight prove, a step at a time, to explain to a player (no toolkit).

:func:`proofs` works through a small lock as a player would, from what they can see: each
:class:`Proof` is a few stones shown to be traps, or safe, and the number (or two) that shows
it. Each may build on those before it. The player's seals aren't trusted, as they may be
wrong, and nor are the traps the lock knows: only what's been ``shown`` (a trap that went off).
"""

from __future__ import annotations

from collections.abc import Collection, Iterator
from dataclasses import dataclass

from magicallocks.lock import Cell, Lock


@dataclass(frozen=True)
class Proof:
    """Stones proved to be traps (``trap``) or safe, by ``number`` alone or with ``other``."""

    trap: bool
    cells: frozenset[Cell]
    number: Cell
    other: Cell | None = None

    @property
    def numbers(self) -> frozenset[Cell]:
        """Return the stones whose numbers prove it."""
        return frozenset({self.number} if self.other is None else {self.number, self.other})


def proofs(game: Lock, near: Cell, shown: Collection[Cell] = ()) -> Iterator[Proof]:
    """Yield all that's proved in ``game``, the simplest and nearest to ``near`` first."""
    numbers = sorted(game.dissipated, key=lambda cell: (_apart(cell, near), cell))
    around = {
        cell: frozenset(n for n in game.counted(cell) if n not in game.dissipated)
        for cell in numbers
    }
    numbers = [cell for cell in numbers if around[cell]]
    traps, safe = set(shown), set[Cell]()
    while True:
        needs = {
            cell: (around[cell] - traps - safe, game.energy(cell) - len(around[cell] & traps))
            for cell in numbers
        }
        proof = _by_one(needs) or _by_two(needs)
        if proof is None:
            return
        (traps if proof.trap else safe).update(proof.cells)
        yield proof


def opens(game: Lock, near: Cell) -> bool:
    """Return whether these proofs alone open ``game`` from here (it's played to the end)."""
    while not game.over:
        safe = [cell for proof in proofs(game, near) if not proof.trap for cell in proof.cells]
        if not safe:
            return False
        for cell in safe:
            game.dissipate(cell)
    return True


def _apart(a: Cell, b: Cell) -> int:
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


Needs = dict[Cell, tuple[frozenset[Cell], int]]
"""A number: the stones round it not known yet, and the traps among them."""


def _by_one(needs: Needs) -> Proof | None:
    for cell, (unknown, need) in needs.items():
        if unknown and need in {0, len(unknown)}:
            return Proof(need > 0, unknown, cell)
    return None


def _by_two(needs: Needs) -> Proof | None:
    for cell, (unknown, need) in needs.items():
        for other, (theirs, needed) in needs.items():
            only = unknown - theirs
            if not only or only == unknown:  # (none of its own, or none shared)
                continue
            if need - needed == len(only):
                return Proof(True, only, cell, other)
            if theirs <= unknown and need == needed:
                return Proof(False, only, cell, other)
    return None
