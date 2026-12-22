"""The Hourglass: a run against the clock, outward from the middle (no toolkit).

A :class:`Run` is a lock in walled sectors of :data:`SIDE` by :data:`SIDE` stones, each a
small lock of its own: its numbers count only what's inside its walls, its traps are dealt
on its first touch (that touch opens a quiet patch, and no guess is needed), and only the
middle one is uncovered at the start. A sector cleared uncovers the four beside it. The
further out a sector is, the more traps it holds (:func:`traps_in`), so the way to go is the
player's choice: easy sectors, or rich ones.

* **The sand** (:attr:`Run.sand`) runs from the first touch. A sector cleared turns some
  back, more for more traps, a little less each time (:func:`sand_for`), so every run ends.
* **Lives**: a trap costs one, and is sealed for good; play goes on where it was.
* **Experience**: a sector cleared pays its traps. (Never a seal: that would tell the
  player it was right.) Each level offers three upgrades (:mod:`magicallocks.upgrades`), and
  the run stands still until one is taken.
* **Gifts**: a sector cleared gives a charm to carry, or a little sand or a life at once
  (:mod:`magicallocks.runcharms`).
* **Unlocks**: what's been bought with the shards of earlier runs
  (:mod:`magicallocks.unlocks`) starts this one better.

The run ends with the last life or the last grain, and its score is the sectors cleared.
Its numbers are tuned by playing: they're the constants here.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Hashable, Iterator
from dataclasses import dataclass

from arcadekit.core import STEPS_A_SECOND
from arcadekit.upgrades import OFFERED, Climb, Upgrade

from magicallocks import upgrades as up
from magicallocks.lock import NEWS_STEPS, Cell
from magicallocks.modes import Mode
from magicallocks.runcharms import (
    BONUS_SECONDS,
    BONUS_XP,
    CHARMS,
    GIFTS,
    Bonus,
    Gift,
    Moment,
    Pouch,
    RunCharms,
    RunNews,
)
from magicallocks.sectors import Sector
from magicallocks.setting import set_traps
from magicallocks.unlocks import CARD, HEART, LONGER, LONGER_SECONDS, POCKET, SIGHT, Glass

SIDE = 10  # a sector's side, in stones
ACROSS = 21  # sectors each way: ten out from the middle, past where the traps are thickest
MIDDLE: Sector = (ACROSS // 2, ACROSS // 2)
LIVES = 3
START_SECONDS = 60
SECTOR_SECONDS = 20  # turned back by any sector cleared
TRAP_SECONDS = 2  # and by each trap in it
FADE = 0.96  # what a sector turns back, against the one before
TRAP_NEWS_STEPS = 7 * STEPS_A_SECOND // 10  # how long a trap's note shows: it's in the way
LOW_SECONDS = 20  # a warning, as the sand runs down to this
FEWEST = 10  # traps in the middle sector (its hundred stones: so many in a hundred)
THICKER = 2  # more traps for each step out from the middle
MOST = 28  # traps in the furthest sectors
THICKEST = 30  # with a bargain's on top: past about 32 they clump in blocks, never worked out


@dataclass(frozen=True)
class Shape:
    """The run's lock, as a :class:`~magicallocks.lock.Shape`: every sector there could be."""

    key: str = "hourglass"
    label: str = "The Hourglass"
    columns: int = ACROSS * SIDE
    rows: int = ACROSS * SIDE
    traps: int = 0  # (dealt sector by sector)
    sector: int = SIDE


HOURGLASS = Shape()
"""The run's shape: its key is its variant's."""


def steps_out(sector: Sector) -> int:
    """Return how many sectors ``sector`` is from the middle, walking."""
    return abs(sector[0] - MIDDLE[0]) + abs(sector[1] - MIDDLE[1])


def traps_in(sector: Sector) -> int:
    """Return how many traps ``sector`` holds: more, the further out it is."""
    return min(FEWEST + THICKER * steps_out(sector), MOST)


def sand_for(traps: int, cleared: int) -> int:
    """Return the seconds a sector of ``traps`` turns back, after ``cleared`` before it."""
    return round((SECTOR_SECONDS + TRAP_SECONDS * traps) * FADE**cleared)


class Run(RunCharms):
    """One run of The Hourglass."""

    def __init__(self, seed: int, glass: Glass | None = None) -> None:
        """Start with the sand full, still, and only the middle sector uncovered.

        ``glass`` is what the arcanist has unlocked (``None``: nothing).
        """
        super().__init__(seed, HOURGLASS, None, Mode.STANDARD)
        glass = glass or Glass()
        self.lives: int = LIVES + glass.times(HEART)
        self.most = self.lives  # the lives a mending can bring it back to
        seconds = START_SECONDS + LONGER_SECONDS * glass.times(LONGER)
        self.sand = seconds * STEPS_A_SECOND  # left, in steps
        self.first_sight = glass.times(SIGHT)  # traps found in the first sector
        self.cards = OFFERED + glass.times(CARD)  # upgrades to pick from
        self.climb = Climb(up.RUN_LEVELS)
        self.level_ups = 0  # not yet picked for
        self.uncovered: set[Sector] = {MIDDLE}
        self.dealt: dict[Sector, int] = {}  # and how many traps each was dealt
        self._counts: dict[Cell, int] = {}  # each number, worked out as its sector's dealt
        self.locked: set[Cell] = set()  # traps that went off: sealed for good
        self.here = MIDDLE  # the sector last touched: its traps left show
        self.touched: Cell = (0, 0)  # the stone
        self.pouch = Pouch()
        for charm in CHARMS[: glass.times(POCKET)]:
            self.pouch.held[charm] += 1
        self.taken = up.Taken()
        self.offered: tuple[Upgrade, ...] = ()  # to pick from: the run waits for it
        self.still = 0  # steps the sand stands still for
        self.saved = 0  # the last grains used
        self.cleared_one: Callable[[], None] = lambda: None  # told of each sector cleared
        self._haste = 0  # hundredths of a step the sand is owed, falling faster
        self._said: tuple[RunNews, int] | None = None  # what happened, and when

    # ----- what the UI reads -----

    @property
    def most_lives(self) -> int:
        """Return the lives a run started with, and those its upgrades added."""
        return self.most

    @property
    def level(self) -> int:
        """Return the level reached in this run."""
        return self.climb.progress.level

    @property
    def seconds_left(self) -> int:
        """Return the whole seconds of sand left, rounded up (0 only once it's out)."""
        return -(-self.sand // STEPS_A_SECOND)

    @property
    def traps_left(self) -> int:
        """Return the traps in the sector last touched, less the seals placed there."""
        sealed = sum(1 for cell in self.sectors.cells(self.here) if cell in self.seals)
        return self.traps_at(self.here) - sealed

    @property
    def news(self) -> RunNews | None:
        """Return what just happened (``None``: nothing lately, or the run is over)."""
        if self._said is None or self.over:
            return None
        news, when = self._said
        shown = TRAP_NEWS_STEPS if news.trap else NEWS_STEPS
        return news if self.ticks - when < shown else None

    def look(self) -> Hashable:
        """Return all the drawing shows (not the sand: that's the time figure's)."""
        return (
            super().look(), len(self.uncovered), len(self.dealt), len(self.locked),
            self.taken.more_traps,
        )  # fmt: skip

    def traps_at(self, sector: Sector) -> int:
        """Return how many traps ``sector`` holds: as dealt, or as it would be now."""
        dealt = self.dealt.get(sector)
        if dealt is not None:
            return dealt
        return min(traps_in(sector) + self.taken.more_traps, THICKEST)

    def armed_at(self, cell: Cell) -> bool:
        """Return whether the traps of ``cell``'s sector are dealt."""
        return self.sectors.of(cell) in self.dealt

    def revealed(self, cell: Cell) -> bool:
        """Return whether ``cell`` is a trap shown: its sector's cleared, or it went off."""
        if cell not in self.traps:  # (asked of every stone drawn: most aren't)
            return False
        return cell in self.locked or self.sectors.of(cell) in self.solved

    def neighbours(self, cell: Cell) -> Iterator[Cell]:
        """Yield the stones around ``cell`` in its sector: its walls stop the rest."""
        x, y = cell
        left, top = x // SIDE * SIDE, y // SIDE * SIDE
        for ny in range(max(y - 1, top), min(y + 2, top + SIDE)):
            for nx in range(max(x - 1, left), min(x + 2, left + SIDE)):
                if (nx, ny) != cell:
                    yield nx, ny

    def energy(self, cell: Cell) -> int:
        """Return how many traps ``cell``'s number counts.

        Worked out for a whole sector as it's dealt, and kept: its walls mean no other
        sector's traps change it, and a drag that brings a sector near needn't count then.
        """
        return self._counts.get(cell, 0)

    # ----- input and the rules -----

    def step(self) -> None:
        """Move the run on by one step, unless there's an upgrade to pick."""
        if not self.offered:
            super().step()

    def pointed(self, x: float, y: float, *, alt: bool) -> None:
        """Play the stone touched as a lock does, unless its sector is covered."""
        cell = (int(x), int(y))
        sector = self.sectors.of(cell)
        if sector not in self.uncovered or self.offered:
            return
        self.here, self.touched = sector, cell
        super().pointed(x, y, alt=alt)

    def take(self, key: str) -> None:
        """Take the upgrade ``key``, if it's offered, and carry on (or offer the next)."""
        if all(upgrade.key != key for upgrade in self.offered):
            return
        self.taken.upgrades.take(key)
        self.level_ups -= 1
        more = {up.FULL: up.FULL_SECONDS, up.DEEP: up.DEEP_SECONDS}.get(key, 0)
        self.sand += more * STEPS_A_SECOND
        lives = {up.SPARE: 1, up.RESTLESS: 2}.get(key, 0)
        self.lives += lives
        self.most += lives
        self.offered = ()
        self._offer()

    def update(self) -> None:
        """Let the sand fall: warn as it runs low, and end the run once it's out."""
        if self.still > 0:
            self.still -= 1
            return
        self._haste += self.taken.haste
        fallen, self._haste = 1 + self._haste // 100, self._haste % 100
        before, self.sand = self.sand, self.sand - fallen
        low = LOW_SECONDS * STEPS_A_SECOND
        if self.sand <= 0:
            self._run_out()
        elif self.sand <= low < before:
            self._say(self.touched, Moment.LOW)

    def _run_out(self) -> None:
        """The sand is out: turn back the last grains, if any are left, or end the run."""
        self.sand = 0
        if self.saved >= self.taken.times(up.LAST):
            self.end()
            return
        self.saved += 1
        self.sand = up.LAST_SECONDS * STEPS_A_SECOND
        self._say(self.touched, Moment.LAST, up.LAST_SECONDS)

    def seal(self, cell: Cell) -> None:
        """Put a seal on a stone, or take it off; a trap that went off stays sealed."""
        if cell not in self.locked:
            super().seal(cell)

    def _deal(self, first: Cell) -> None:
        """Deal ``first``'s sector as a lock of its own, from the run's seed and its place.

        Then what the upgrades do in a new sector: traps found, a second patch, still sand.
        """
        sector = self.sectors.of(first)
        left, top, width, height = self.sectors.box(sector)
        chance = random.Random(f"{self.seed}:{sector}")  # noqa: S311 - a game, not a secret
        count = self.traps_at(sector)
        new = set_traps(chance, width, height, count, (first[0] - left, first[1] - top))
        traps = {(x + left, y + top) for x, y in new}
        self.traps |= traps
        for trap in traps:
            for beside in self.neighbours(trap):
                self._counts[beside] = self._counts.get(beside, 0) + 1
        self.dealt[sector] = count
        self.still += up.STILL_SECONDS * STEPS_A_SECOND * self.taken.times(up.STILL)
        self.start()
        hidden = self.hidden_in(first)
        found = self.taken.times(up.EYE) + (self.first_sight if sector == MIDDLE else 0)
        for trap in chance.sample(hidden, min(found, len(hidden))):
            self.find(trap)
        if self.taken.times(up.WIDE):
            self._open_second(first, chance)

    def _open_second(self, first: Cell, chance: random.Random) -> None:
        """Open a second quiet patch in ``first``'s sector, if there's one ``first`` won't."""
        self._spread(first)
        quiet = [
            cell for cell in self.sectors.cells(self.sectors.of(first))
            if cell not in self.dissipated and cell not in self.traps and self.energy(cell) == 0
        ]  # fmt: skip
        if quiet:
            self._spread(chance.choice(quiet))

    def _spread(self, start: Cell) -> None:
        super()._spread(start)
        self.score = len(self.solved)  # (sectors, where a lock counts its stones)

    def _cleared(self, cell: Cell) -> None:
        """Clear ``cell``'s sector if it was its last stone: turn sand back, uncover, teach."""
        sector = self.sectors.of(cell)
        if sector in self.solved:
            return
        super()._cleared(cell)
        if sector not in self.solved:
            return
        x, y = sector
        self.uncovered |= {
            (nx, ny) for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
            if 0 <= nx < ACROSS and 0 <= ny < ACROSS
        }  # fmt: skip
        traps, taken = self.traps_at(sector), self.taken
        seconds = sand_for(traps, len(self.solved) - 1) * (100 + taken.richer) // 100
        self.sand += seconds * STEPS_A_SECOND
        self.level_ups += self.climb.gain(traps * (100 + taken.hunger) // 100)
        if taken.times(up.MEND) and len(self.solved) % up.MENDED_EVERY == 0:
            self.lives = min(self.lives + 1, self.most)
        self._say(cell, Moment.CLEARED, seconds, self._give())
        self._offer()
        self.cleared_one()

    def _give(self) -> Gift:
        """Give what the sector just cleared gives; return it."""
        gift = GIFTS[(len(self.solved) - 1) % len(GIFTS)]
        if gift is Bonus.LIFE and self.lives >= self.most:
            gift = Bonus.XP
        if gift is Bonus.SAND:
            self.sand += BONUS_SECONDS * STEPS_A_SECOND
        elif gift is Bonus.LIFE:
            self.lives += 1
        elif gift is Bonus.XP:
            self.level_ups += self.climb.gain(BONUS_XP)
        else:
            self.pouch.held[gift] += 1
        return gift

    def _offer(self) -> None:
        """Offer upgrades, if a level reached waits for one and there are any left."""
        if self.level_ups:
            picks = self.taken.upgrades.taken.values()
            chance = random.Random(f"{self.seed}:upgrade:{sum(picks)}")  # noqa: S311 - a game
            self.offered = self.taken.offer(chance, self.cards)

    def _spring(self, cell: Cell) -> None:
        """A trap went off: seal it for good, and take a life (the last ends the run).

        With Charmed life taken, it may cost nothing: that's up to chance.
        """
        if self.taken.times(up.LUCK) and self._spared():
            moment = Moment.SPARED
        else:
            self.lives -= 1
            moment = Moment.TRAP
        if self.lives <= 0:
            self.sprung = cell
            self.end()
            return
        self.find(cell)
        self._say(cell, moment)

    def _spared(self) -> bool:
        """Return whether this trap costs no life (from the run's seed: it replays)."""
        chance = random.Random(f"{self.seed}:luck:{len(self.locked)}")  # noqa: S311 - a game
        return chance.randrange(100) < up.LUCK_CHANCE

    def _say(
        self, where: Cell, moment: Moment, seconds: int = 0, gift: Gift | None = None
    ) -> None:
        trap = moment in {Moment.TRAP, Moment.SPARED}
        self._said = (RunNews(where, trap, 0, self.lives, moment, seconds, gift), self.ticks)
