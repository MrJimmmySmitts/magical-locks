"""The Hourglass's tutorial: four small sectors against the sand (no toolkit).

:class:`PracticeRun` has what a player meets first in a run: sand that falls and is turned back
by each sector cleared, sectors to choose between, a charm from each, an upgrade to pick at a
level, and lives. The sand stands still for :data:`READING` seconds whenever the card says
something new, and neither sand nor lives running out ends it.
"""

from __future__ import annotations

from arcadekit.core import STEPS_A_SECOND

from magicallocks import coachmodes as words
from magicallocks import upgrades as up
from magicallocks.coach import Advice
from magicallocks.guided import Lesson
from magicallocks.hourglass import LIVES, START_SECONDS, sand_for
from magicallocks.lock import Cell
from magicallocks.runcharms import RUN_CHARMS, Charm, Gift, Moment, Pouch, RunCharms
from magicallocks.runrules import RunRule
from magicallocks.runwords import GIVEN as GIVEN_WORDS
from magicallocks.walled import Part, WalledLesson

READING = 10
"""Seconds the sand waits while there's something new to read."""
FEWEST = 3  # traps in the first sector; one more for each step from it
LEVEL_AT = 2  # the sectors cleared when the upgrade is offered
GIVEN = (Charm.SCRY, Charm.FORK, Charm.WATCH)
"""The charm each sector gives as it's cleared (the last opens the lock)."""
PICKS = (up.BY_KEY[up.FULL], up.BY_KEY[up.SPARE], up.BY_KEY[up.EYE])
"""The upgrades offered: more sand, more lives, or a hint."""


class PracticeRun(WalledLesson, RunCharms):
    """A run of four sectors, from a corner."""

    covered_text = words.COVERED

    def __init__(self, seed: int, lesson: Lesson) -> None:
        """Start with the sand full and still, and the first sector uncovered."""
        super().__init__(seed, lesson, words.RUN_WELCOME, words.RUN_BEGIN, LIVES)
        self.sand = START_SECONDS * STEPS_A_SECOND  # left, in steps
        self.still = 0  # steps a stopwatch stops the sand for
        self.reading = 0  # and steps it waits while the card's read
        self.pouch = Pouch()
        self.dealt: dict[Part, int] = {}
        self.offered: tuple[RunRule, ...] = ()
        self.taken = up.Taken()

    @property
    def seconds_left(self) -> int:
        """Return the whole seconds of sand left, rounded up."""
        return -(-self.sand // STEPS_A_SECOND)

    def traps_in(self, part: Part) -> int:
        """Return how many traps the sector ``part`` holds: more, further from the first."""
        return FEWEST + part[0] + part[1]

    # ----- the rules -----

    def step(self) -> None:
        """Move the run on by one step, unless there's an upgrade to pick."""
        if not self.offered:
            super().step()

    def update(self) -> None:
        """Let the sand fall, unless it waits; once it's out, turn it back."""
        if self.reading > 0:
            self.reading -= 1
            return
        if self.still > 0:
            self.still -= 1
            return
        self.sand -= 1
        if self.sand <= 0:
            self.sand = START_SECONDS * STEPS_A_SECOND
            self._tell(words.SAND_OUT)

    def pointed(self, x: float, y: float, *, alt: bool) -> None:
        """Take a touch, unless there's an upgrade to pick."""
        if not self.offered:
            super().pointed(x, y, alt=alt)

    def take(self, key: str) -> None:
        """Take the upgrade ``key``, if it's offered."""
        if all(each.key != key for each in self.offered):
            return
        self.offered = ()
        self.taken.take(key).taken(self)
        self._tell(words.PICKED, self._charm_text())

    def turn_back(self, seconds: int) -> None:
        """Turn back ``seconds`` of sand."""
        self.sand += seconds * STEPS_A_SECOND

    def more_lives(self, lives: int) -> None:
        """Give ``lives`` more, and room for them."""
        self.lives += lives
        self.full += lives

    def _tell(
        self, said: str, next_move: str = "", advice: Advice | None = None,
        about: frozenset[Cell] = frozenset(),
    ) -> None:  # fmt: skip
        """Put ``said`` on the card; the sand waits while it's read."""
        super()._tell(said, next_move, advice, about)
        self.reading = READING * STEPS_A_SECOND

    def _touch(self, cell: Cell, *, alt: bool) -> None:
        """Touch ``cell``; the first touch of all says of the sand."""
        first = not self.opened
        super()._touch(cell, alt=alt)
        if first and self.opened and self._event is None:
            self._tell(words.RUN_FIRST)

    def _deal(self, first: Cell) -> None:
        """Deal ``first``'s sector; what's in force may find a trap in it."""
        super()._deal(first)
        self.dealt[self.part_of(first)] = self.traps_in(self.part_of(first))
        for _ in range(sum(self.taken.rules.ask(RunRule.finds, first=False))):
            self.find(self.random.choice(self.hidden_in(first)))

    def _trap(self) -> None:
        """Take a life; the last is given back with the rest."""
        self.lives -= 1
        self._event = (words.run_trap_text(self.lives), "")
        self.lives = self.lives or self.full

    def _reward(self) -> None:
        """Turn sand back, uncover the sectors beside, give a charm; at a level, an upgrade."""
        x, y = self.here
        beside = {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)}
        self.uncovered |= beside & set(self.parts())
        seconds = sand_for(self.traps_in(self.here), len(self.solved) - 1)
        self.sand += seconds * STEPS_A_SECOND
        if len(self.solved) > len(GIVEN):
            return
        charm = GIVEN[len(self.solved) - 1]
        self.pouch.held[charm] += 1
        then = self._charm_text()
        if len(self.solved) == 1:
            then = f"{words.CHOICE} {then}"
        self._event = (words.cleared_text(seconds, GIVEN_WORDS[charm]), then)
        if len(self.solved) == LEVEL_AT:
            self.offered = PICKS

    def _charm_text(self) -> str:
        """Return how to use the charm last given."""
        charm = RUN_CHARMS[GIVEN[len(self.solved) - 1]]
        return words.charm_text(charm.button, charm.tip)

    def _say(
        self, where: Cell, moment: Moment, seconds: int = 0, gift: Gift | None = None
    ) -> None:
        """Say what a charm did, on the card."""
        del seconds, gift
        said = {Moment.FOUND: words.FOUND, Moment.STOPPED: words.STOPPED}
        found = frozenset({where}) if moment is Moment.FOUND else frozenset()
        self._tell(said.get(moment, words.NOTHING), about=found)
