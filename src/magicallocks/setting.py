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

A lock may also say what each number counts (``counts``, for the Vault of the
Ancients' altered sectors), and that a region holds a set share of the traps
(``heavy``, its guardian sectors). The quiet patch is then every stone round the
first and every stone its number counts, all dissipated at once, so a first
stone that shows no number still opens a patch. A trap moved while mending stays
in its region or out of it, so the share holds.

The randomness is the lock's own (seeded), so a seed always deals the same lock.
"""

from __future__ import annotations

import random
from collections.abc import Collection

from magicallocks.solver import Neighbours, Reasoner, neighbour_table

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
    counts: Neighbours | None = None,
    heavy: tuple[Collection[Cell], int] = ((), 0),
) -> frozenset[Cell]:
    """Return ``count`` new traps for a ``columns`` by ``rows`` lock touched at ``first``.

    None is on ``first`` or round it (or on what it counts), or on a known stone
    (``known_open`` dissipated, ``known_traps`` sealed), and the lock can be
    opened without a guess from what's known and ``first``. ``counts`` says what
    each stone's number counts; ``heavy`` is a region and how many of the
    ``count`` it holds (as many as fit).
    """
    start = first[0] + first[1] * columns
    patch = set(neighbour_table(columns, rows)[start])
    if counts is not None:
        patch |= set(counts[start])
    opened = {x + y * columns for x, y in known_open}
    if counts is not None:
        opened |= patch - {x + y * columns for x, y in known_traps}
    sealed = {x + y * columns for x, y in known_traps}
    taken = {start, *patch, *opened, *sealed}
    region = {x + y * columns for x, y in heavy[0]}
    spaces = [cell for cell in range(columns * rows) if cell not in taken]
    inside = [cell for cell in spaces if cell in region]
    outside = [cell for cell in spaces if cell not in region]
    held = min(heavy[1], len(inside), count)
    rest = min(count - held, len(outside))
    traps: set[int] = set()
    for _deal in range(DEALS):
        traps = set(chance.sample(inside, held)) | set(chance.sample(outside, rest))
        reasoner = Reasoner(columns, rows, traps | sealed, start, opened, sealed, counts)
        if _mend(chance, reasoner, traps, spaces, region):
            break
    return frozenset((cell % columns, cell // columns) for cell in traps)


def quiet_patch(columns: int, rows: int, first: Cell, counts: Neighbours) -> list[Cell]:
    """Return the stones dissipated with ``first``, the first touched where ``counts`` rules."""
    start = first[0] + first[1] * columns
    patch = set(neighbour_table(columns, rows)[start]) | set(counts[start])
    return [(cell % columns, cell // columns) for cell in sorted(patch)]


def _mend(
    chance: random.Random,
    reasoner: Reasoner,
    traps: set[int],
    spaces: list[int],
    region: Collection[int] = (),
) -> bool:
    """Move traps from where reasoning gets stuck until it opens the lock (changes ``traps``).

    A trap goes out of sight if there's room there; if not (stuck at the very
    end), anywhere but the quiet patch and what's known, and the reasoning goes
    back further. A safe stone that no number can count (shut in by traps and
    veiled stones, as in a zone's corner) is freed by moving a trap beside it, so
    the stone the trap leaves counts it.
    """
    for _move in range(MENDS):
        if reasoner.solve():
            return True
        border, unseen = reasoner.stuck()
        movable = [cell for cell in border if cell in traps]
        shut_in: set[int] = set()
        if not movable:  # (nothing it can see to move: safe stones only traps count)
            shut_in = {cell for cell in unseen if cell not in reasoner.traps}
            movable = sorted({c for cell in shut_in for c in reasoner.counted_by[cell]} & traps)
        if not movable:
            return False
        trap = chance.choice(movable)
        within = trap in region  # (a trap stays in its region, or out of it)
        free = [
            c for c in unseen
            if c not in reasoner.traps and c not in shut_in and (c in region) == within
        ] or [
            c for c in spaces
            if c not in reasoner.traps and c not in border and c not in shut_in
            and (c in region) == within
        ]  # fmt: skip
        if not free:
            return False
        to = chance.choice(free)
        traps.remove(trap)
        traps.add(to)
        reasoner.move(trap, to)
    return False
