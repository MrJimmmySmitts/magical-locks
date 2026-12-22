"""Who's at the lock: an :class:`Arcanist`, the locks opened, and their vaults (no toolkit).

The locks opened, counted by size and mode, open the bigger sizes
(:mod:`magicallocks.levels`). On its own, the game counts them in its save; an app
may bring its own count (such as the games won it has kept). A size opened before
stays open, so nothing once played is taken away.

The Vault of the Ancients is played over many sessions, so an arcanist may bring
somewhere to keep theirs (:class:`VaultKeeping`): the game's own files
(:class:`magicallocks.vaultkeep.VaultFiles`), or an app's. Without it, a vault
lasts as long as it's played.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from magicallocks.glasskeep import GlassKeeper
    from magicallocks.lock import Closed
    from magicallocks.modes import Mode
    from magicallocks.vault import Vault


class VaultKeeping(Protocol):
    """Somewhere the arcanist's vaults are kept, one for each mode."""

    def vault(self, seed: int, mode: Mode, closed: Closed | None) -> Vault:
        """Return the vault kept in ``mode`` (new, from ``seed``, if none), kept as it changes."""
        ...

    def forget(self, mode: Mode) -> None:
        """Let ``mode``'s kept vault go (abandoned): the next is a new one."""
        ...


@dataclass(frozen=True)
class Arcanist:
    """The locks the arcanist has opened, by variant: a size and its mode (``"vault.zen"``).

    ``vaults`` is where their Vaults of the Ancients are kept (``None``: nowhere), and
    ``glass`` their shards and crystals for The Hourglass (``None``: they have none).
    """

    clears: Mapping[str, int] = field(default_factory=dict)
    vaults: VaultKeeping | None = field(default=None, compare=False)
    glass: GlassKeeper | None = field(default=None, compare=False)
