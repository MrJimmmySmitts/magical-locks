"""The Vault of the Ancients' altered sectors: what a number counts there (no toolkit).

Some sectors are marked with a rune, and their numbers count differently:

* **Cross** (:attr:`Rune.CROSS`): only the four stones straight beside it, no
  diagonals.
* **Veiled** (:attr:`Rune.VEILED`), resting for now (:data:`RESTING`): a third of
  its stones, in diagonal lines (:func:`veiled`), count nothing. Such a stone shows
  no number when dissipated,
  and spreads no further: what's round it is worked out from the numbers that
  are shown. (A sector veiled through would need a guess: its middle is out of
  reach of any number.)
* **Far-sight** (:attr:`Rune.FAR`): the 24 stones within two steps (the five by
  five round it), so a number may run to 24.
* **Timed** (:attr:`Rune.TIMED`): its numbers are plain, but once a stone in it
  is dissipated, it must be solved within :data:`TIMED_SECONDS` (in Standard and
  Hardcore; Zen has no clock), or it costs its zone a life, as a trap would.
  Solved in time, it gives a charm.

Every other stone counts the eight round it. A number never counts past its
zone's walls. :func:`counts_table` turns a zone's runes into the table the
dealer and the reasoner use (:mod:`magicallocks.solver`), so the dealer deals
only zones that open by reasoning, runes and all.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from enum import Enum
from functools import cache

from magicallocks.vaultmap import SECTOR, ZONE

Cell = tuple[int, int]
Neighbours = tuple[tuple[int, ...], ...]


class Rune(Enum):
    """What an altered sector's numbers count."""

    CROSS = "cross"
    VEILED = "veiled"
    FAR = "far"
    TIMED = "timed"


RUNES = (Rune.CROSS, Rune.VEILED, Rune.FAR, Rune.TIMED)
"""The runes, in the order they're dealt in (a resting one's sectors are plain)."""
RESTING = frozenset({Rune.VEILED})
"""The runes taken out of play for now: their sectors count as plain ones, in every vault.

(They're still laid out, then left plain, so the rest of a vault, begun before or
after, is laid out as ever.)"""
DEALT = tuple(rune for rune in RUNES if rune not in RESTING)
"""The runes a vault's sectors are marked with: the rest, in turn."""
NAMES = {Rune.CROSS: "Cross", Rune.VEILED: "Veiled", Rune.FAR: "Far-sight", Rune.TIMED: "Timed"}
"""Each rune's name."""
TIMED_SECONDS = 90
"""How long a timed sector gives, from its first stone dissipated."""
TELLS = {
    Rune.CROSS: "Cross · numbers count only the four stones straight beside them",
    Rune.VEILED: "Veiled · a stone with a dot shows no number; read it from the numbers round",
    Rune.FAR: "Far-sight · numbers count every stone within two steps",
    Rune.TIMED: f"Timed · clear it within {TIMED_SECONDS} seconds of opening it, for a charm",
}
"""What each rune says, when its sector is first touched."""


def veiled(cell: Cell) -> bool:
    """Return whether ``cell`` would be veiled in a Veiled sector (a third, in diagonals)."""
    return (cell[0] + 2 * cell[1]) % 3 == 0


def reach(rune: Rune | None, cell: Cell = (1, 0)) -> tuple[Cell, ...]:
    """Return the steps (across, down) from ``cell`` to the stones its number counts."""
    if rune is Rune.VEILED and veiled(cell):
        return ()
    if rune is Rune.CROSS:
        return ((0, -1), (-1, 0), (1, 0), (0, 1))
    far = 2 if rune is Rune.FAR else 1
    steps = range(-far, far + 1)
    return tuple((dx, dy) for dy in steps for dx in steps if (dx, dy) != (0, 0))


def counted(cell: Cell, rune: Rune | None) -> Iterator[Cell]:
    """Yield the stones ``cell``'s number counts under ``rune`` (``None``: plain), in its zone."""
    x, y = cell
    left, top = x // ZONE * ZONE, y // ZONE * ZONE
    for dx, dy in reach(rune, cell):
        nx, ny = x + dx, y + dy
        if left <= nx < left + ZONE and top <= ny < top + ZONE:
            yield nx, ny


def counts_table(runes: Mapping[Cell, Rune]) -> Neighbours:
    """Return what each stone of a zone counts (by number in the zone), its sectors' ``runes``.

    ``runes`` gives the rune of each altered sector by its place in the zone
    (0 to 3 across and down); the rest are plain.
    """
    return _table(tuple(sorted((place, rune.value) for place, rune in runes.items())))


@cache
def _table(runes: tuple[tuple[Cell, str], ...]) -> Neighbours:
    by_place = {place: Rune(value) for place, value in runes}
    table = []
    for y in range(ZONE):
        for x in range(ZONE):
            rune = by_place.get((x // SECTOR, y // SECTOR))
            table.append(tuple(ny * ZONE + nx for nx, ny in counted((x, y), rune)))
    return tuple(table)
