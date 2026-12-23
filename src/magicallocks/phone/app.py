"""The game on a phone: arcadeshell's phone frame (:mod:`arcadeshell.flet.app`), Flet.

It shows :data:`~magicallocks.app.APP` (the title menu, then the game), with beside
the title the arcanist's level, the vault's **Charms** and **Abandon vault** (only while
the Vault of the Ancients is picked: :mod:`magicallocks.phone.vaultbar`), **Shards** (only
while The Hourglass is: :mod:`magicallocks.phone.glassbar`), the **Compendium**
(:mod:`magicallocks.phone.compendium`) and **Locks**.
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
from magicallocks.phone.compendium import CompendiumButton
from magicallocks.phone.glassbar import GlassButton
from magicallocks.phone.vaultbar import VaultButtons
from magicallocks.vaultuse import picked


def controls(keeper: Keeper, phone: frame.PhoneHost) -> Sequence[ft.Control]:
    """Return the buttons beside the title: a mode's own only in it, and the Compendium."""
    bar, unlocks = keeper.bar, keeper.unlocks
    if not isinstance(bar, VaultButtons) or not isinstance(unlocks, GlassButton):

        def game() -> ArcadeGame | None:
            return phone.screen.play.game if phone.screen is not None else None

        def again() -> None:
            if phone.screen is not None:
                phone.screen.new_game()

        made = VaultButtons(
            phone.page, game, keeper.vaults, lambda: keeper.save.relics, phone.say, again
        )
        glass = GlassButton(phone.page, lambda: phone.screen, keeper.glass)

        def picking(variant: str) -> None:
            made.show(shown=picked(variant))
            glass.show(variant)

        keeper.picking = picking
        keeper.bar, keeper.unlocks = bar, unlocks = made, glass
        keeper.settled = glass.refresh
    keeper.picking(keeper.playing)
    compendium = CompendiumButton(phone.page, lambda: phone.screen)
    return [*bar.controls, unlocks.button, compendium.button]


PHONE = replace(APP, phone_extras=controls)
"""The game on a phone, with the vault's buttons and the run's."""


def build(page: ft.Page, path: Path | None = None, seed: int | None = None) -> frame.Phone:
    """Put the game on ``page`` (the save at ``path``, or the phone's): its title menu."""
    return frame.build(page, PHONE, path, seed)


def main(page: ft.Page) -> None:
    """Flet's entry point: the game, full screen."""
    build(page)
