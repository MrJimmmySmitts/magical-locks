"""How a lock forgives: Standard, Zen and Hardcore (no toolkit).

* **Standard** (the default): five lives. A trap going off costs one and resets
  the lock: the sectors cleared stay cleared, and the rest are charged again,
  their traps dealt afresh (:class:`~magicallocks.lock.Lock`). The last life
  spent, the lock stays shut.
* **Zen**: as Standard, but the lives never run out.
* **Hardcore**: one life, no reset: the first trap ends it, as the original.

A size and a mode are picked apart, and the screens join them into one variant
(:func:`arcadeshell.spec.join_variant`): ``"vault.zen"``. Hardcore's key is
``""``, so its variants are the sizes' own keys, and the records kept under
them before there were modes carry on as Hardcore's.
"""

from __future__ import annotations

from enum import Enum

from arcadeshell.spec import split_variant


class Mode(Enum):
    """A mode: (key, name, lives; ``None``: they never run out)."""

    STANDARD = ("standard", "Standard", 5)
    ZEN = ("zen", "Zen", None)
    HARDCORE = ("", "Hardcore", 1)

    def __init__(self, key: str, label: str, lives: int | None) -> None:
        """Unpack the member's value into named attributes."""
        self.key = key
        self.label = label
        self.lives = lives

    @property
    def resets(self) -> bool:
        """Return whether a trap going off resets the lock rather than ending it (with lives)."""
        return self is not Mode.HARDCORE

    @classmethod
    def from_key(cls, key: object) -> Mode:
        """Return the mode stored as ``key`` (Standard, the default, if there's none)."""
        return next((mode for mode in cls if mode.key == key), cls.STANDARD)


DIFFICULTY = "Difficulty"
"""What the list of modes is of, as the player reads it."""
MODES = tuple((mode.key, mode.label) for mode in Mode)
"""(key, name) for each mode, the default first: the game's modes."""


def mode_of(variant: str) -> Mode:
    """Return the mode of ``variant``, a size joined with its mode (``"beginner"``: Hardcore)."""
    return Mode.from_key(split_variant(variant)[1])


def size_key(variant: str) -> str:
    """Return the size's key in ``variant``, a size joined with its mode."""
    return split_variant(variant)[0]
