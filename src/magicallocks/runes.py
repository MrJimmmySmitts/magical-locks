"""The Vault of the Ancients' altered sectors: what a number counts there (no toolkit).

Some sectors are marked with a rune, and their numbers count differently:

* **Cross** (:attr:`Rule.CROSS`): only the four stones straight beside it, no
  diagonals.
* **Veiled** (:attr:`Rule.VEILED`), resting for now (:data:`RESTING`): a third of
  its stones, in diagonal lines (:func:`veiled`), count nothing. Such a stone shows
  no number when dissipated,
  and spreads no further: what's round it is worked out from the numbers that
  are shown. (A sector veiled through would need a guess: its middle is out of
  reach of any number.)
* **Far-sight** (:attr:`Rule.FAR`): the 24 stones within two steps (the five by
  five round it), so a number may run to 24.
* **Timed** (:attr:`Rule.TIMED`): its numbers are plain, but once a stone in it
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


class Rule(Enum):
    """What an altered sector's numbers count."""

    CROSS = "cross"
    VEILED = "veiled"
    FAR = "far"
    TIMED = "timed"


RULES = (Rule.CROSS, Rule.VEILED, Rule.FAR, Rule.TIMED)
"""The altered rules, in the order they're dealt in (a resting one's sectors are plain)."""
RESTING = frozenset({Rule.VEILED})
"""The rules taken out of play for now: their sectors count as plain ones, in every vault.

(They're still laid out, then left plain, so the rest of a vault, begun before or
after, is laid out as ever.)"""
DEALT = tuple(rule for rule in RULES if rule not in RESTING)
"""The rules a vault's sectors are marked with: the rest, in turn."""
NAMES = {Rule.CROSS: "Cross", Rule.VEILED: "Veiled", Rule.FAR: "Far-sight", Rule.TIMED: "Timed"}
"""Each rule's name."""
TIMED_SECONDS = 90
"""How long a timed sector gives, from its first stone dissipated."""
TELLS = {
    Rule.CROSS: "Cross · numbers count only the four stones straight beside them",
    Rule.VEILED: "Veiled · a stone with a dot shows no number; read it from the numbers round",
    Rule.FAR: "Far-sight · numbers count every stone within two steps",
    Rule.TIMED: f"Timed · clear it within {TIMED_SECONDS} seconds of opening it, for a charm",
}
"""What each rule says, when its sector is first touched."""


def veiled(cell: Cell) -> bool:
    """Return whether ``cell`` would be veiled in a Veiled sector (a third, in diagonals)."""
    return (cell[0] + 2 * cell[1]) % 3 == 0


def reach(rule: Rule | None, cell: Cell = (1, 0)) -> tuple[Cell, ...]:
    """Return the steps (across, down) from ``cell`` to the stones its number counts."""
    if rule is Rule.VEILED and veiled(cell):
        return ()
    if rule is Rule.CROSS:
        return ((0, -1), (-1, 0), (1, 0), (0, 1))
    far = 2 if rule is Rule.FAR else 1
    steps = range(-far, far + 1)
    return tuple((dx, dy) for dy in steps for dx in steps if (dx, dy) != (0, 0))


def counted(cell: Cell, rule: Rule | None) -> Iterator[Cell]:
    """Yield the stones ``cell``'s number counts under ``rule`` (``None``: plain), in its zone."""
    x, y = cell
    left, top = x // ZONE * ZONE, y // ZONE * ZONE
    for dx, dy in reach(rule, cell):
        nx, ny = x + dx, y + dy
        if left <= nx < left + ZONE and top <= ny < top + ZONE:
            yield nx, ny


def counts_table(rules: Mapping[Cell, Rule]) -> Neighbours:
    """Return what each stone of a zone counts (by number in the zone), its sectors' ``rules``.

    ``rules`` gives the rule of each altered sector by its place in the zone
    (0 to 3 across and down); the rest are plain.
    """
    return _table(tuple(sorted((place, rule.value) for place, rule in rules.items())))


@cache
def _table(rules: tuple[tuple[Cell, str], ...]) -> Neighbours:
    by_place = {place: Rule(value) for place, value in rules}
    table = []
    for y in range(ZONE):
        for x in range(ZONE):
            rule = by_place.get((x // SECTOR, y // SECTOR))
            table.append(tuple(ny * ZONE + nx for nx, ny in counted((x, y), rule)))
    return tuple(table)
