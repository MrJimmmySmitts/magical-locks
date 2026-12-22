"""Shards pouring into the jewellery box's crystals: what shows, moment by moment (no toolkit).

What's poured is in the box at once (:class:`~magicallocks.jewelbox.JewelBox`); this is only
how it looks getting there. :meth:`Pouring.to` starts the crystals' levels rising to where
they are now, in :data:`POUR_SECONDS` however much was poured, a few shards falling in as
they do; a crystal the level fills shines out for :data:`SHINE_SECONDS`. The screen calls
:meth:`Pouring.tick` each frame until it's :attr:`~Pouring.still`.
"""

from __future__ import annotations

from collections.abc import Mapping

from magicallocks.unlocks import Crystal, crystals_in

POUR_SECONDS = 0.6
SHINE_SECONDS = 0.7
SHARDS_SEEN = 5  # falling at once, at the most


class Pouring:
    """The crystals as they show, on their way to what's in them."""

    def __init__(self, filled: Mapping[str, int]) -> None:
        """Show the crystals as ``filled``, still."""
        self._to: dict[str, int] = dict(filled)
        self._from: dict[str, float] = {}  # those rising: where each level started
        self._poured: dict[str, float] = {}  # and for how long, in seconds
        self._shining: dict[tuple[str, int], float] = {}  # crystals just filled: for how long

    @property
    def still(self) -> bool:
        """Return whether nothing's moving."""
        return not (self._from or self._shining)

    def to(self, key: str, shards: int, *, moves: bool = True) -> None:
        """Raise ``key``'s crystals to ``shards`` in all (at once, unless it ``moves``)."""
        now = self._level(key)
        self._to[key] = shards
        if moves and shards > now:
            self._from[key], self._poured[key] = now, 0.0

    def tick(self, seconds: float) -> None:
        """Move on by ``seconds``."""
        self._shining = {
            crystal: age + seconds
            for crystal, age in self._shining.items()
            if age + seconds < SHINE_SECONDS
        }
        for key in list(self._from):
            before = self.crystals(key)
            self._poured[key] += seconds
            if self._poured[key] >= POUR_SECONDS:
                del self._from[key], self._poured[key]
            for i, (was, now) in enumerate(zip(before, self.crystals(key), strict=True)):
                if now.full and not was.full:
                    self._shining[key, i] = 0.0

    def crystals(self, key: str) -> tuple[Crystal, ...]:
        """Return ``key``'s crystals as they show now."""
        return crystals_in(key, self._level(key))

    def falling(self, key: str) -> tuple[float, ...]:
        """Return how far each shard falling into ``key`` has come, from 0 to 1 (none: still)."""
        if key not in self._from:
            return ()
        count = min(SHARDS_SEEN, max(round(self._to[key] - self._from[key]), 1))
        done = self._poured[key] / POUR_SECONDS * (count + 1) / 2
        ways = (done - i / 2 for i in range(count))
        return tuple(way for way in ways if 0 <= way < 1)

    def shine(self, key: str, index: int) -> float | None:
        """Return how far through its shine ``key``'s crystal ``index`` is (``None``: it isn't)."""
        age = self._shining.get((key, index))
        return None if age is None else age / SHINE_SECONDS

    def _level(self, key: str) -> float:
        end = self._to.get(key, 0)
        if key not in self._from:
            return end
        left = 1 - self._poured[key] / POUR_SECONDS
        return end - (end - self._from[key]) * left * left  # (quick at first, then settling)
