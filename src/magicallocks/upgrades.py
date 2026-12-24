"""The upgrades a run of The Hourglass offers at each level: one of three (no toolkit).

The upgrades, how often each comes up, and the levels they come at are arcadekit's
(:mod:`arcadekit.upgrades`), as Plop's are. Each is on one of four paths (:class:`Path`):
sand, lives, hints, and bargains, each good with a catch. An offer is a card from each of
three paths, so a pick is a choice of what sort of run to have, and a bargain is never the
only thing to take.

Each is a :class:`~magicallocks.runrules.RunRule`, a class of its own with its numbers beside
it, which says what it does at a run's moments. For a new one, add its class, and itself to its
path. :class:`Taken` is what a run has taken, and all that's in force in it. Every number is
tuned by playing.
"""

from __future__ import annotations

import random
from collections.abc import Iterable
from enum import Enum
from typing import TYPE_CHECKING

from arcadekit.growth import Levels
from arcadekit.rules import Rules
from arcadekit.upgrades import OFFERED, Rarity, Upgrades

from magicallocks.lock import Cell
from magicallocks.runrules import Bearer, RunRule

if TYPE_CHECKING:
    from magicallocks.hourglass import Run

RUN_LEVELS = Levels(step=18, top=99)
"""A run's level curve: level 2 at 18 experience, 3 at 54, 4 at 108..."""


class Path(Enum):
    """The kinds of upgrade."""

    SAND = "sand"
    LIVES = "lives"
    HINTS = "hints"
    BARGAIN = "bargain"


FULL, RICH, STILL, LAST = "full", "rich", "still", "last"
SPARE, MEND, LUCK = "spare", "mend", "luck"
EYE, WIDE = "eye", "wide"
RESTLESS, DEEP, HUNGRY = "restless", "deep", "hungry"

# ----- sand -----

FULL_SECONDS = 20


class FullGlass(RunRule):
    """More sand, at once."""

    def taken(self, by: Bearer) -> None:
        """Turn it back."""
        by.turn_back(FULL_SECONDS)


RICHER = 10  # in a hundred


class GoldenSand(RunRule):
    """More sand from every sector."""

    def more_sand(self) -> int:
        """Return how much more."""
        return RICHER


STILL_SECONDS = 3


class HeldBreath(RunRule):
    """The sand stands still in each new sector."""

    def dealt(self, run: Run, cell: Cell, chance: random.Random) -> None:
        """Hold it."""
        del cell, chance
        run.hold_sand(STILL_SECONDS)


LAST_SECONDS = 30


class LastGrains(RunRule):
    """Sand turned back as it runs out, once for each taken."""

    def saves(self, run: Run) -> bool:
        """Turn it back, unless they're all used."""
        if run.saved >= run.taken.times(LAST):
            return False
        run.use_last_grains(LAST_SECONDS)
        return True


# ----- lives -----


class SpareLife(RunRule):
    """A life more."""

    def taken(self, by: Bearer) -> None:
        """Give it."""
        by.more_lives(1)


MENDED_EVERY = 8  # sectors cleared


class Mending(RunRule):
    """A lost life back, every so many sectors."""

    def cleared(self, run: Run) -> None:
        """Give it back, if it's time."""
        if len(run.solved) % MENDED_EVERY == 0:
            run.mend()


LUCK_CHANCE = 50  # in a hundred


class CharmedLife(RunRule):
    """A trap may cost nothing."""

    def spares(self, run: Run) -> bool:
        """Return whether this one does (from the run's seed: it replays)."""
        chance = random.Random(f"{run.seed}:luck:{len(run.locked)}")  # noqa: S311 - a game
        return chance.randrange(100) < LUCK_CHANCE


# ----- hints -----


class KeenEye(RunRule):
    """A trap found in each new sector."""

    def finds(self, *, first: bool) -> int:
        """Return how many: one."""
        del first
        return 1


class SecondOpening(RunRule):
    """A second patch opened in each new sector."""

    def dealt(self, run: Run, cell: Cell, chance: random.Random) -> None:
        """Open it."""
        run.open_second(cell, chance)


# ----- bargains: each good with a catch -----

HASTE = 10  # in a hundred


class RestlessHeart(RunRule):
    """More lives, but faster sand."""

    def taken(self, by: Bearer) -> None:
        """Give them."""
        by.more_lives(2)

    def haste(self) -> int:
        """Return how much faster."""
        return HASTE


DEEP_SECONDS = 40
DEEP_TRAPS = 3


class DeepGlass(RunRule):
    """More sand at once, but more traps in each new sector."""

    def taken(self, by: Bearer) -> None:
        """Turn it back."""
        by.turn_back(DEEP_SECONDS)

    def more_traps(self) -> int:
        """Return how many more."""
        return DEEP_TRAPS


HUNGER = 50  # in a hundred


class HungryMind(RunRule):
    """More experience, but faster sand."""

    def more_xp(self) -> int:
        """Return how much more."""
        return HUNGER

    def haste(self) -> int:
        """Return how much faster."""
        return HASTE


RARE = Rarity.RARE
PATHS: dict[Path, tuple[RunRule, ...]] = {
    Path.SAND: (
        FullGlass(FULL, "Full glass", f"{FULL_SECONDS} seconds more, now", most=99),
        GoldenSand(RICH, "Golden sand", "A tenth more time from every sector", most=3),
        HeldBreath(STILL, "Held breath",
                f"The sand stands still for {STILL_SECONDS} seconds in each new sector", most=2),
        LastGrains(LAST, "Last grains", f"Once, {LAST_SECONDS} seconds more as the sand runs out",
                RARE, most=2),
    ),
    Path.LIVES: (
        SpareLife(SPARE, "Spare life", "One life more", most=3),
        Mending(MEND, "Mending", f"A lost life back every {MENDED_EVERY} sectors", RARE),
        CharmedLife(LUCK, "Charmed life", "Half the time, a trap costs no life", RARE),
    ),
    Path.HINTS: (
        KeenEye(EYE, "Keen eye", "A trap is found for you in each new sector", most=3),
        SecondOpening(WIDE, "Second opening", "Each new sector opens a second patch", RARE),
    ),
    Path.BARGAIN: (
        RestlessHeart(RESTLESS, "Restless heart",
                f"Two lives more, but the sand falls {HASTE}% faster", most=2),
        DeepGlass(DEEP, "Deep glass",
                f"{DEEP_SECONDS} seconds more now, but {DEEP_TRAPS} more traps in each new sector",
                most=2),
        HungryMind(HUNGRY, "Hungry mind",
                f"Half as much XP again, but the sand falls {HASTE}% faster", most=2),
    ),
}  # fmt: skip
"""Each path's upgrades."""
BY_KEY = {each.key: each for path in PATHS.values() for each in path}


class Taken:
    """The upgrades a run has taken, and all the rules in force in it."""

    def __init__(self, begun_with: Iterable[RunRule] = ()) -> None:
        """Start with none taken, and those the run's ``begun_with`` in force."""
        self.upgrades = Upgrades.of(BY_KEY.values())
        self.rules: Rules[RunRule] = Rules(begun_with)

    def take(self, key: str) -> RunRule:
        """Take the upgrade ``key`` once more: it's in force from now; return it."""
        self.upgrades.take(key)
        self.rules = Rules((*self.rules, BY_KEY[key]))
        return BY_KEY[key]

    def times(self, key: str) -> int:
        """Return how many times the upgrade ``key`` has been taken."""
        return self.upgrades.count(key)

    def offer(self, chance: random.Random, count: int = OFFERED) -> tuple[RunRule, ...]:
        """Return a card from each of ``count`` paths with one left to take, drawn by rarity."""
        cards: list[RunRule] = []
        for path in PATHS.values():
            pool = {each.key: each for each in path}
            drawn = Upgrades(dict(pool), self.upgrades.taken).offer(chance, 1)
            cards += (pool[each.key] for each in drawn)
        return tuple(chance.sample(cards, min(count, len(cards))))
