"""The charms carried in a Vault of the Ancients, and what each does (no toolkit).

Each is used in the zone last touched (:class:`InZone`), the vault's own
(:mod:`magicallocks.vaultcharms`) or its tutorial's (:mod:`magicallocks.vaultlesson`):
:data:`VAULT_CHARMS` says which is which. For a new one, add its
:class:`~magicallocks.finds.Kind`, and itself here.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping
from functools import cached_property
from typing import Any

from magicallocks.charms import Charm, Scry
from magicallocks.dowsing import nearest_trap
from magicallocks.finds import Kind
from magicallocks.lock import Cell, Lock


class InZone(ABC):
    """A zone, as a charm sees it, for one use."""

    @abstractmethod
    def lock(self) -> Lock:
        """Return the lock it's in."""

    @abstractmethod
    def cells(self) -> Iterable[Cell]:
        """Return its stones."""

    @abstractmethod
    def touched(self) -> Cell:
        """Return the stone last touched."""

    @cached_property
    def proven(self) -> Cell | None:
        """Return the trap the numbers prove nearest there, looked for once (``None``: none)."""
        return nearest_trap(self.lock(), self.cells(), self.touched())

    @abstractmethod
    def dowsed(self, trap: Cell) -> None:
        """Seal ``trap`` for good."""

    @abstractmethod
    def needs_ward(self) -> bool:
        """Return whether a ward raised here now would do anything."""

    @abstractmethod
    def raise_ward(self) -> None:
        """Raise one."""

    @abstractmethod
    def has_lives(self) -> bool:
        """Return whether it has lives to add to."""

    @abstractmethod
    def mend(self) -> None:
        """Give it a life."""


class Ward(Charm[InZone]):
    """Soaks up the next trap in its zone."""

    def ready(self, by: InZone) -> bool:
        """Return whether one's needed."""
        return by.needs_ward()

    def land(self, by: InZone) -> None:
        """Raise it."""
        by.raise_ward()


class Heart(Charm[InZone]):
    """Gives its zone a life, even past those it started with."""

    def ready(self, by: InZone) -> bool:
        """Return whether there are lives to add to."""
        return by.has_lives()

    def land(self, by: InZone) -> None:
        """Give it."""
        by.mend()


class Rod(Charm[InZone]):
    """Finds a trap the numbers already prove (:mod:`magicallocks.dowsing`)."""

    def ready(self, by: InZone) -> bool:
        """Return whether they prove one."""
        return by.proven is not None

    def land(self, by: InZone) -> None:
        """Seal it."""
        if by.proven is not None:
            by.dowsed(by.proven)


VAULT_CHARMS: Mapping[Kind, Charm[Any]] = {
    Kind.WARD: Ward(
        key=Kind.WARD.value,
        name="Ward",
        tip="raise it in the zone you're in; it soaks up the next trap there.",
        kept="No ward to raise, or one is raised in this zone already.",
    ),
    Kind.SCRY: Scry(
        key=Kind.SCRY.value,
        name="Scrying stone",
        short="Scry",
        tip="hold it up, then touch a stone; a trap in its sector is found.",
        kept="The scrying stone is put down.",
    ),
    Kind.HEART: Heart(
        key=Kind.HEART.value,
        name="Heart",
        tip="a life more for the zone you're in.",
        kept="No heart to give, or this zone has no lives to mend.",
    ),
    Kind.DOWSE: Rod(
        key=Kind.DOWSE.value,
        name="Dowsing rod",
        short="Dowse",
        tip="finds a trap the numbers already prove, near where you are.",
        kept="The numbers in sight prove no trap yet: the dowsing rod is kept.",
    ),
}
"""A vault's charms, by their kind."""
