"""Keeping an arcanist's shards and crystals as they play The Hourglass (no toolkit).

:class:`GlassKeeper` starts each run with what's unlocked, pays the shards of the one
before it (:meth:`GlassKeeper.settle`: also as a run ends, or is left, so an abandoned run
still pays), and fills crystals. Where they're kept is a :class:`GlassAccess`: the game's own save
(:class:`SavedGlass`), or an app's.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Protocol

from magicallocks.hourglass import Run
from magicallocks.unlocks import Glass

if TYPE_CHECKING:
    from magicallocks.save import Save


class GlassAccess(Protocol):
    """Where an arcanist's shards and crystals are kept."""

    def glass(self) -> Glass:
        """Return what they have now."""
        ...

    def earn(self, shards: int) -> bool:
        """Keep ``shards`` more; return whether they were kept."""
        ...

    def fill(self, key: str, shards: int) -> bool:
        """Pour ``shards`` into the unlock ``key``'s crystals; return whether any were kept."""
        ...


class GlassKeeper:
    """The runs of one arcanist, whose shards and crystals are kept through ``access``."""

    def __init__(self, access: GlassAccess, *, eager: bool = False) -> None:
        """Keep them through ``access``; ``eager``: each shard at once, not as a run is left."""
        self._access = access
        self._eager = eager
        self._owed = 0  # shards earned, not kept yet
        self.changes = 0  # (a button showing the shards reads them again when this moves)

    def glass(self) -> Glass:
        """Return the shards and crystals as they're kept."""
        return self._access.glass()

    def run(self, seed: int) -> Run:
        """Return a new run with everything unlocked, once the one before it is paid.

        Each run says itself when it clears a sector, so one made only to look at (as a
        screen does to see which sizes are shut) takes nothing from the one in play.
        """
        self.settle()
        run = Run(seed, self.glass())
        run.cleared_one = self._earned
        return run

    def _earned(self) -> None:
        self._owed += 1
        if self._eager:
            self.settle()

    def settle(self) -> None:
        """Keep the shards of the sectors cleared since last time (tried again if it fails)."""
        if self._owed and self._access.earn(self._owed):
            self._owed = 0
            self.changes += 1

    def fill(self, key: str, shards: int) -> bool:
        """Pour ``shards`` into ``key``'s crystals; return whether any were kept."""
        if not self._access.fill(key, shards):
            return False
        self.changes += 1
        return True


class SavedGlass:
    """The shards and crystals in the game's own ``save``, written by ``write``."""

    def __init__(self, save: Save, write: Callable[[], None]) -> None:
        """Keep them in ``save``."""
        self._save = save
        self._write = write

    def glass(self) -> Glass:
        """Return what the save holds."""
        return Glass(self._save.shards, self._save.crystals)

    def earn(self, shards: int) -> bool:
        """Add ``shards`` to the save, and write it."""
        self._save.shards += shards
        self._write()
        return True

    def fill(self, key: str, shards: int) -> bool:
        """Pour ``shards`` into ``key``'s crystals, as many as go in, and write the save."""
        glass = self.glass()
        if not glass.fill(key, shards):
            return False
        self._save.crystals = dict(glass.filled)
        self._write()
        return True
