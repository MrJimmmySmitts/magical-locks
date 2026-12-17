"""Noting a finished lock in the save: opened or not, how fast, the experience it earns.

Each is counted under its variant (a size and its mode), so each mode has its
own records: a top 10 of the fastest openings (recordkit).

:func:`note` changes the :class:`~magicallocks.save.Save` and returns what happened
(:class:`Finished`), for the words that announce it (:mod:`magicallocks.words`).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from arcadekit.core import ArcadeGame
from arcadeshell.spec import join_variant
from recordkit.entry import Entry, utc_now
from recordkit.ranking import Ranking

from magicallocks.arcanist import Arcanist
from magicallocks.levels import cleared, opened_by
from magicallocks.lock import Size
from magicallocks.modes import Mode, mode_of, size_key
from magicallocks.progress import level_for, xp_earned
from magicallocks.save import Save

RANKING = Ranking.FASTEST  # a lock's records are its fastest openings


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
    place: int | None = None  # on the variant's top 10 (None: it didn't place)
    opens: Size | None = None  # the size this opening opened (None: none)

    @property
    def new_best(self) -> bool:
        """Return whether it was opened faster than ever before (a first opening counts)."""
        return self.opened and (self.fastest_before is None or self.seconds < self.fastest_before)

    @property
    def levelled(self) -> bool:
        """Return whether the arcanist went up a level."""
        return self.level_after > self.level_before


def board_key(variant: str) -> str:
    """Return the key ``variant`` is counted under (unknown: the padlock, in Standard)."""
    return join_variant(Size.from_key(size_key(variant)).key, mode_of(variant).key)


def fastest(save: Save, variant: str) -> float | None:
    """Return the fastest opening of ``variant``, in seconds (``None``: never opened)."""
    best = save.records.board(variant, RANKING).best
    return None if best is None else best.seconds


def note(save: Save, variant: str, game: ArcadeGame, at: datetime | None = None) -> Finished:
    """Note ``game``, a lock of ``variant`` finished ``at`` (now), in ``save``.

    Its opening (if it opened) goes on the variant's top 10, and the experience it
    earns to the arcanist; if it's the opening that opens the next size, it says so.
    An unknown size is counted as the padlock's, and an unknown mode as Standard's.
    """
    key = board_key(variant)
    size, mode = Size.from_key(size_key(key)), mode_of(key)
    before = fastest(save, key)
    level_before = level_for(save.xp)
    xp = xp_earned(size, mode) if game.won else 0
    save.xp += xp
    save.played[key] = save.played.get(key, 0) + 1
    place = opens = None
    if game.won:
        count = cleared(size, Arcanist(save.opened))
        save.opened[key] = save.opened.get(key, 0) + 1
        opens = opened_by(size, count, count + 1)
        entry = Entry(game.score, game.seconds, won=True, at=at or utc_now())
        place = save.records.note(key, entry, RANKING)
    return Finished(size, mode, game.won, game.seconds, before, xp, level_before,
                    level_for(save.xp), place, opens)  # fmt: skip
