"""A lesson: a lock of a set board played a step at a time, then finished alone (no toolkit).

A :class:`Lesson` is a board (its stones and where its traps are) and its
:class:`Step` s. Each step lights some stones (the spotlight) and says something
on a card under the lock; a step that wants something done (:class:`Act`: dissipate
a stone, seal one, or clear round a number) waits until the player does just that
to the lit stone, and every other touch is ignored. A step that only tells waits
for a touch anywhere. After the last step the lock is the player's to finish, as
any other, but kinder: a trap that goes off is sealed for them and play goes on,
so a lesson never ends in a loss.

A :class:`GuidedLock` is a :class:`~magicallocks.lock.Lock` whose traps are the
lesson's, there from the start (no deal), with the card's room below the stones:
:data:`CARD` stones of the lock's height. A lesson is not a size: opening one
counts toward no records and opens nothing.
"""

from __future__ import annotations

from collections.abc import Hashable
from dataclasses import dataclass
from enum import Enum

from magicallocks.lock import Cell, Lock
from magicallocks.modes import Mode

CARD = 5.0
"""The card's room under the stones, in stones."""
TRAP_SEALED = "That was a trap, so the lock sealed it for you. Carry on."
"""What the card says after a trap goes off while the player finishes a lesson."""


class Act(Enum):
    """What a step waits for (the stone is the step's ``at``)."""

    LOOK = "look"  # a touch anywhere
    DISSIPATE = "dissipate"  # press and hold the stone
    SEAL = "seal"  # tap the stone
    CHORD = "chord"  # tap the number, to clear round it

    @property
    def hint(self) -> str:
        """Return the card's last line: how to go on."""
        return {
            Act.LOOK: "Tap anywhere to go on",
            Act.DISSIPATE: "Press and hold the lit stone",
            Act.SEAL: "Tap the lit stone",
            Act.CHORD: "Tap the lit number",
        }[self]


@dataclass(frozen=True)
class Step:
    """One step: what the card says, the stones lit, and what it waits for, where."""

    words: str
    spot: frozenset[Cell] = frozenset()  # (none: nothing dimmed)
    act: Act = Act.LOOK
    at: Cell | None = None  # the stone to act on (``None`` for a look)


@dataclass(frozen=True)
class Lesson:
    """A board, its traps and opening state, its steps, and what's said as it's finished.

    It's a :class:`~magicallocks.lock.Shape`, so a lock can be made to it.
    """

    key: str
    label: str
    columns: int
    rows: int
    trap_cells: frozenset[Cell]
    steps: tuple[Step, ...]
    finish: str  # the card while the player finishes it alone
    done: str  # what's said once it's open
    sector: int = 0

    @property
    def traps(self) -> int:
        """Return how many traps the board holds."""
        return len(self.trap_cells)


@dataclass
class _Progress:
    """How far through its steps a guided lock is, and what the card says besides."""

    step: int = 0
    said: str = ""  # (after a trap, while finishing)
    tries: int = 0  # touches ignored on this step


class GuidedLock(Lock):
    """A lock of a :class:`Lesson`'s board, played through its steps, then finished alone."""

    def __init__(self, seed: int, lesson: Lesson) -> None:
        """Set the lesson's board: its traps there from the start, the card's room below."""
        super().__init__(seed, lesson, mode=Mode.ZEN)
        self.lesson = lesson
        self.traps = lesson.trap_cells
        self.to_deal = 0
        self.height = float(lesson.rows) + CARD
        self._progress = _Progress()

    @property
    def teaching(self) -> Step | None:
        """Return the step the lesson is at (``None``: the player is finishing alone)."""
        steps = self.lesson.steps
        at = self._progress.step
        return steps[at] if at < len(steps) else None

    @property
    def card(self) -> tuple[str, str]:
        """Return what the card says, and its last line (how to go on)."""
        step = self.teaching
        if self.won:
            return self.lesson.done, ""
        if step is None:
            return self._progress.said or self.lesson.finish, ""
        return step.words, step.act.hint

    @property
    def missed(self) -> int:
        """Return how many touches this step has ignored (the card's hint shows brighter)."""
        return self._progress.tries

    def look(self) -> Hashable:
        """Return all the drawing shows: the lock's, and the lesson's step and card."""
        progress = self._progress
        return super().look(), progress.step, progress.said, progress.tries

    def pointed(self, x: float, y: float, *, alt: bool) -> None:
        """Take a touch: the step's own act on its stone, or (finishing) anything."""
        step = self.teaching
        if step is None:
            self._progress.said = ""
            self.start()
            super().pointed(x, y, alt=alt)
            return
        cell = (int(x), int(y))
        if step.act is Act.LOOK:
            self._next()
            return
        if cell != step.at or self._act(cell, alt=alt) is not step.act:
            self._progress.tries += 1
            return
        self.start()
        super().pointed(x, y, alt=alt)
        self._next()

    def _act(self, cell: Cell, *, alt: bool) -> Act:
        """Return what a touch on ``cell`` does (as :meth:`Lock.pointed` decides)."""
        if cell in self.dissipated:
            return Act.CHORD
        return Act.SEAL if alt else Act.DISSIPATE

    def _next(self) -> None:
        self._progress = _Progress(self._progress.step + 1)

    def _spring(self, cell: Cell) -> None:
        """A trap went off: seal it for the player, say so, and play on."""
        self.seals.add(cell)
        self._progress.said = TRAP_SEALED
        if len(self.dissipated) == self.safe_cells:
            self._open()
