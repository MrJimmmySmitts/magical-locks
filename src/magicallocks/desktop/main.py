"""Starting the game on the desktop: ``python -m magicallocks`` (or ``MagicalLocks.pyw``).

arcadeshell's window (:mod:`arcadeshell.qt.app`) shows :data:`~magicallocks.app.APP`,
with the vault's Charms and Abandon vault, The Hourglass's Shards, and the Compendium beside
the title (:mod:`magicallocks.desktop.vaultbar`, :mod:`magicallocks.desktop.glassbar`,
:mod:`magicallocks.desktop.compendium`).
Options: ``--light`` for the light theme, ``--seed N`` for a set first lock. The save is kept in
:func:`~magicallocks.save.save_dir` (``MAGICALLOCKS_HOME`` to try it with a throwaway one).
``--smoke-test FILE`` checks a built copy (:mod:`magicallocks.desktop.smoke`).
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from arcadeshell.qt import app as frame

from magicallocks.app import APP
from magicallocks.desktop import smoke
from magicallocks.desktop.compendium import CompendiumButton
from magicallocks.desktop.glassbar import GlassButton
from magicallocks.desktop.tips import StoneTips
from magicallocks.desktop.vaultbar import VaultButtons

if TYPE_CHECKING:
    from arcadeshell.qt.app import GameWindow

    from magicallocks.keeper import Keeper


def add_buttons(keeper: Keeper, window: GameWindow) -> None:
    """Put the game's buttons beside ``window``'s title, and tips on its stones."""
    keeper.bar = VaultButtons(window.page, keeper.vaults, lambda: keeper.save.relics, window.say)
    keeper.unlocks = GlassButton(window.page, keeper.glass)
    CompendiumButton(window.page)
    StoneTips(window.page)


DESKTOP = replace(APP, desktop_extras=add_buttons)
"""The game in a window, with the vault's buttons and the run's."""


def main(arguments: list[str] | None = None) -> int:
    """Open the game's window and run until it's closed; return the exit status."""
    given = sys.argv[1:] if arguments is None else arguments
    if len(given) == 2 and given[0] == smoke.OPTION:
        return smoke.smoke_test(DESKTOP, Path(given[1]))
    return frame.main(DESKTOP, arguments)
