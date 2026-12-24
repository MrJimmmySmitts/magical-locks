"""What a charm is: something done to a lock, whichever lock it is (no toolkit).

A :class:`Charm` is an :class:`~arcadekit.actions.Action`: its name, what its button says, and
what using it does. It never knows which lock it's used on, only what it asks of it, so a
tutorial's lock and the real one use the same charm. A run's are in
:mod:`magicallocks.runcharms`, a vault's in :mod:`magicallocks.zonecharms`, and the scrying
stone, which both have, is here. How many are carried is the lock's to count.
"""

from __future__ import annotations

import random
from abc import ABC
from dataclasses import dataclass
from typing import Protocol, TypeVar

from arcadekit.actions import Action

from magicallocks.lock import Cell

By_contra = TypeVar("By_contra", contravariant=True)


@dataclass(frozen=True, kw_only=True)
class Charm(Action[By_contra, str], ABC):
    """Something used on a lock."""

    tip: str  # what it does
    short: str = ""  # its name on its button, if that's shorter (several share a phone's width)
    kept: str = ""  # what's said when there was no use for it, if its lock doesn't say so itself

    @property
    def button(self) -> str:
        """Return its name on its button."""
        return self.short or self.name

    def use(self, by: By_contra) -> bool:
        """Use it, if there's any use for it now; return whether it was used."""
        if not self.ready(by):
            return False
        self.land(by)
        return True


class Finder(Protocol):
    """A lock a scrying stone can be used on."""

    random: random.Random

    def to_find(self) -> list[Cell]:
        """Return the traps it could find, those the player hasn't sealed before any they have."""

    def found(self, trap: Cell) -> None:
        """Show ``trap``, sealed for good."""


class Scry(Charm[Finder]):
    """A scrying stone: finds a trap, any of those there."""

    def ready(self, by: Finder) -> bool:
        """Return whether there's a trap to find."""
        return bool(by.to_find())

    def land(self, by: Finder) -> None:
        """Find one."""
        by.found(by.random.choice(by.to_find()))
