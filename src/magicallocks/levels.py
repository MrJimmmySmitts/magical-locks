"""Making the lock picked: a size, the vault, a run or a lesson, from its variant (no toolkit).

Every one is open to anyone from the start. (Until 0.16 each size of Classic opened once the one
before it had been opened a few times.)
"""

from __future__ import annotations

from magicallocks.arcanist import Arcanist
from magicallocks.hourglass import HOURGLASS, Run
from magicallocks.lessons import lesson_of, make_lesson
from magicallocks.lock import Lock, Size
from magicallocks.modes import mode_of, size_key
from magicallocks.vault import Vault


def make_lock(seed: int, variant: str, arcanist: Arcanist | None = None) -> Lock:
    """Return a new lock of ``variant``, a size and its mode.

    A lesson's variant is its guided lock, in the words of the arcanist's controls, and the
    Vault of the Ancients a :class:`~magicallocks.vault.Vault`: the one the arcanist keeps, if
    they keep one (:class:`~magicallocks.arcanist.VaultKeeping`). The Hourglass is a new
    :class:`~magicallocks.hourglass.Run`, whatever the mode, with what the arcanist has
    unlocked. An unknown size is the padlock; a size alone (``"beginner"``) is Hardcore, and an
    unknown mode Standard (:mod:`magicallocks.modes`).
    """
    who = arcanist or Arcanist()
    lesson = lesson_of(variant)
    if lesson is not None:
        return make_lesson(seed, lesson, who.controls)
    if size_key(variant) == HOURGLASS.key:
        return Run(seed) if who.glass is None else who.glass.run(seed)
    size, mode = Size.from_key(size_key(variant)), mode_of(variant)
    if size is Size.ANCIENTS:
        return Vault(seed, mode) if who.vaults is None else who.vaults.vault(seed, mode)
    return Lock(seed, size, mode)
