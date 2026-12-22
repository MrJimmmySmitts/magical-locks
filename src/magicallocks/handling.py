"""What the buttons on and under the play do, in whichever game has them (no toolkit).

A Vault of the Ancients and a run of The Hourglass both carry charms, a button each under
the play (the spec's ``tools``), and a run stops at each level for an upgrade to be picked
(its ``offer``). Any other lock has neither.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from magicallocks import vaultuse
from magicallocks.hourglass import Run
from magicallocks.runcharms import Charm
from magicallocks.runwords import run_tools, upgrades_offered

if TYPE_CHECKING:
    from arcadekit.core import ArcadeGame
    from arcadeshell.offer import Offer
    from arcadeshell.tools import Tool


def tools(game: ArcadeGame) -> tuple[Tool, ...]:
    """Return the charms ``game`` has to use, a button each (none: it has none in play)."""
    if isinstance(game, Run):
        return () if game.over else run_tools(game)
    return vaultuse.tools(game)


def use_tool(game: ArcadeGame, key: str) -> str:
    """Use the charm ``key`` in ``game``; return what to say (a run says it over the stones)."""
    if not isinstance(game, Run):
        return vaultuse.use_tool(game, key)
    game.use(Charm(key))
    return ""


def offer(game: ArcadeGame) -> Offer | None:
    """Return the upgrades ``game`` offers now (``None``: it offers none)."""
    return upgrades_offered(game) if isinstance(game, Run) else None


def choose(game: ArcadeGame, key: str) -> None:
    """Take the upgrade ``key`` in ``game``."""
    if isinstance(game, Run):
        game.take(key)
