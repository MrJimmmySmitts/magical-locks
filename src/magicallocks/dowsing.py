"""The traps a player could prove from the numbers in sight, for a dowsing rod (no toolkit).

A dowsing rod (:class:`~magicallocks.finds.Kind`) seals one trap along the edge
of what's dissipated, but only one the numbers shown already prove, so it saves
the player a step of reasoning and never tells them anything they couldn't
have worked out. It reasons as a player would, from what they see, not from the
traps it knows:

* **One number.** A number with as many unknown stones round it as the traps it
  still needs: they're all traps.
* **Two numbers.** Where two numbers share unknown stones, the first needs at
  least its traps less the second's in the stones the second doesn't count; if
  that's as many as those stones, they're all traps.

A stone is unknown if it's charged and not a trap the lock has shown (a solved
sector's). The player's own seals aren't trusted, as they may be wrong; a
stone whose number waits for a reset's traps tells nothing yet.
"""

from __future__ import annotations

from collections.abc import Iterable

from magicallocks.lock import Cell, Lock


def proven_traps(game: Lock, cells: Iterable[Cell]) -> set[Cell]:
    """Return the traps the numbers shown among ``cells`` prove, by one or two at a time."""
    known: dict[Cell, tuple[frozenset[Cell], int]] = {}  # a number: its unknowns, traps needed
    for cell in cells:
        if cell not in game.dissipated or not game.told(cell):
            continue
        around = list(game.counted(cell))
        unknown = frozenset(n for n in around if n not in game.dissipated and not game.revealed(n))
        if unknown:
            shown = sum(1 for n in around if game.revealed(n))
            known[cell] = (unknown, game.energy(cell) - shown)
    proven: set[Cell] = set()
    counting: dict[Cell, list[Cell]] = {}  # an unknown stone: the numbers that count it
    for cell, (unknown, need) in known.items():
        if need == len(unknown):
            proven |= unknown
        for stone in unknown:
            counting.setdefault(stone, []).append(cell)
    for cell, (unknown, need) in known.items():
        for other in {n for stone in unknown for n in counting[stone]} - {cell}:
            theirs, needs = known[other]
            only = unknown - theirs
            if only and need - needs == len(only):
                proven |= only
    return proven & game.traps  # (always all of them: a proof holds)


def nearest_trap(game: Lock, cells: Iterable[Cell], near: Cell) -> Cell | None:
    """Return the trap proven among ``cells`` nearest ``near``, not sealed yet (``None``: none)."""
    found = proven_traps(game, cells) - game.seals
    if not found:
        return None
    return min(found, key=lambda cell: ((cell[0] - near[0]) ** 2 + (cell[1] - near[1]) ** 2,
                                        cell))  # fmt: skip
