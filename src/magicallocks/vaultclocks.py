"""The clocks of a Vault of the Ancients' timed sectors (no toolkit).

A timed sector's clock starts when its first stone is dissipated
(:meth:`Clocks.start`), and runs in the game's steps, so it stops while the game
is paused. Solved in time, its clock is stopped (:meth:`Clocks.stop`); run out,
it's due (:meth:`Clocks.expired`) and costs its zone a life. A zone reset
forgets the clocks of the sectors it charges again (:meth:`Clocks.forget`): they
start afresh when next touched.
"""

from __future__ import annotations

from collections.abc import Iterable

from arcadekit.core import STEPS_A_SECOND

from magicallocks.runes import TIMED_SECONDS
from magicallocks.vaultmap import Sector

TIMED_STEPS = TIMED_SECONDS * STEPS_A_SECOND
"""How long a timed sector gives, in steps."""


class Clocks:
    """The timed sectors' clocks running: the step each runs out at."""

    def __init__(self) -> None:
        """Start with none running."""
        self.due: dict[Sector, int] = {}

    def start(self, sector: Sector, now: int, steps: int = TIMED_STEPS) -> None:
        """Start ``sector``'s clock at step ``now``, with ``steps`` to go, unless it's running."""
        self.due.setdefault(sector, now + steps)

    def stop(self, sector: Sector, now: int) -> bool:
        """Stop ``sector``'s clock (it's solved); return whether it was running, in time."""
        due = self.due.pop(sector, None)
        return due is not None and now < due

    def expired(self, now: int) -> list[Sector]:
        """Stop and return the clocks run out by step ``now``."""
        out = sorted(sector for sector, due in self.due.items() if now >= due)
        for sector in out:
            del self.due[sector]
        return out

    def forget(self, sectors: Iterable[Sector]) -> None:
        """Stop the clocks of ``sectors``, if they're running (they've been charged again)."""
        for sector in sectors:
            self.due.pop(sector, None)

    def seconds_left(self, now: int) -> dict[Sector, int]:
        """Return each running clock's whole seconds left (rounded up) at step ``now``."""
        return {
            sector: -((now - due) // STEPS_A_SECOND) for sector, due in self.due.items()
        }  # fmt: skip
