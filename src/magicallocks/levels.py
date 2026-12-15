"""Which locks an arcanist can open: the level each size opens at (no toolkit).

The padlock is open from the start; the chest, the door, the vault, the
sanctum, the citadel, the labyrinth and the archive open as the arcanist's
level grows (:data:`OPENS`). A size already opened once, in any mode, stays
open (:attr:`~magicallocks.arcanist.Arcanist.opened`).

While the game is being tried out, :data:`ALL_OPEN` opens every size to anyone.
"""

from __future__ import annotations

from magicallocks.arcanist import Arcanist
from magicallocks.lock import Lock, Size
from magicallocks.modes import mode_of, size_key

OPENS = {
    Size.PADLOCK: 1,
    Size.CHEST: 3,
    Size.DOOR: 6,
    Size.VAULT: 8,
    Size.SANCTUM: 10,
    Size.CITADEL: 12,
    Size.LABYRINTH: 15,
    Size.ARCHIVE: 20,
}
"""The arcanist level at which each size opens."""
ALL_OPEN = True
"""Every size open whatever the level, for trying the game out (False: by :data:`OPENS`)."""


def can_open(size: Size, arcanist: Arcanist) -> bool:
    """Return whether ``arcanist`` can open a lock of ``size`` (opened before in any mode)."""
    opened = {size_key(variant) for variant in arcanist.opened}
    return ALL_OPEN or arcanist.level >= OPENS[size] or size.key in opened


def make_lock(seed: int, variant: str, arcanist: Arcanist | None = None) -> Lock:
    """Return a new lock of ``variant``, a size and its mode (closed if not yet open).

    An unknown size is the padlock; a size alone (``"beginner"``) is Hardcore, and
    an unknown mode Standard (:mod:`magicallocks.modes`).
    """
    size = Size.from_key(size_key(variant))
    arcanist = arcanist or Arcanist()
    closed = None if can_open(size, arcanist) else OPENS[size]
    return Lock(seed, size, closed, mode_of(variant))
