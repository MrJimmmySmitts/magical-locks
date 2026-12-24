"""A lesson walled into parts, each uncovered by clearing one beside it (no toolkit).

:class:`WalledLesson` is what the tutorials of The Vault and The Hourglass share: a practice
lock (:class:`~magicallocks.guided.GuidedLock`) of two sectors by two, whose stones sit in
*parts* (a vault's zones, a run's sectors). A part's traps are dealt at its first touch and its
numbers count only its own stones, as in the modes themselves. Each says what's particular to
its mode as it first happens, over what the practice lock says of the touch.

The rules here are the modes' own, small and forgiving: nothing in one ends in a loss.
"""

from __future__ import annotations

from collections.abc import Iterator

from magicallocks import coach
from magicallocks.coach import Advice
from magicallocks.guided import DEALS, Card, GuidedLock, Lesson, Skill
from magicallocks.lock import Cell, Lock, News
from magicallocks.modes import Mode
from magicallocks.reasoning import opens
from magicallocks.setting import set_traps
from magicallocks.solver import Neighbours, neighbour_table

Part = tuple[int, int]
"""A part of the lock, by where it is: across and down, counted in parts."""


class Trial(Lock):
    """A part's board, to try a deal on: each stone's number counts what ``counts`` says."""

    def __init__(self, board: Lesson, counts: Neighbours) -> None:
        """Start it, with no traps yet."""
        super().__init__(0, board, Mode.ZEN)
        self.counts = counts

    def counted(self, cell: Cell) -> Iterator[Cell]:
        """Yield the stones ``cell``'s number counts."""
        wide = self.size.columns
        return ((at % wide, at // wide) for at in self.counts[cell[0] + cell[1] * wide])


class WalledLesson(GuidedLock):
    """A lesson in parts ``part_size`` stones across and down, the first uncovered."""

    part_size = (5, 5)

    def __init__(self, seed: int, lesson: Lesson, welcome: str, begin: str, lives: int) -> None:
        """Start it, saying ``welcome`` and then how to ``begin``, with ``lives``."""
        super().__init__(seed, lesson)
        self.learnt = set(Skill)  # (the moves are Classic's tutorial's: shown only if asked)
        self._told = True
        self.lives: int = lives
        self.full = lives
        self.uncovered: set[Part] = {(0, 0)}
        self.opened: set[Part] = set()  # the parts dealt
        self.here: Part = (0, 0)  # the one last touched
        self.touched: Cell = (0, 0)
        self._event: tuple[str, str] | None = None  # what this touch did, and what to do next
        self._card = Card(welcome, Advice(begin, frozenset()))

    # ----- what the UI reads -----

    @property
    def most_lives(self) -> int:
        """Return the lives it starts with."""
        return self.full

    @property
    def news(self) -> News | None:
        """Return nothing: the card says it."""
        return None

    @property
    def traps_left(self) -> int:
        """Return the traps in the part last touched, less the seals there."""
        return self.traps_in(self.here) - sum(
            1 for at in self.seals if self.part_of(at) == self.here
        )

    def part_of(self, cell: Cell) -> Part:
        """Return the part ``cell`` is in."""
        return cell[0] // self.part_size[0], cell[1] // self.part_size[1]

    def parts(self) -> Iterator[Part]:
        """Yield every part, row by row."""
        for down in range(self.size.rows // self.part_size[1]):
            for across in range(self.size.columns // self.part_size[0]):
                yield across, down

    def part_cells(self, part: Part) -> Iterator[Cell]:
        """Yield every stone in ``part``, row by row."""
        wide, high = self.part_size
        for y in range(part[1] * high, (part[1] + 1) * high):
            for x in range(part[0] * wide, (part[0] + 1) * wide):
                yield x, y

    def traps_in(self, part: Part) -> int:
        """Return how many traps ``part`` holds, dealt or not."""
        raise NotImplementedError

    def armed_at(self, cell: Cell) -> bool:
        """Return whether the traps of ``cell``'s part are dealt."""
        return self.part_of(cell) in self.opened

    def neighbours(self, cell: Cell) -> Iterator[Cell]:
        """Yield the stones round ``cell`` in its own part: its walls stop the rest."""
        part = self.part_of(cell)
        return (near for near in super().neighbours(cell) if self.part_of(near) == part)

    def revealed(self, cell: Cell) -> bool:
        """Return whether ``cell`` is a trap shown: gone off or found, or its sector's cleared."""
        return cell in self.locked or super().revealed(cell)

    def shown(self) -> set[Cell]:
        """Return the traps shown (:meth:`revealed`)."""
        return {trap for trap in self.traps if self.revealed(trap)}

    # ----- the rules -----

    def show_move(self) -> None:
        """Show a move; with none in the parts begun, the one to begin next."""
        self._card = Card("", self._advise(self.touched) or Advice(coach.NEW_PART, self._next()))

    def _next(self) -> frozenset[Cell]:
        """Return the middle stone of each part uncovered and not begun."""
        wide, high = self.part_size
        return frozenset(
            (x * wide + wide // 2, y * high + high // 2)
            for x, y in self.uncovered - self.opened
        )  # fmt: skip

    def _touch(self, cell: Cell, *, alt: bool) -> None:
        """Touch ``cell`` as in any lesson; what's particular to the mode is said over it."""
        part = self.part_of(cell)
        if part not in self.uncovered:
            self._card = Card(self.covered_text, None)
            return
        self.here, self.touched = part, cell
        self._event = None
        before = set(self.locked)
        super()._touch(cell, alt=alt)
        if self._event is not None and not self.over:
            said, then = self._event
            # (a wrong seal that set a trap off stays lit, and the trap ringed)
            about = self.about if self.locked - before else frozenset()
            self._tell(said, then, self.advice, about)

    covered_text = ""
    """What's said of a touch on a part still covered."""

    def _tell(
        self, said: str, next_move: str = "", advice: Advice | None = None,
        about: frozenset[Cell] = frozenset(),
    ) -> None:  # fmt: skip
        """Put ``said`` on the card, and what to do next (or the ``advice`` there is already).

        ``about`` is the stones ringed, that it's said of.
        """
        self._card = Card(said, Advice(next_move, frozenset()) if next_move else advice, about)

    def _counts(self, part: Part) -> Neighbours:
        """Return what each stone of ``part`` counts, numbered row by row: those round it."""
        del part
        return neighbour_table(*self.part_size)

    def _deal(self, first: Cell) -> None:
        """Deal ``first``'s part round it, so that the numbers always show a move."""
        part = self.part_of(first)
        wide, high = self.part_size
        left, top = part[0] * wide, part[1] * high
        count = self.traps_in(part)
        local = (first[0] - left, first[1] - top)
        board = Lesson("", "", wide, high, count, "")
        for _deal in range(DEALS):
            new = set_traps(self.random, wide, high, count, local, counts=self._counts(part))
            trial = Trial(board, self._counts(part))
            trial.traps, trial.to_deal = new, 0
            trial.dissipate(local)
            if opens(trial, local):
                break
        self.traps |= {(x + left, y + top) for x, y in new}
        self.opened.add(part)
        self.to_deal -= count
        self.start()

    def _spring(self, cell: Cell) -> None:
        """A trap went off: it's sealed, and what it costs is the mode's."""
        super()._spring(cell)
        self._trap()

    def _trap(self) -> None:
        """Take what a trap costs."""
        raise NotImplementedError

    def _cleared(self, cell: Cell) -> None:
        """Clear ``cell``'s sector if it was the last stone to open there."""
        before = len(self.solved)
        super()._cleared(cell)
        if len(self.solved) > before:
            self._reward()

    def _reward(self) -> None:
        """Give what the sector just cleared gives (it's the last in :attr:`solved`)."""
        raise NotImplementedError
