"""What a player does with a Vault of the Ancients beside its stones (no toolkit).

Using a charm (a ward raised, a scrying stone held up, a heart given) is done from
the buttons under the play (the spec's ``tools``: :func:`tools`, :func:`use_tool`), and
abandoning a vault for a new one from a button beside the game's name, the
game's own (:mod:`magicallocks.desktop.vaultbar`, :mod:`magicallocks.phone.vaultbar`)
or an app's; these are the rules those buttons follow, so every one of them
plays the same.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from magicallocks.arcanist import Arcanist
from magicallocks.finds import Kind
from magicallocks.levels import closed
from magicallocks.lock import Size
from magicallocks.modes import size_key
from magicallocks.vault import Vault
from magicallocks.vaultwords import NOT_USED, SCRYING, charm_tools

if TYPE_CHECKING:
    from arcadekit.core import ArcadeGame
    from arcadeshell.tools import Tool

    from magicallocks.arcanist import VaultKeeping


def in_play(game: ArcadeGame | None) -> bool:
    """Return whether ``game`` is a vault in play: its charms can be used, or it abandoned."""
    return isinstance(game, Vault) and game.closed is None and not game.over


def picked(variant: str, opened: Mapping[str, int]) -> bool:
    """Return whether ``variant`` is the vault's, and it's open to one who opened ``opened``.

    (For a screen that shows its buttons by the variant picked, before the game is made.)
    """
    return size_key(variant) == Size.ANCIENTS.key and (
        closed(Size.ANCIENTS, Arcanist(dict(opened))) is None
    )


def use_charm(game: ArcadeGame | None, kind: Kind) -> str:
    """Use a charm of ``kind`` in ``game``, if it's a vault in play; return what to say.

    A ward, a heart or a dowsing rod says so over the stones when it's used
    (nothing to say here); a scrying stone held up says to touch a stone.
    """
    if not isinstance(game, Vault) or not in_play(game):
        return ""
    if kind is Kind.SCRY:
        return SCRYING if game.hold_scrying() else NOT_USED[kind]
    use = {Kind.WARD: game.raise_ward, Kind.HEART: game.mend, Kind.DOWSE: game.dowse}[kind]
    return "" if use() else NOT_USED[kind]


def tools(game: ArcadeGame) -> tuple[Tool, ...]:
    """Return the charms ``game`` has to use, a button each (none: it's no vault in play)."""
    return charm_tools(game) if isinstance(game, Vault) and in_play(game) else ()


def use_tool(game: ArcadeGame, key: str) -> str:
    """Use the charm ``key`` (its kind's value) in ``game``; return what to say."""
    return use_charm(game, Kind(key))


def abandon(game: ArcadeGame | None, vaults: VaultKeeping | None) -> bool:
    """Abandon ``game``, if it's a vault in play: it's no longer kept in ``vaults``.

    Return whether it was one (a new game then begins a new vault).
    """
    if not isinstance(game, Vault) or not in_play(game):
        return False
    game.forget()
    if vaults is not None:
        vaults.forget(game.mode)
    return True
