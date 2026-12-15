"""Noting a finished lock in the save: opened or not, how fast, the experience it earns.

Each is counted under its variant (a size and its mode), so each mode has its
own fastest times.

:func:`note` changes the :class:`~magicallocks.save.Save` and returns what happened
(:class:`Finished`), for the words that announce it (:mod:`magicallocks.words`).
"""

from __future__ import annotations

from dataclasses import dataclass

from arcadekit.core import ArcadeGame
from arcadeshell.spec import join_variant

from magicallocks.lock import Size
from magicallocks.modes import Mode, mode_of, size_key
from magicallocks.progress import level_for, xp_earned
from magicallocks.save import Save

MS = 1000  # milliseconds in a second


@dataclass(frozen=True)
class Finished:
    """A lock just noted: opened or not, its time against the fastest, what was learnt."""

    size: Size
    mode: Mode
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


def fastest(save: Save, variant: str) -> float | None:
    """Return the fastest opening of ``variant``, in seconds (``None``: never opened)."""
    found = save.fastest.get(variant)
    return None if found is None else found / MS


def note(save: Save, variant: str, game: ArcadeGame) -> Finished:
    """Note ``game``, a lock of ``variant``, in ``save``: opened, its time, experience.

    An unknown size is counted as the padlock's, and an unknown mode as Standard's.
    """
    size, mode = Size.from_key(size_key(variant)), mode_of(variant)
    key = join_variant(size.key, mode.key)
    before = fastest(save, key)
    level_before = level_for(save.xp)
    xp = xp_earned(size, mode) if game.won else 0
    save.xp += xp
    save.played[key] = save.played.get(key, 0) + 1
    if game.won:
        save.opened[key] = save.opened.get(key, 0) + 1
        time = round(game.seconds * MS)
        save.fastest[key] = min(save.fastest.get(key, time), time)
    return Finished(size, mode, game.won, game.seconds, before, xp, level_before,
                    level_for(save.xp))  # fmt: skip
