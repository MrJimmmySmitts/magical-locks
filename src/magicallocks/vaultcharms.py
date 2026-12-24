"""Using the charms carried in a Vault of the Ancients (no toolkit).

:class:`CharmsInHand` is the part of :class:`~magicallocks.vault.Vault` that uses
the charms in its :class:`~magicallocks.hoard.Hoard`, each when the player
chooses, in the zone last touched. What each does is its own
(:mod:`magicallocks.zonecharms`); :class:`VaultZone` is what it does it to.
The mixin is a lock's, and the vault's own state it uses is named below for the
type checker.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from magicallocks.finds import Kind
from magicallocks.lock import Cell, Lock
from magicallocks.vaultnews import Event, ZoneNews
from magicallocks.zonecharms import VAULT_CHARMS, InZone

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

    from magicallocks.hoard import Hoard
    from magicallocks.sectors import Sector
    from magicallocks.vault import ZoneState
    from magicallocks.vaultmap import Zone


class CharmsInHand(Lock):
    """A vault's charms, used: a ward, a scrying stone, a heart and a dowsing rod."""

    if TYPE_CHECKING:  # (the vault's own, set by it)
        hoard: Hoard
        here: Zone
        touched: Cell
        zones: dict[Zone, ZoneState]
        altered: set[Zone]
        _changed: bool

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

    def use(self, kind: Kind) -> bool:
        """Use a charm of ``kind`` in the zone last touched; return whether it was used.

        A scrying stone is held up for the next stone touched, or put down if it was: it
        returns whether it's held up now.
        """
        hoard = self.hoard
        if kind is Kind.SCRY:
            hoard.scrying = not hoard.scrying and not self.over and hoard.charms[kind] > 0
            return hoard.scrying
        if self.over or not self._used(kind):
            return False
        self._keep_soon()
        return True

    def tell(self, event: Event, where: Cell) -> None:
        """Say ``event``, something a charm did (or didn't) at ``where``."""
        left = sum(1 for each in self.zone_sectors(self.here) if each not in self.solved)
        self._say(ZoneNews(where, False, left, self.zones[self.here].lives, event=event))

    def _scry(self) -> None:
        """Use the scrying stone held up on the sector just touched.

        A zone not dealt yet has nothing to find, so it's still held up; a sector with none
        left to find keeps the stone, put down.
        """
        if not self.armed_at(self.touched):
            self.tell(Event.UNDEALT, self.touched)
            return
        self.hoard.scrying = False
        if self._used(Kind.SCRY):
            self._changed = True
        else:
            self.tell(Event.NONE_SCRIED, self.touched)

    def _used(self, kind: Kind) -> bool:
        """Use a charm of ``kind``, if one's carried and there's a use for it: it's spent."""
        charms = self.hoard.charms
        if charms[kind] <= 0 or not VAULT_CHARMS[kind].use(VaultZone(self)):
            return False
        charms[kind] -= 1
        return True


class VaultZone(InZone):
    """The zone of a vault last touched, as its charms see it, for one use."""

    def __init__(self, vault: CharmsInHand) -> None:
        """Be the zone last touched in ``vault``."""
        self.vault, self.zone, self.random = vault, vault.here, vault.random

    def lock(self) -> Lock:
        """Return the vault."""
        return self.vault

    def cells(self) -> Iterable[Cell]:
        """Return the zone's stones."""
        return self.vault.zone_cells(self.zone)

    def touched(self) -> Cell:
        """Return the stone last touched."""
        return self.vault.touched

    def dowsed(self, trap: Cell) -> None:
        """Seal ``trap`` for good, and say where."""
        self.vault.lock_trap(trap)
        self._did(Event.DOWSED, trap)

    def needs_ward(self) -> bool:
        """Return whether none's raised here."""
        return self.zone not in self.vault.hoard.warded

    def raise_ward(self) -> None:
        """Raise one."""
        self.vault.hoard.warded.add(self.zone)
        self._did(Event.WARDED, self.vault.touched)

    def has_lives(self) -> bool:
        """Return whether its lives are counted (not in Zen)."""
        return self.vault.zones[self.zone].lives is not None

    def mend(self) -> None:
        """Give it a life."""
        state = self.vault.zones[self.zone]
        state.lives = (state.lives or 0) + 1
        self.vault.lives = state.lives
        self._did(Event.MENDED, self.vault.touched)

    def to_find(self) -> list[Cell]:
        """Return the hidden traps of the sector touched: those unsealed, or if none, the rest."""
        vault = self.vault
        stones = vault.sectors.cells(vault.sectors.of(vault.touched))
        hidden = sorted(
            stone for stone in stones if stone in vault.traps and not vault.revealed(stone)
        )
        return [stone for stone in hidden if stone not in vault.seals] or hidden

    def found(self, trap: Cell) -> None:
        """Seal ``trap`` for good, and say so where the sector was touched."""
        self.vault.lock_trap(trap)
        self._did(Event.SCRIED, self.vault.touched)

    def _did(self, event: Event, where: Cell) -> None:
        self.vault.altered.add(self.zone)
        self.vault.tell(event, where)
