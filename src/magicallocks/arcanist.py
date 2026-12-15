"""Who's at the lock: an :class:`Arcanist`, their level and the sizes they've opened (no toolkit).

The level opens the bigger locks (:mod:`magicallocks.levels`). On its own, the
game raises it from the locks opened (:mod:`magicallocks.progress`); an app may
bring its own (such as a character's level) instead. A size opened before
stays open whatever the level, so nothing once played is taken away.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Arcanist:
    """The arcanist's level, and the sizes they've opened a lock of (each with its mode)."""

    level: int = 1
    opened: frozenset[str] = field(default_factory=frozenset)
