"""Which locks an arcanist can open: the level each size opens at (no toolkit).

The padlock is open from the start; the chest, the door, the vault and the
sanctum open as the arcanist's level grows (:data:`OPENS`). A size already
opened once stays open (:attr:`~magicallocks.arcanist.Arcanist.opened`).

While the game is being tried out, :data:`ALL_OPEN` opens every size to anyone.
"""

from __future__ import annotations

from magicallocks.arcanist import Arcanist
from magicallocks.lock import Lock, Size

OPENS = {Size.PADLOCK: 1, Size.CHEST: 3, Size.DOOR: 6, Size.VAULT: 8, Size.SANCTUM: 10}
"""The arcanist level at which each size opens."""
ALL_OPEN = True
"""Every size open whatever the level, for trying the game out (False: by :data:`OPENS`)."""


def can_open(size: Size, arcanist: Arcanist) -> bool:
    """Return whether ``arcanist`` can open a lock of ``size``."""
    return ALL_OPEN or arcanist.level >= OPENS[size] or size.key in arcanist.opened


def make_lock(seed: int, key: str, arcanist: Arcanist | None = None) -> Lock:
    """Return a new lock of the size ``key`` (the padlock if unknown), closed if not yet open."""
    size = Size.from_key(key)
    arcanist = arcanist or Arcanist()
    return Lock(seed, size, None if can_open(size, arcanist) else OPENS[size])
