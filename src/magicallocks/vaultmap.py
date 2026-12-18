"""The Vault of the Ancients' ground: its zones, and the sectors in each (no toolkit).

Shared by the vault's rules (:mod:`magicallocks.vault`) and what's hidden in it
(:mod:`magicallocks.finds`), so neither has to know the other to know where it is.
"""

from __future__ import annotations

from collections.abc import Iterator

Zone = tuple[int, int]  # (across, down), counted in zones
Sector = tuple[int, int]  # (across, down), counted in sectors

ZONE = 64
"""A zone's side, in stones: four sectors of 16."""
SECTOR = 16
"""A sector's side, in stones (a chest's size, as the big locks' are)."""
ZONES = 9
"""The vault's side, in zones (an odd number, so one is in the middle)."""
START: Zone = (ZONES // 2, ZONES // 2)
"""The zone open from the start: the middle one."""
SIDE = ZONE // SECTOR
"""A zone's side, in sectors."""


def every_zone() -> Iterator[Zone]:
    """Yield every zone, row by row."""
    for down in range(ZONES):
        for across in range(ZONES):
            yield across, down


def beside(zone: Zone) -> Iterator[Zone]:
    """Yield the zones beside ``zone``: above, below, left and right (not the corners)."""
    across, down = zone
    for near in ((across - 1, down), (across + 1, down), (across, down - 1), (across, down + 1)):
        if 0 <= near[0] < ZONES and 0 <= near[1] < ZONES:
            yield near


def zone_sectors(zone: Zone) -> Iterator[Sector]:
    """Yield the sectors of ``zone``, row by row."""
    for down in range(zone[1] * SIDE, (zone[1] + 1) * SIDE):
        for across in range(zone[0] * SIDE, (zone[0] + 1) * SIDE):
            yield across, down
