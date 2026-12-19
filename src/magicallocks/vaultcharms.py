"""Using the charms carried in a Vault of the Ancients: a ward, a scrying stone, a heart, a rod.

:class:`CharmsInHand` is the part of :class:`~magicallocks.vault.Vault` that uses
the charms in its :class:`~magicallocks.hoard.Hoard`, each when the player
chooses, in the zone last touched (:mod:`magicallocks.finds` says what each does).
It's a lock's, and the vault's own state it uses is named below for the type checker.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from magicallocks.dowsing import nearest_trap
from magicallocks.finds import Kind
from magicallocks.lock import Cell, Lock
from magicallocks.vaultnews import Event, ZoneNews

if TYPE_CHECKING:
    from collections.abc import Iterator

    from magicallocks.hoard import Hoard
    from magicallocks.sectors import Sector
    from magicallocks.vault import ZoneState
    from magicallocks.vaultmap import Zone


class CharmsInHand(Lock):
    """A vault's charms, used: a ward, a scrying stone, a heart and a dowsing rod.

    (:meth:`raise_ward`, :meth:`hold_scrying`, :meth:`mend`, :meth:`dowse`.)
    """

    if TYPE_CHECKING:  # (the vault's own, set by it)
        hoard: Hoard
        here: Zone
        touched: Cell
        zones: dict[Zone, ZoneState]
        altered: set[Zone]
        _changed: bool

        def zone_of(self, cell: Cell) -> Zone:
            """Return the zone ``cell`` is in."""

        def zone_sectors(self, zone: Zone) -> Iterator[Sector]:
            """Yield the sectors of ``zone``."""

        def zone_cells(self, zone: Zone) -> Iterator[Cell]:
            """Yield the stones of ``zone``."""

        def _say(self, news: ZoneNews) -> None: ...
        def _keep_soon(self) -> None: ...
        def lock_trap(self, cell: Cell) -> None:
            """Seal the trap ``cell`` for good."""

        def revealed(self, cell: Cell) -> bool:
            """Return whether ``cell`` is a trap shown."""

    def raise_ward(self) -> bool:
        """Raise a ward in the zone last touched; return whether one was raised."""
        if not self._can_use() or not self.hoard.raise_ward(self.here):
            return False
        self._used(Event.WARDED)
        return True

    def hold_scrying(self) -> bool:
        """Hold up a scrying stone (or put it down); return whether it's held up now."""
        hoard = self.hoard
        hoard.scrying = not hoard.scrying and self._can_use() and hoard.charms[Kind.SCRY] > 0
        return hoard.scrying

    def mend(self) -> bool:
        """Give the zone last touched a life from a heart; return whether it was given."""
        state = self.zones[self.here]
        if not self._can_use() or state.lives is None or not self.hoard.spend(Kind.HEART):
            return False
        state.lives += 1
        self.lives = state.lives
        self._used(Event.MENDED)
        return True

    def dowse(self) -> bool:
        """Seal a trap the numbers prove with a dowsing rod; return whether one was.

        It looks in the zone last touched, for the proven trap nearest the stone last
        touched (:func:`magicallocks.dowsing.nearest_trap`); a rod that finds none is
        kept.
        """
        if not self._can_use() or self.hoard.charms[Kind.DOWSE] <= 0:
            return False
        trap = nearest_trap(self, self.zone_cells(self.here), self.touched)
        if trap is None or not self.hoard.spend(Kind.DOWSE):
            return False
        self.lock_trap(trap)
        state = self.zones[self.here]
        left = sum(1 for each in self.zone_sectors(self.here) if each not in self.solved)
        self.altered.add(self.here)
        self._keep_soon()
        self._say(ZoneNews(trap, False, left, state.lives, event=Event.DOWSED))
        return True

    def _can_use(self) -> bool:
        return self.closed is None and not self.over

    def _scry(self, cell: Cell) -> None:
        """Find one trap of ``cell``'s sector at random, with the scrying stone held up.

        One not sealed yet, if there is one (else one the arcanist sealed); it's sealed for
        good. A sector with none left to find keeps the stone, put down.
        """
        zone = self.zone_of(cell)
        state = self.zones[zone]
        left = sum(1 for each in self.zone_sectors(zone) if each not in self.solved)
        if not self.armed_at(cell):
            self._say(ZoneNews(cell, False, left, state.lives, event=Event.UNDEALT))
            return
        self.hoard.scrying = False
        hidden = sorted(stone for stone in self.sectors.cells(self.sectors.of(cell))
                        if stone in self.traps and not self.revealed(stone))  # fmt: skip
        if not hidden:
            self._say(ZoneNews(cell, False, left, state.lives, event=Event.NONE_SCRIED))
            return
        unsealed = [stone for stone in hidden if stone not in self.seals]
        trap = self.random.choice(unsealed or hidden)
        self.hoard.spend(Kind.SCRY)
        self.lock_trap(trap)
        self.altered.add(zone)
        self._changed = True
        self._say(ZoneNews(cell, False, left, state.lives, event=Event.SCRIED))

    def _used(self, event: Event) -> None:
        """Note a charm used in the zone last touched."""
        state = self.zones[self.here]
        left = sum(1 for each in self.zone_sectors(self.here) if each not in self.solved)
        self.altered.add(self.here)
        self._keep_soon()
        self._say(ZoneNews(self.touched, False, left, state.lives, event=event))
