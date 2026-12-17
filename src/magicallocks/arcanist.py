"""Who's at the lock: an :class:`Arcanist`, and the locks they've opened (no toolkit).

The locks opened, counted by size and mode, open the bigger sizes
(:mod:`magicallocks.levels`). On its own, the game counts them in its save; an app
may bring its own count (such as the games won it has kept). A size opened before
stays open, so nothing once played is taken away.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Arcanist:
    """The locks the arcanist has opened, by variant: a size and its mode (``"vault.zen"``)."""

    clears: Mapping[str, int] = field(default_factory=dict)
