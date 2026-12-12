"""The arcanist's progress on their own: experience from locks opened, and levels (no toolkit).

Each lock opened earns experience by its size (:data:`XP`), so a bigger lock
teaches more; a trap going off earns nothing. Levels come from experience
alone: level ``n`` takes :func:`xp_for` it, each level a little further than
the last, up to the level that opens the sanctum (:data:`TOP`).
"""

from __future__ import annotations

from dataclasses import dataclass

from magicallocks.levels import OPENS
from magicallocks.lock import Size

XP = {Size.PADLOCK: 1, Size.CHEST: 3, Size.DOOR: 8, Size.VAULT: 15, Size.SANCTUM: 30}
"""The experience opening a lock of each size earns."""
STEP = 3  # level 2 takes 3, level 3 6 more, level 4 9 more, ...
TOP = max(OPENS.values())
"""The highest level: every size open (more would change nothing)."""


def xp_for(level: int) -> int:
    """Return the experience it takes to reach ``level`` (none for level 1 or below)."""
    steps = max(min(level, TOP) - 1, 0)
    return STEP * steps * (steps + 1) // 2


def level_for(xp: int) -> int:
    """Return the level ``xp`` experience reaches."""
    level = 1
    while level < TOP and xp >= xp_for(level + 1):
        level += 1
    return level


@dataclass(frozen=True)
class Progress:
    """Where the arcanist is: their experience, level, and how far into the next."""

    xp: int

    @property
    def level(self) -> int:
        """Return the level the experience reaches."""
        return level_for(self.xp)

    @property
    def top(self) -> bool:
        """Return whether the arcanist is at the highest level."""
        return self.level >= TOP

    @property
    def into(self) -> tuple[int, int]:
        """Return (experience into this level, what the next takes); (0, 0) at the top."""
        if self.top:
            return 0, 0
        start = xp_for(self.level)
        return self.xp - start, xp_for(self.level + 1) - start
