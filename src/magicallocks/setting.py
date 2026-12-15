"""Setting a lock's traps round the stone touched: a quiet patch, and no guess (no toolkit).

As in the old games that promised it:

* **The first stone is quiet.** No trap is set on it or round it, so it's a 0
  and dissipating it spreads across a patch.
* **No guessing.** The lock can be opened from there by reasoning alone
  (:class:`~magicallocks.solver.Reasoner`). Where the reasoning gets stuck, a
  trap beside the stuck border is moved out of sight, beyond it, and the
  reasoning picks up again from before it saw the change; a lock it can't mend
  in :data:`MENDS` moves is dealt afresh.

After a reset (:mod:`magicallocks.lock`) the traps left are dealt the same way,
on the next stone touched, round what the player knows: the cleared sectors'
stones and their sealed traps. None goes on a known stone, and the reasoning
starts from them as well as the quiet patch.

The randomness is the lock's own (seeded), so a seed always deals the same lock.
"""

from __future__ import annotations

import random
from collections.abc import Collection

from magicallocks.solver import Reasoner, neighbour_table

MENDS = 400  # trap moves to try on one deal before dealing again
DEALS = 6  # deals to try before taking the last as it is (none has needed it)

Cell = tuple[int, int]


def set_traps(  # noqa: PLR0917 - a lock's shape, its traps, and what's known
    chance: random.Random,
    columns: int,
    rows: int,
    count: int,
    first: Cell,
    known_open: Collection[Cell] = (),
    known_traps: Collection[Cell] = (),
) -> frozenset[Cell]:
    """Return ``count`` new traps for a ``columns`` by ``rows`` lock touched at ``first``.

    None is on ``first`` or round it, or on a known stone (``known_open``
    dissipated, ``known_traps`` sealed), and the lock can be opened without a
    guess from what's known and ``first``.
    """
    start = first[0] + first[1] * columns
    opened = {x + y * columns for x, y in known_open}
    sealed = {x + y * columns for x, y in known_traps}
    taken = {start, *neighbour_table(columns, rows)[start], *opened, *sealed}
    spaces = [cell for cell in range(columns * rows) if cell not in taken]
    count = min(count, len(spaces))
    traps: set[int] = set()
    for _deal in range(DEALS):
        traps = set(chance.sample(spaces, count))
        reasoner = Reasoner(columns, rows, traps | sealed, start, opened, sealed)
        if _mend(chance, reasoner, traps, spaces):
            break
    return frozenset((cell % columns, cell // columns) for cell in traps)


def _mend(chance: random.Random, reasoner: Reasoner, traps: set[int], spaces: list[int]) -> bool:
    """Move traps from where reasoning gets stuck until it opens the lock (changes ``traps``).

    A trap goes out of sight if there's room there; if not (stuck at the very
    end), anywhere but the quiet patch and what's known, and the reasoning goes
    back further.
    """
    for _move in range(MENDS):
        if reasoner.solve():
            return True
        border, unseen = reasoner.stuck()
        movable = [cell for cell in border if cell in traps]
        free = [cell for cell in unseen if cell not in reasoner.traps] or [
            cell for cell in spaces if cell not in reasoner.traps and cell not in border
        ]
        if not (movable and free):
            return False
        trap, to = chance.choice(movable), chance.choice(free)
        traps.remove(trap)
        traps.add(to)
        reasoner.move(trap, to)
    return False
