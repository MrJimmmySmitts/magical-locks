"""The Vault's tutorial: two small zones, walled, with charms to use (no toolkit).

:class:`PracticeVault` has what a player meets first in a Vault of the Ancients: sectors to
clear, a covered zone, each zone's own lives, and a charm for each sector cleared (a dowsing
rod, a ward, then a heart), given in that order so each can be tried where it helps. Its last
sector (:data:`MARKED`) is a Cross, the rune a vault begins with.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from magicallocks import coachmodes as words
from magicallocks.finds import Kind
from magicallocks.guided import Lesson
from magicallocks.lock import Cell, Lock
from magicallocks.sectors import Sector
from magicallocks.solver import Neighbours
from magicallocks.walled import Part, WalledLesson
from magicallocks.zonecharms import VAULT_CHARMS, InZone

LIVES = 3
MARKED: Sector = (1, 1)
"""The sector marked with a rune: a Cross."""
TRAPS = 8
"""In each zone: about one stone in six, as in the vault."""
GIVEN = (
    (Kind.DOWSE, words.ROD, words.ROD_NEXT),
    (Kind.WARD, words.WARD, words.WARD_NEXT),
    (Kind.HEART, words.HEART, words.HEART_NEXT),
)
"""What each sector gives as it's cleared, and what's said (the last opens the lock)."""
USED = {Kind.DOWSE: words.ROD_USED, Kind.WARD: words.WARD_USED, Kind.HEART: words.HEART_USED}
"""What's said as each is used."""
KEPT = {Kind.DOWSE: words.ROD_KEPT, Kind.WARD: words.WARD_KEPT}
"""What's said when there's no use for one (a heart always has one here)."""


class PracticeVault(WalledLesson):
    """A vault of two zones, one over the other, of two sectors each."""

    part_size = (10, 5)
    covered_text = words.COVERED

    def __init__(self, seed: int, lesson: Lesson) -> None:
        """Start with the upper zone uncovered, and no charms."""
        super().__init__(seed, lesson, words.VAULT_WELCOME, words.VAULT_BEGIN, LIVES)
        self.charms = dict.fromkeys((kind for kind, _said, _next in GIVEN), 0)
        self.warded: set[Part] = set()
        self.zone_lives = dict.fromkeys(self.parts(), LIVES)  # each zone's
        self._crossed = False  # the rune's been explained

    def traps_in(self, part: Part) -> int:
        """Return how many traps the zone ``part`` holds."""
        del part
        return TRAPS

    def counted(self, cell: Cell) -> Iterator[Cell]:
        """Yield the stones ``cell``'s number counts: in the Cross, those straight beside it."""
        around = self.neighbours(cell)
        if self.sectors.of(cell) != MARKED:
            return around
        return (near for near in around if near[0] == cell[0] or near[1] == cell[1])

    def _counts(self, part: Part) -> Neighbours:
        """Return what each stone of the zone ``part`` counts, the Cross's in it too."""
        wide, high = self.part_size
        left, top = part[0] * wide, part[1] * high
        return tuple(
            tuple((x - left) + (y - top) * wide for x, y in self.counted(cell))
            for cell in self.part_cells(part)
        )

    def use(self, kind: Kind) -> None:
        """Use a charm of ``kind`` in the zone last touched, and say what it did."""
        if self.over or not self.charms.get(kind):
            return
        before = set(self.locked)
        used = VAULT_CHARMS[kind].use(LessonZone(self))
        if used:
            self.charms[kind] -= 1
        said = (USED if used else KEPT)[kind]
        self._tell(said, about=frozenset(self.locked - before))

    def cleared(self) -> bool:
        """Return whether the zone last touched is cleared."""
        return all(self.sectors.of(cell) in self.solved for cell in self.part_cells(self.here))

    def _touch(self, cell: Cell, *, alt: bool) -> None:
        """Touch ``cell``: its zone's lives show, and the first says of zones, or of the Cross."""
        part = self.part_of(cell)
        if part in self.uncovered:
            self.lives = self.zone_lives[part]
        first = not self.opened
        super()._touch(cell, alt=alt)
        if first and self.opened and self._event is None:
            self._tell(words.VAULT_FIRST)
            return
        in_cross = part in self.opened and self.sectors.of(cell) == MARKED
        if in_cross and not self._crossed and self._event is None and not self.over:
            self._crossed = True
            self._tell(words.CROSS, words.CROSS_NEXT, about=self.about)

    def _trap(self) -> None:
        """Take a life from the zone, unless a ward soaks the trap up."""
        if self.here in self.warded:
            self.warded.discard(self.here)
            self._event = (words.WARDED, "")
            return
        left = self.zone_lives[self.here] - 1
        self.zone_lives[self.here] = self.lives = left or LIVES
        self._event = (words.vault_trap_text(left), "")

    def _reward(self) -> None:
        """Give the next charm; a zone cleared uncovers the other."""
        if self.cleared():
            self.uncovered.update(self.parts())
        if len(self.solved) > len(GIVEN):
            return
        kind, said, then = GIVEN[len(self.solved) - 1]
        self.charms[kind] += 1
        self._event = (said, then)


class LessonZone(InZone):
    """The tutorial's zone last touched, as the vault's own charms see it, for one use."""

    def __init__(self, game: PracticeVault) -> None:
        """Be the zone last touched in ``game``."""
        self.game, self.zone = game, game.here

    def lock(self) -> Lock:
        """Return the tutorial's lock."""
        return self.game

    def cells(self) -> Iterable[Cell]:
        """Return the zone's stones."""
        return self.game.part_cells(self.zone)

    def touched(self) -> Cell:
        """Return the stone last touched."""
        return self.game.touched

    def dowsed(self, trap: Cell) -> None:
        """Seal ``trap`` for good."""
        self.game.locked.add(trap)
        self.game.seals.add(trap)

    def needs_ward(self) -> bool:
        """Return whether none's raised here, and there's something left to clear."""
        return self.zone not in self.game.warded and not self.game.cleared()

    def raise_ward(self) -> None:
        """Raise one."""
        self.game.warded.add(self.zone)

    def has_lives(self) -> bool:
        """Return whether it has lives: always."""
        return True

    def mend(self) -> None:
        """Give it a life."""
        self.game.zone_lives[self.zone] += 1
        self.game.lives = self.game.zone_lives[self.zone]
