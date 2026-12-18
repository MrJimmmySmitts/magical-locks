"""The game on a phone: arcadeshell's game screen, on a page of its own (Flet).

:class:`PhoneHost` is the screen's host: a :class:`~magicallocks.keeper.Keeper` for
the save, on the page, with beside the title the arcanist's level, **Charms** (a
ward, a scrying stone or a heart to use, and the relics found), **Abandon vault**
(only while the Vault of the Ancients is picked, asking first) and **Locks**.
The theme follows the phone's light or dark mode. The game pauses when the app
goes to the background. Run it with ``flet run`` on ``mobile/src`` (or the APK).
"""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import TYPE_CHECKING, Any

import flet as ft
from arcadeshell.flet.help import show_help
from arcadeshell.flet.screen import GameScreen

from magicallocks.arcanist import Arcanist
from magicallocks.finds import CHARMS as CHARM_KINDS
from magicallocks.finds import Kind
from magicallocks.keeper import Keeper, abandonable
from magicallocks.levels import closed
from magicallocks.lock import Size
from magicallocks.modes import size_key
from magicallocks.palette import DARK, LIGHT
from magicallocks.save import NAME, save_dir
from magicallocks.spec import SPEC
from magicallocks.vault import Vault
from magicallocks.vaultwords import CHARMS, RELICS_BUTTON, charm_label, charms_text, relic_lines
from magicallocks.words import ABANDON, ABANDONED, abandon_question, arcanist_text, record_lines

if TYPE_CHECKING:
    from arcadeshell.spec import GameSpec


class PhoneHost(Keeper):
    """The game's keeper on a phone's page: arcadeshell's ``FletHost``."""

    def __init__(self, page: ft.Page, path: Path) -> None:
        """Keep the save at ``path`` for the screen on ``page``, in the phone's light or dark."""
        self.page = page
        self.arcanist = ft.Text("", size=12)
        self.abandon = ft.TextButton(ABANDON, on_click=lambda _e: self.ask_abandon())
        self.charms = ft.TextButton(CHARMS, on_click=lambda _e: self.show_charms())
        self.screen: GameScreen | None = None  # (set once it's built)
        light = page.platform_brightness == ft.Brightness.LIGHT
        super().__init__(path, LIGHT if light else DARK, self.say, self.show_arcanist)

    def say(self, message: str) -> None:
        """Show ``message`` at the bottom of the screen."""
        self.page.show_dialog(ft.SnackBar(ft.Text(message)))

    def extras(self, spec: GameSpec[Any]) -> list[ft.Control]:
        """Return the arcanist's level, Abandon vault and Locks, for beside the title."""
        self.show_arcanist()
        locks = ft.TextButton("Locks", on_click=lambda _e: self.show_locks())
        self._show_abandon(self.variant(spec))
        return [self.arcanist, self.charms, self.abandon, locks]

    def remember_variant(self, spec: GameSpec[Any], variant: str) -> None:
        """Remember ``variant``, and show Abandon vault only if it's the vault's."""
        super().remember_variant(spec, variant)
        self._show_abandon(variant)
        with contextlib.suppress(RuntimeError):  # not on the page yet
            self.abandon.update()
            self.charms.update()

    def _show_abandon(self, variant: str) -> None:
        shut = closed(Size.ANCIENTS, Arcanist(self.save.opened))
        self.abandon.visible = size_key(variant) == Size.ANCIENTS.key and shut is None
        self.charms.visible = self.abandon.visible

    def show_charms(self) -> ft.AlertDialog | None:
        """Pop up the charms carried: use one, or see the relics; return the pop-up."""
        game = self.screen.play.game if self.screen is not None else None
        if not isinstance(game, Vault) or not abandonable(game):
            return None
        uses = [
            ft.TextButton(
                charm_label(game, kind),
                disabled=not game.hoard.ready(kind),
                on_click=lambda _e, kind=kind: self.use(game, kind),
            )
            for kind in CHARM_KINDS
        ]
        dialog = ft.AlertDialog(
            title=ft.Text(CHARMS),
            content=ft.Column([ft.Text(charms_text(game), size=14), *uses], tight=True),
            actions=[
                ft.TextButton(RELICS_BUTTON, on_click=lambda _e: self.show_relics()),
                ft.TextButton("Close", on_click=lambda _e: self.page.pop_dialog()),
            ],
        )
        self.page.show_dialog(dialog)
        return dialog

    def use(self, game: Vault, kind: Kind) -> None:
        """Use a charm of ``kind`` (the player chose it), and say what came of it."""
        self.page.pop_dialog()
        said = self.use_charm(game, kind)
        if said:
            self.say(said)

    def show_relics(self) -> ft.AlertDialog:
        """Pop up the relics and lore pages found; return the pop-up."""
        self.page.pop_dialog()
        return show_help(self.page, RELICS_BUTTON, relic_lines(self.save.relics))

    def ask_abandon(self) -> ft.AlertDialog | None:
        """Ask before abandoning the vault in play; return the question (``None``: no vault)."""
        game = self.screen.play.game if self.screen is not None else None
        if not isinstance(game, Vault) or not abandonable(game):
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
        if self.abandon_vault(game) and self.screen is not None:
            self.screen.new_game()
            self.say(ABANDONED)

    def show_arcanist(self) -> None:
        """Show the arcanist's level and experience."""
        self.arcanist.value = arcanist_text(self.progress)
        with contextlib.suppress(RuntimeError):  # not on the page yet
            self.arcanist.update()

    def show_locks(self) -> ft.AlertDialog:
        """Pop up the locks opened and the fastest times; return the pop-up."""
        return show_help(self.page, "Locks", record_lines(self.save))


def build(page: ft.Page, path: Path | None = None, seed: int | None = None) -> GameScreen:
    """Put the game on ``page`` (the save at ``path``, or the phone's), and start it."""
    page.title = "Magical Locks"
    host = PhoneHost(page, path or save_dir() / NAME)
    page.bgcolor = host.colours.bg
    screen = GameScreen(host, SPEC, seed)
    host.screen = screen
    page.add(ft.SafeArea(ft.Container(screen.control, padding=12, expand=True), expand=True))

    def lifecycle(event: ft.AppLifecycleStateChangeEvent) -> None:
        if event.state == ft.AppLifecycleState.RESUME:
            screen.start()
        elif event.state in (ft.AppLifecycleState.PAUSE, ft.AppLifecycleState.HIDE):
            screen.stop()

    page.on_app_lifecycle_state_change = lifecycle
    screen.start()
    return screen


def main(page: ft.Page) -> None:
    """Flet's entry point: the game, full screen."""
    build(page)
