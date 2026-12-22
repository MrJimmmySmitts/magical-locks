"""Which locks an arcanist can open: each size by clearing the one before it (no toolkit).

The trinket is open from the start, and so is the Vault of the Ancients (a long
game, not a harder lock: :data:`OPEN_FROM_START`). Each size after the trinket
opens once the size before it has been opened :data:`CLEARS` times, in any mode:
ten of the smallest, to learn on, fewer as the locks grow, and one of each of the
biggest, which take long enough by themselves. A size already opened once stays
open, whatever was cleared before it (a player who had it under an older rule keeps
it).

While the game is being tried out, :data:`ALL_OPEN` opens every size to anyone.
"""

from __future__ import annotations

from magicallocks.arcanist import Arcanist
from magicallocks.guided import GuidedLock
from magicallocks.hourglass import HOURGLASS, Run
from magicallocks.lessons import lesson_of
from magicallocks.lock import Closed, Lock, Size
from magicallocks.modes import mode_of, size_key
from magicallocks.vault import Vault

CLEARS = {
    Size.TRINKET: 10,
    Size.PADLOCK: 10,
    Size.COFFER: 8,
    Size.CHEST: 6,
    Size.STRONGBOX: 5,
    Size.DOOR: 4,
    Size.VAULT: 3,
    Size.RELIQUARY: 2,
    Size.SANCTUM: 1,
    Size.CITADEL: 1,
    Size.LABYRINTH: 1,
}
"""How many of each size to open, in any mode, to open the next (the archive and the vault
open none: the vault is open from the start)."""
OPEN_FROM_START = frozenset({Size.TRINKET, Size.ANCIENTS})
"""The sizes anyone can open: the first, and the Vault of the Ancients."""
ALL_OPEN = False
"""Every size open whatever's been cleared, for trying the game out (False: by :data:`CLEARS`)."""

_SIZES = tuple(Size)


def before(size: Size) -> Size | None:
    """Return the size before ``size``, whose clears open it (``None``: the first)."""
    at = _SIZES.index(size)
    return _SIZES[at - 1] if at else None


def after(size: Size) -> Size | None:
    """Return the size after ``size``, which its clears open (``None``: the last)."""
    at = _SIZES.index(size) + 1
    return _SIZES[at] if at < len(_SIZES) else None


def cleared(size: Size, arcanist: Arcanist) -> int:
    """Return how many locks of ``size`` the arcanist has opened, in every mode."""
    clears = arcanist.clears
    return sum(count for variant, count in clears.items() if size_key(variant) == size.key)


def closed(size: Size, arcanist: Arcanist) -> Closed | None:
    """Return what stops ``arcanist`` opening a lock of ``size`` (``None``: nothing does)."""
    first = before(size)
    if ALL_OPEN or first is None or size in OPEN_FROM_START or cleared(size, arcanist):
        return None
    more = CLEARS[first] - cleared(first, arcanist)
    return Closed(first, more) if more > 0 else None


def opened_by(size: Size, count_before: int, count_after: int) -> Size | None:
    """Return the size that opening ``size`` (``count_before`` times, now ``count_after``) opens.

    ``None`` if that count opened none: only the clear that reaches :data:`CLEARS`
    opens the next size.
    """
    following = after(size)
    if following is None or following in OPEN_FROM_START:
        return None
    if not count_before < CLEARS[size] <= count_after:
        return None
    return following


def make_lock(seed: int, variant: str, arcanist: Arcanist | None = None) -> Lock:
    """Return a new lock of ``variant``, a size and its mode (closed if not yet open).

    A lesson's variant is its guided lock, open to anyone, and the Vault of the
    Ancients a :class:`~magicallocks.vault.Vault`: the one the arcanist keeps, if
    they keep one (:class:`~magicallocks.arcanist.VaultKeeping`). The Hourglass is a new
    :class:`~magicallocks.hourglass.Run`, open to anyone, whatever the mode, with what the
    arcanist has unlocked. An unknown size is the padlock; a size alone
    (``"beginner"``) is Hardcore, and an unknown mode Standard (:mod:`magicallocks.modes`).
    """
    lesson = lesson_of(variant)
    if lesson is not None:
        return GuidedLock(seed, lesson)
    if size_key(variant) == HOURGLASS.key:
        glass = (arcanist or Arcanist()).glass
        return Run(seed) if glass is None else glass.run(seed)
    size = Size.from_key(size_key(variant))
    shut = closed(size, arcanist or Arcanist())
    if size is Size.ANCIENTS:
        kept = (arcanist or Arcanist()).vaults
        mode = mode_of(variant)
        return Vault(seed, shut, mode) if kept is None else kept.vault(seed, mode, shut)
    return Lock(seed, size, shut, mode_of(variant))
