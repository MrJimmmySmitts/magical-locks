"""The game on a phone: arcadeshell's phone frame (:mod:`arcadeshell.flet.app`), Flet.

It shows :data:`~magicallocks.app.APP` (the title menu, then the game), with beside
the title the arcanist's level, the vault's **Charms** and **Abandon vault** (only while
the Vault of the Ancients is picked: :mod:`magicallocks.phone.vaultbar`) and **Locks**.
The theme follows the phone's light or dark mode, and the game pauses when the app goes
to the background. Run it with ``flet run`` on ``mobile/src`` (or the APK).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import flet as ft
from arcadekit.core import ArcadeGame
from arcadeshell.flet import app as frame

from magicallocks.app import APP
from magicallocks.keeper import Keeper
from magicallocks.phone.vaultbar import VaultButtons
from magicallocks.vaultuse import picked


def vault_controls(keeper: Keeper, phone: frame.PhoneHost) -> Sequence[ft.Control]:
    """Return Charms and Abandon vault, for beside the title: shown only for an open vault."""
    bar = keeper.bar
    if not isinstance(bar, VaultButtons):

        def game() -> ArcadeGame | None:
            return phone.screen.play.game if phone.screen is not None else None

        def again() -> None:
            if phone.screen is not None:
                phone.screen.new_game()

        made = VaultButtons(
            phone.page, game, keeper.vaults, lambda: keeper.save.relics, phone.say, again
        )
        keeper.picking = lambda variant: made.show(shown=picked(variant, keeper.save.opened))
        keeper.bar = bar = made
    bar.show(shown=picked(keeper.playing, keeper.save.opened))
    return bar.controls


PHONE = replace(APP, phone_extras=vault_controls)
"""The game on a phone, with the vault's buttons."""


def build(page: ft.Page, path: Path | None = None, seed: int | None = None) -> frame.Phone:
    """Put the game on ``page`` (the save at ``path``, or the phone's): its title menu."""
    return frame.build(page, PHONE, path, seed)


def main(page: ft.Page) -> None:
    """Flet's entry point: the game, full screen."""
    build(page)
