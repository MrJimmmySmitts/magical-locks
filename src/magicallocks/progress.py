"""The arcanist's progress on their own: experience from locks opened, and levels (no toolkit).

Each lock opened earns experience by its size (:data:`XP`), so a bigger lock
teaches more; a lock opened in Zen, where traps cost nothing, earns half
(:func:`xp_earned`); a lock that stays shut earns nothing. Levels come from experience
alone: level ``n`` takes :func:`xp_for` it, each level a little further than
the last, up to :data:`TOP`. The level is the arcanist's own measure of how far
they've come; the locks opened, not the level, open bigger sizes
(:mod:`magicallocks.levels`).
"""

from __future__ import annotations

from dataclasses import dataclass

from magicallocks.lock import Size
from magicallocks.modes import Mode

XP = {
    Size.TRINKET: 1,
    Size.PADLOCK: 1,
    Size.COFFER: 2,
    Size.CHEST: 3,
    Size.STRONGBOX: 5,
    Size.DOOR: 8,
    Size.VAULT: 15,
    Size.RELIQUARY: 22,
    Size.SANCTUM: 30,
    Size.CITADEL: 60,
    Size.LABYRINTH: 120,
    Size.ARCHIVE: 240,
    Size.ANCIENTS: 4800,  # (twenty-seven archives' stones; twenty archives' worth)
}
"""The experience opening a lock of each size earns (in Standard or Hardcore)."""
STEP = 3  # level 2 takes 3, level 3 6 more, level 4 9 more, ...
TOP = 20
"""The highest level."""


def xp_earned(size: Size, mode: Mode) -> int:
    """Return what a lock of ``size`` opened in ``mode`` earns (Zen: half, at least 1)."""
    return max(XP[size] // 2, 1) if mode is Mode.ZEN else XP[size]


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
