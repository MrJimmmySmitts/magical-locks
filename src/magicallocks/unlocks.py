"""What the arcanist keeps between runs of The Hourglass: shards and crystals (no toolkit).

Each sector cleared in a run is a shard, kept whatever becomes of the run. Shards are
poured, as few at a time as you like, into the empty crystals of a jewellery box. An
unlock (:data:`UNLOCKS`) has a crystal for each time it can be had, filled one after the
other; a full one makes every later run start a little better. It's a short, capped list,
so a run is still won by playing it. Each is a :class:`~magicallocks.runrules.RunRule`, a class
of its own; how many shards each crystal holds is here too (:data:`COSTS`).

:class:`Glass` is what one arcanist has. All that's kept is the shards earned and those
poured into each unlock's crystals, so a crystal may be made smaller later (what's over
flows into the next, or comes back) but never bigger: that would empty a full one. Where
it's kept is :mod:`magicallocks.glasskeep`'s.
"""

from __future__ import annotations

from collections.abc import Mapping
from itertools import accumulate
from typing import TYPE_CHECKING, NamedTuple

from magicallocks.runcharms import CHARMS
from magicallocks.runrules import RunRule

if TYPE_CHECKING:
    from magicallocks.hourglass import Run

LONGER_SECONDS = 10
LONGER, HEART, SIGHT, POCKET, CARD = "longer", "heart", "sight", "pocket", "card"
COSTS: Mapping[str, tuple[int, ...]] = {
    LONGER: (5, 20, 45),
    SIGHT: (5, 15, 30),
    POCKET: (15, 30),
    HEART: (30, 80),
    CARD: (60,),
}
"""How many shards each unlock's crystals hold: the first, the second, ..."""
HOLDS = {key: sum(costs) for key, costs in COSTS.items()}
"""How many shards all of each unlock's crystals hold."""


class LongerGlass(RunRule):
    """More sand to start with."""

    def begun(self, run: Run) -> None:
        """Pour it."""
        run.turn_back(LONGER_SECONDS)


class FirstSight(RunRule):
    """A trap found in the first sector."""

    def finds(self, *, first: bool) -> int:
        """Return how many: one there, and none after."""
        return int(first)


class DeepPocket(RunRule):
    """A charm to start with: the first of those not carried yet."""

    def begun(self, run: Run) -> None:
        """Put it in the pouch."""
        held = run.pouch.held
        held[next(charm for charm in CHARMS if not held[charm])] += 1


class StoutHeart(RunRule):
    """A life more to start with."""

    def begun(self, run: Run) -> None:
        """Give it."""
        run.more_lives(1)


class FourthCard(RunRule):
    """An upgrade more to pick from at each level."""

    def begun(self, run: Run) -> None:
        """Offer it."""
        run.cards += 1


def _unlock(kind: type[RunRule], key: str, name: str, text: str) -> RunRule:
    return kind(key, name, text, most=len(COSTS[key]))


UNLOCKS: tuple[RunRule, ...] = (
    _unlock(LongerGlass, LONGER, "Longer glass", f"{LONGER_SECONDS} seconds more to start with"),
    _unlock(FirstSight, SIGHT, "First sight", "A trap found for you in the first sector"),
    _unlock(DeepPocket, POCKET, "Deep pocket", "A charm to start with"),
    _unlock(StoutHeart, HEART, "Stout heart", "One life more to start with"),
    _unlock(FourthCard, CARD, "Fourth card", "Four upgrades to pick from at each level"),
)
"""The unlocks, in the order they're shown."""


class Crystal(NamedTuple):
    """One crystal: the shards in it, and how many it holds."""

    shards: float  # (part of one only while it's shown filling)
    holds: int

    @property
    def full(self) -> bool:
        """Return whether it's full."""
        return self.shards >= self.holds


def crystals_in(key: str, shards: float) -> tuple[Crystal, ...]:
    """Return the unlock ``key``'s crystals with ``shards`` in all, in the order they fill."""
    crystals = []
    for holds in COSTS[key]:
        crystals.append(Crystal(min(shards, holds), holds))
        shards = max(shards - holds, 0)
    return tuple(crystals)


class Glass:
    """The shards an arcanist has earned, and those poured into each unlock's crystals."""

    def __init__(self, earned: int = 0, filled: Mapping[str, int] | None = None) -> None:
        """Start from what's kept (``filled``: known unlocks only, no more than they hold)."""
        self.earned = earned
        self.filled = {
            key: min(count, HOLDS[key])
            for key, count in (filled or {}).items()
            if key in HOLDS and count > 0
        }

    @property
    def shards(self) -> int:
        """Return the shards left to pour."""
        return max(self.earned - sum(self.filled.values()), 0)

    def times(self, key: str) -> int:
        """Return how many of the unlock ``key``'s crystals are full."""
        return sum(total <= self.filled.get(key, 0) for total in accumulate(COSTS[key]))

    @property
    def rules(self) -> tuple[RunRule, ...]:
        """Return the unlocks in force in every run from now: one for each full crystal."""
        return tuple(each for each in UNLOCKS for _ in range(self.times(each.key)))

    def crystals(self, key: str) -> tuple[Crystal, ...]:
        """Return the unlock ``key``'s crystals, in the order they fill."""
        return crystals_in(key, self.filled.get(key, 0))

    def filling(self, key: str) -> Crystal | None:
        """Return the crystal of ``key`` that fills next (``None``: they're all full)."""
        return next((crystal for crystal in self.crystals(key) if not crystal.full), None)

    def fill(self, key: str, shards: int) -> int:
        """Pour up to ``shards`` into ``key``'s crystals; return how many went in.

        No more go in than there are to pour or than they've room for (and none into an
        unlock there isn't).
        """
        room = HOLDS.get(key, 0) - self.filled.get(key, 0)
        poured = max(min(shards, room, self.shards), 0)
        if poured:
            self.filled[key] = self.filled.get(key, 0) + poured
        return poured
