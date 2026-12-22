"""The jewellery box while it's open: a crystal picked, and shards poured in (no toolkit).

Both screens draw it (:mod:`magicallocks.drawing.jewels`) and press its two buttons. What's
poured is shown at once and kept as the box is closed (:meth:`JewelBox.close`), all of it
together, so a shard at a time isn't a save each.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from magicallocks.pouring import Pouring
from magicallocks.unlocks import UNLOCKS

if TYPE_CHECKING:
    from arcadekit.upgrades import Upgrade

    from magicallocks.glasskeep import GlassKeeper


class JewelBox:
    """The box of the arcanist whose shards are kept in ``keeper``, open."""

    def __init__(self, keeper: GlassKeeper, *, moves: bool = True) -> None:
        """Open it, this run's shards counted, at the first unlock with room.

        ``moves``: shards are seen pouring in (else the crystals show their new level at once).
        """
        self._keeper = keeper
        keeper.settle()
        self.glass = keeper.glass()
        self.pouring = Pouring(self.glass.filled)
        self._moves = moves
        self._poured: dict[str, int] = {}  # not kept yet
        self._full = {unlock.key: self.glass.times(unlock.key) for unlock in UNLOCKS}
        room = (unlock for unlock in UNLOCKS if self.glass.filling(unlock.key) is not None)
        self.picked: Upgrade = next(room, UNLOCKS[0])

    def pick(self, key: str) -> None:
        """Pick the unlock ``key``, to pour into its crystals."""
        self.picked = next(unlock for unlock in UNLOCKS if unlock.key == key)

    @property
    def fits(self) -> int:
        """Return how many shards can go in the picked unlock's next crystal now."""
        crystal = self.glass.filling(self.picked.key)
        return (
            0 if crystal is None else min(crystal.holds - int(crystal.shards), self.glass.shards)
        )

    def pour(self, shards: int) -> None:
        """Pour ``shards`` into the picked unlock's next crystal (no more than :attr:`fits`)."""
        key = self.picked.key
        poured = self.glass.fill(key, min(shards, self.fits))
        if poured:
            self._poured[key] = self._poured.get(key, 0) + poured
            self.pouring.to(key, self.glass.filled[key], moves=self._moves)

    def close(self) -> bool:
        """Keep what was poured; return whether that filled a crystal."""
        poured, self._poured = self._poured, {}
        kept = [key for key, shards in poured.items() if shards and self._keeper.fill(key, shards)]
        return any(self.glass.times(key) > self._full[key] for key in kept)
