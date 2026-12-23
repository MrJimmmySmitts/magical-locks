"""Who's at the lock: an :class:`Arcanist`, their vaults and their controls (no toolkit).

The Vault of the Ancients is played over many sessions, so an arcanist may bring
somewhere to keep theirs (:class:`VaultKeeping`): the game's own files
(:class:`magicallocks.vaultkeep.VaultFiles`), or an app's. Without it, a vault
lasts as long as it's played.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol

from magicallocks.controls import Controls

if TYPE_CHECKING:
    from magicallocks.glasskeep import GlassKeeper
    from magicallocks.modes import Mode
    from magicallocks.vault import Vault


class VaultKeeping(Protocol):
    """Somewhere the arcanist's vaults are kept, one for each mode."""

    def vault(self, seed: int, mode: Mode) -> Vault:
        """Return the vault kept in ``mode`` (new, from ``seed``, if none), kept as it changes."""
        ...

    def forget(self, mode: Mode) -> None:
        """Let ``mode``'s kept vault go (abandoned): the next is a new one."""
        ...


@dataclass(frozen=True)
class Arcanist:
    """What the arcanist brings to a lock.

    ``vaults`` is where their Vaults of the Ancients are kept (``None``: nowhere),
    ``glass`` their shards and crystals for The Hourglass (``None``: they have none), and
    ``controls`` how they play, for the tutorials to say.
    """

    vaults: VaultKeeping | None = field(default=None, compare=False)
    glass: GlassKeeper | None = field(default=None, compare=False)
    controls: Controls = Controls.CLICK
