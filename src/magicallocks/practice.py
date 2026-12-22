"""What's played without being noted: a lesson, and for now a run (no toolkit).

A lesson counts for nothing by design. A run of The Hourglass keeps no records yet, as its
numbers are still being tuned: scores from before a change couldn't be compared with those
after, and an app that syncs its games would have them for good.
"""

from __future__ import annotations

from arcadekit.core import ArcadeGame

from magicallocks.hourglass import HOURGLASS, Run
from magicallocks.lessons import lesson_of
from magicallocks.modes import size_key
from magicallocks.runwords import run_over_text


def is_practice(variant: str) -> bool:
    """Return whether a game of ``variant`` is noted nowhere."""
    return lesson_of(variant) is not None or size_key(variant) == HOURGLASS.key


def practice_text(variant: str, game: ArcadeGame) -> str | None:
    """Return what to say as ``game`` ends, if it's practice (``None``: it's to be noted)."""
    lesson = lesson_of(variant)
    if lesson is not None:
        return lesson.done if game.won else ""
    return f"{run_over_text(game)}." if isinstance(game, Run) else None
