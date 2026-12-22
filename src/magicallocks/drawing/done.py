"""What's finished with in a lock of sectors, and how it's drawn: faded into the ground.

A number in a solved sector has nothing left to say, nor has the star on its traps, so they
fade: plain to see as done, and still there to read. But where no wall stops them, numbers
along a solved sector's edge count stones next door too. Those stay bright until that sector
is solved as well, as does a trap beside it (:func:`finished`).
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from weakref import WeakKeyDictionary

from sketchkit.palette import Palette, mix

from magicallocks.lock import Cell, Lock
from magicallocks.sectors import Sector

FADED = 0.65  # how much a finished number, stone or star fades into the ground

_known: WeakKeyDictionary[Lock, tuple[set[Sector], dict[Cell, bool]]] = WeakKeyDictionary()
"""Each lock's stones asked about since its solved sectors last changed (a paint asks of
thousands, many times a second)."""


def finished(game: Lock) -> Callable[[Cell], bool]:
    """Return what says whether a stone is finished with, for one drawing of ``game``.

    It is when its sector and every stone round it, or that its number counts, are in solved
    sectors. In a lock of one sector, nothing is: it's open, and seen as it was solved.
    """
    solved, sectors = game.solved, game.sectors
    if len(sectors) == 1 or not solved:
        return lambda _cell: False
    kept = _known.get(game)
    if kept is None or kept[0] != solved:
        kept = _known[game] = (set(solved), {})
    known, side = kept[1], sectors.side
    plain = type(game).counted is Lock.counted  # (a rune's numbers count further off)

    def done(cell: Cell) -> bool:
        if sectors.of(cell) not in solved:
            return False
        if plain and 0 < cell[0] % side < side - 1 and 0 < cell[1] % side < side - 1:
            return True  # (nothing round it is in another sector)
        found = known.get(cell)
        if found is None:
            round_it = {*game.counted(cell), *game.neighbours(cell)}
            found = known[cell] = all(sectors.of(each) in solved for each in round_it)
        return found

    return done


@functools.cache
def faded(colour: str, colours: Palette) -> str:
    """Return ``colour`` as it's drawn on what's finished with (worked out once)."""
    return mix(colour, colours.surface, FADED)
