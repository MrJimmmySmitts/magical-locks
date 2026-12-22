"""The vault's buttons on a phone's game screen (Flet): **Charms** and **Abandon vault**.

They go beside the title of arcadeshell's game screen (its host's ``extras``),
shown only while a Vault of the Ancients open to the arcanist is picked
(:meth:`VaultButtons.show`). Charms pops up what each charm does (they're
used from the buttons under the play, the spec's ``tools``) and the relics found; Abandon vault
asks first, then lets the vault go (:func:`magicallocks.vaultuse.abandon`) and
begins a new one. They need only the page, the game in play, where the vaults are
kept, the relics found, somewhere to say things and a way to begin again, so an
app showing the game on its own screen can have them too.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable, Collection
from typing import TYPE_CHECKING

import flet as ft
from arcadeshell.flet.help import show_help
from arcadeshell.flet.title_button import title_button

from magicallocks.vault import Vault
from magicallocks.vaultuse import abandon, in_play
from magicallocks.vaultwords import CHARMS, RELICS_BUTTON, charms_text, relic_lines
from magicallocks.words import ABANDON, ABANDONED, abandon_question

if TYPE_CHECKING:
    from arcadekit.core import ArcadeGame

    from magicallocks.arcanist import VaultKeeping


class VaultButtons:
    """Charms and Abandon vault, on ``page``: the vaults kept in ``vaults``."""

    def __init__(  # noqa: PLR0917 - what the buttons need of the screen and the app
        self,
        page: ft.Page,
        game: Callable[[], ArcadeGame | None],
        vaults: VaultKeeping | None,
        relics: Callable[[], Collection[str]],
        say: Callable[[str], None],
        again: Callable[[], None],
    ) -> None:
        """Make the buttons; ``game`` gives the one in play, ``again`` begins a new one."""
        self.page = page
        self.game = game
        self.vaults = vaults
        self.relics = relics
        self.say = say
        self.again = again
        self.charms = title_button(CHARMS, self.show_charms)
        self.abandon = title_button(ABANDON, self.ask_abandon)
        self.controls: list[ft.Control] = [self.charms, self.abandon]

    def show(self, *, shown: bool) -> None:
        """Show the buttons, or hide them (``shown``: the vault is picked, and open)."""
        self.charms.visible = self.abandon.visible = shown
        for button in self.controls:
            with contextlib.suppress(RuntimeError):  # not on the page yet
                button.update()

    def show_charms(self) -> ft.AlertDialog | None:
        """Pop up what the charms do, and the relics a tap away; return the pop-up."""
        game = self.game()
        if not isinstance(game, Vault) or not in_play(game):
            return None
        dialog = ft.AlertDialog(
            title=ft.Text(CHARMS),
            content=ft.Text(charms_text(game), size=14),
            actions=[
                ft.TextButton(RELICS_BUTTON, on_click=lambda _e: self.show_relics()),
                ft.TextButton("Close", on_click=lambda _e: self.page.pop_dialog()),
            ],
        )
        self.page.show_dialog(dialog)
        return dialog

    def show_relics(self) -> ft.AlertDialog:
        """Pop up the relics and lore pages found; return the pop-up."""
        self.page.pop_dialog()
        return show_help(self.page, RELICS_BUTTON, relic_lines(self.relics()))

    def ask_abandon(self) -> ft.AlertDialog | None:
        """Ask before abandoning the vault in play; return the question (``None``: no vault)."""
        game = self.game()
        if not isinstance(game, Vault) or not in_play(game):
            return None
        dialog = ft.AlertDialog(
            title=ft.Text(ABANDON),
            content=ft.Text(abandon_question(game), size=14),
            actions=[
                ft.TextButton("Keep playing", on_click=lambda _e: self.page.pop_dialog()),
                ft.TextButton("Abandon", on_click=lambda _e: self.abandoned(game)),
            ],
        )
        self.page.show_dialog(dialog)
        return dialog

    def abandoned(self, game: Vault) -> None:
        """Abandon ``game`` (the player said so) and begin a new vault."""
        self.page.pop_dialog()
        if abandon(game, self.vaults):
            self.again()
            self.say(ABANDONED)
