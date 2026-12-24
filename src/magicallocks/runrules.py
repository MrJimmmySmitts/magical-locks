"""What's in force in a run of The Hourglass, and the moments it's told of (no toolkit).

An upgrade taken (:mod:`magicallocks.upgrades`) and an unlock bought (:mod:`magicallocks.unlocks`)
are each a :class:`RunRule`: what its card says, and what it does. The run only tells those in
force what's happening, and never asks which they are, so a new one is a class of its own and one
more in its list. One taken twice is in force twice, so each says only what it does once.
"""

from __future__ import annotations

import random
from typing import TYPE_CHECKING, Protocol

from arcadekit.rules import Rule
from arcadekit.upgrades import Upgrade

from magicallocks.lock import Cell

if TYPE_CHECKING:
    from magicallocks.hourglass import Run


class Bearer(Protocol):
    """Whose run it is that takes an upgrade: the run, or its tutorial."""

    def turn_back(self, seconds: int) -> None:
        """Turn back ``seconds`` of sand."""

    def more_lives(self, lives: int) -> None:
        """Give ``lives`` more, and room for them."""


class RunRule(Upgrade, Rule):
    """Something in force in a run, told of its moments; here, it does nothing at any."""

    def begun(self, run: Run) -> None:
        """``run``'s about to begin."""

    def taken(self, by: Bearer) -> None:
        """It's just been taken."""

    def haste(self) -> int:
        """Return how much faster the sand falls, in a hundred."""
        return 0

    def more_sand(self) -> int:
        """Return how much more sand a sector cleared turns back, in a hundred."""
        return 0

    def more_xp(self) -> int:
        """Return how much more experience a sector cleared pays, in a hundred."""
        return 0

    def more_traps(self) -> int:
        """Return how many more traps a sector not touched yet holds."""
        return 0

    def finds(self, *, first: bool) -> int:
        """Return how many traps it finds in a sector just dealt (the run's ``first``, or not)."""
        del first
        return 0

    def dealt(self, run: Run, cell: Cell, chance: random.Random) -> None:
        """A sector's just been dealt, round ``cell``, by ``chance``."""

    def cleared(self, run: Run) -> None:
        """A sector's just been cleared, and its sand turned back."""

    def spares(self, run: Run) -> bool:
        """Return whether the trap that's just gone off costs no life."""
        del run
        return False

    def saves(self, run: Run) -> bool:
        """The sand's run out: return whether it's kept the run going (if so, no more do)."""
        del run
        return False
