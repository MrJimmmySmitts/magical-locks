"""The upgrades a run of The Hourglass offers at each level: one of three (no toolkit).

The upgrades, how often each comes up, and the levels they come at are arcadekit's
(:mod:`arcadekit.upgrades`), as Plop's are. Each is on one of four paths (:class:`Path`):
sand, lives, hints, and bargains, each good with a catch. An offer is a card from each of
three paths, so a pick is a choice of what sort of run to have, and a bargain is never the
only thing to take.

:class:`Taken` is what a run has taken, and what that comes to: how fast its sand falls, how
much a sector turns back, and so on. The run (:mod:`magicallocks.hourglass`) does the rest.
Every number is tuned by playing: they're the constants here.
"""

from __future__ import annotations

import random
from enum import Enum

from arcadekit.growth import Levels
from arcadekit.upgrades import OFFERED, Rarity, Upgrade, Upgrades

RUN_LEVELS = Levels(step=18, top=99)
"""A run's level curve: level 2 at 18 experience, 3 at 54, 4 at 108..."""
FULL_SECONDS = 20  # a full glass, at once
RICHER = 10  # in a hundred: more sand from each sector
STILL_SECONDS = 3  # the sand stands still, in each new sector
LAST_SECONDS = 30  # turned back as the sand runs out, once
MENDED_EVERY = 8  # sectors cleared for a life back
TRAP_COSTS = 30  # seconds a trap takes, in place of a life
HASTE = 10  # in a hundred: how much faster a bargain makes the sand fall
DEEP_SECONDS = 40  # a deep glass, at once
DEEP_TRAPS = 3  # and more traps for it, in each sector not touched yet
HUNGER = 50  # in a hundred: more experience


class Path(Enum):
    """The kinds of upgrade."""

    SAND = "sand"
    LIVES = "lives"
    HINTS = "hints"
    BARGAIN = "bargain"


FULL, RICH, STILL, LAST = "full", "rich", "still", "last"
SPARE, MEND, TOLL = "spare", "mend", "toll"
EYE, WIDE = "eye", "wide"
RESTLESS, DEEP, HUNGRY = "restless", "deep", "hungry"

RARE = Rarity.RARE
PATHS = {
    Path.SAND: (
        Upgrade(FULL, "Full glass", f"{FULL_SECONDS} seconds more, now", most=99),
        Upgrade(RICH, "Golden sand", "A tenth more time from every sector", most=3),
        Upgrade(STILL, "Held breath",
                f"The sand stands still for {STILL_SECONDS} seconds in each new sector", most=2),
        Upgrade(LAST, "Last grains", f"Once, {LAST_SECONDS} seconds more as the sand runs out",
                RARE, most=2),
    ),
    Path.LIVES: (
        Upgrade(SPARE, "Spare life", "One life more", most=3),
        Upgrade(MEND, "Mending", f"A lost life back every {MENDED_EVERY} sectors", RARE),
        Upgrade(TOLL, "Sand for blood",
                f"A trap takes {TRAP_COSTS} seconds, not a life, while there's that much sand",
                RARE),
    ),
    Path.HINTS: (
        Upgrade(EYE, "Keen eye", "A trap is found for you in each new sector", most=3),
        Upgrade(WIDE, "Second opening", "Each new sector opens a second patch", RARE),
    ),
    Path.BARGAIN: (
        Upgrade(RESTLESS, "Restless heart",
                f"Two lives more, but the sand falls {HASTE}% faster", most=2),
        Upgrade(DEEP, "Deep glass",
                f"{DEEP_SECONDS} seconds more now, but {DEEP_TRAPS} more traps in each new sector",
                most=2),
        Upgrade(HUNGRY, "Hungry mind",
                f"Half as much XP again, but the sand falls {HASTE}% faster", most=2),
    ),
}  # fmt: skip
"""Each path's upgrades."""


class Taken:
    """The upgrades a run has taken, and what they come to."""

    def __init__(self) -> None:
        """Start with none."""
        self.upgrades = Upgrades.of(each for path in PATHS.values() for each in path)

    def times(self, key: str) -> int:
        """Return how many times the upgrade ``key`` has been taken."""
        return self.upgrades.count(key)

    def offer(self, chance: random.Random) -> tuple[Upgrade, ...]:
        """Return a card from each of three paths that has one left to take, drawn by rarity."""
        cards = []
        for path in PATHS.values():
            pool = {each.key: each for each in path}
            cards += Upgrades(pool, self.upgrades.taken).offer(chance, 1)
        return tuple(chance.sample(cards, min(OFFERED, len(cards))))

    @property
    def haste(self) -> int:
        """Return how much faster the sand falls, in a hundred."""
        return HASTE * (self.times(RESTLESS) + self.times(HUNGRY))

    @property
    def richer(self) -> int:
        """Return how much more sand a sector turns back, in a hundred."""
        return RICHER * self.times(RICH)

    @property
    def hunger(self) -> int:
        """Return how much more experience a sector pays, in a hundred."""
        return HUNGER * self.times(HUNGRY)

    @property
    def more_traps(self) -> int:
        """Return how many more traps a new sector holds."""
        return DEEP_TRAPS * self.times(DEEP)
