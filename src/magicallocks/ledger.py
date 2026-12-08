"""Noting a finished lock in the save: opened or not, how fast, the experience it earns.

:func:`note` changes the :class:`~magicallocks.save.Save` and returns what happened
(:class:`Finished`), for the words that announce it (:mod:`magicallocks.words`).
"""

from __future__ import annotations

from dataclasses import dataclass

from arcadekit.core import ArcadeGame

from magicallocks.lock import Size
from magicallocks.progress import XP, level_for
from magicallocks.save import Save

MS = 1000  # milliseconds in a second


@dataclass(frozen=True)
class Finished:
    """A lock just noted: opened or not, its time against the fastest, what was learnt."""

    size: Size
    opened: bool
    seconds: float
    fastest_before: float | None  # in seconds; None before the first opening
    xp: int  # earned by opening it
    level_before: int
    level_after: int

    @property
    def new_best(self) -> bool:
        """Return whether it was opened faster than ever before (a first opening counts)."""
        return self.opened and (self.fastest_before is None or self.seconds < self.fastest_before)

    @property
    def levelled(self) -> bool:
        """Return whether the arcanist went up a level."""
        return self.level_after > self.level_before


def fastest(save: Save, key: str) -> float | None:
    """Return the fastest opening of the size ``key``, in seconds (``None``: never opened)."""
    found = save.fastest.get(key)
    return None if found is None else found / MS


def note(save: Save, key: str, game: ArcadeGame) -> Finished:
    """Note ``game``, a lock of the size ``key``, in ``save``: opened, its time, experience."""
    size = Size.from_key(key)
    before = fastest(save, size.key)
    level_before = level_for(save.xp)
    xp = XP[size] if game.won else 0
    save.xp += xp
    save.played[size.key] = save.played.get(size.key, 0) + 1
    if game.won:
        save.opened[size.key] = save.opened.get(size.key, 0) + 1
        time = round(game.seconds * MS)
        save.fastest[size.key] = min(save.fastest.get(size.key, time), time)
    return Finished(size, game.won, game.seconds, before, xp, level_before, level_for(save.xp))
