"""Setting a lock's traps round its first stone: a quiet patch, and no guess (no toolkit).

As in the old games that promised it:

* **The first stone is quiet.** No trap is set on it or round it, so it's a 0
  and dissipating it spreads across a patch.
* **No guessing.** The lock can be opened from there by reasoning alone
  (:class:`~magicallocks.solver.Reasoner`). Where the reasoning gets stuck, a
  trap beside the stuck border is moved out of sight, beyond it, and the lock
  tried again; a lock it can't mend in :data:`MENDS` moves is dealt afresh.

The randomness is the lock's own (seeded), so a seed always deals the same lock.
"""

from __future__ import annotations

import random

from magicallocks.solver import Reasoner, neighbour_table

MENDS = 400  # trap moves to try on one deal before dealing again
DEALS = 6  # deals to try before taking the last as it is (none has needed it)

Cell = tuple[int, int]


def set_traps(
    chance: random.Random, columns: int, rows: int, count: int, first: Cell
) -> frozenset[Cell]:
    """Return ``count`` traps for a ``columns`` by ``rows`` lock first touched at ``first``.

    None is on ``first`` or round it, and the lock can be opened without a guess.
    """
    start = first[0] + first[1] * columns
    quiet = {start, *neighbour_table(columns, rows)[start]}
    spaces = [cell for cell in range(columns * rows) if cell not in quiet]
    count = min(count, len(spaces))
    traps: set[int] = set()
    for _deal in range(DEALS):
        traps = set(chance.sample(spaces, count))
        if _mend(chance, columns, rows, traps, start=start, spaces=spaces):
            break
    return frozenset((cell % columns, cell // columns) for cell in traps)


def _mend(
    chance: random.Random,
    columns: int,
    rows: int,
    traps: set[int],
    *,
    start: int,
    spaces: list[int],
) -> bool:
    """Move traps from where reasoning gets stuck until it opens the lock (changes ``traps``).

    A trap goes out of sight if there's room there; if not (stuck at the very
    end), anywhere but the quiet patch, and the reasoning starts again anyway.
    """
    for _move in range(MENDS):
        reasoner = Reasoner(columns, rows, traps, start)
        if reasoner.solve():
            return True
        border, unseen = reasoner.stuck()
        movable = [cell for cell in border if cell in traps]
        free = [cell for cell in unseen if cell not in traps] or [
            cell for cell in spaces if cell not in traps and cell not in border
        ]
        if not (movable and free):
            return False
        traps.remove(chance.choice(movable))
        traps.add(chance.choice(free))
    return False
