"""The compendium on a phone's game screen (Flet): its button, and what it pops up.

**Compendium** goes beside the title of arcadeshell's game screen (its host's ``extras``) in
every mode. Tapped, it pauses the game and pops up the words' meanings
(:mod:`magicallocks.compendium`) at the page for what's being played. It needs only the page
and the game screen, so an app showing the game on its own screen can have it too.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

import flet as ft
from arcadekit.core import Phase
from arcadeshell.flet.title_button import title_button

from magicallocks.compendium import COMPENDIUM, PAGES, Page, page_for
from magicallocks.controls import Controls

if TYPE_CHECKING:
    from arcadeshell.flet.screen import GameScreen


class CompendiumButton:
    """The button that opens the compendium, on ``page``."""

    def __init__(self, page: ft.Page, screen: Callable[[], GameScreen | None]) -> None:
        """Make the button; ``screen`` gives the game screen it's on, once there is one."""
        self.page = page
        self.screen = screen
        self.button = title_button(COMPENDIUM, self.open)

    def open(self) -> ft.AlertDialog | None:
        """Pause the game and pop up the compendium; return the pop-up."""
        screen = self.screen()
        if screen is None:
            return None
        play = screen.play
        if play.game.phase is Phase.PLAYING and not play.paused:
            screen.toggle_pause()
        controls = Controls.used(hold=play.spec.tap_flags, touch=True)
        dialog = ft.AlertDialog(
            title=ft.Text(COMPENDIUM),
            actions=[ft.TextButton("Close", on_click=lambda _e: self.page.pop_dialog())],
            scrollable=True,
        )

        def show(page: Page) -> None:
            dialog.content = _content(page, controls, turn)

        def turn(page: Page) -> None:
            show(page)
            dialog.update()

        show(page_for(play.variant))
        self.page.show_dialog(dialog)
        return dialog


def _content(page: Page, controls: Controls, turn: Callable[[Page], None]) -> ft.Column:
    """Return ``page``, under a button for each page that calls ``turn``."""

    def button(each: Page) -> ft.Control:
        kind = ft.FilledButton if each is page else ft.OutlinedButton
        return kind(each.name, on_click=lambda _e: turn(each))

    rows: list[ft.Control] = [
        ft.Row([button(each) for each in PAGES], wrap=True, spacing=8, run_spacing=8)
    ]
    for section in page.sections:
        rows.append(ft.Text(section.heading, size=18, weight=ft.FontWeight.BOLD))
        for term in section.terms:
            words: list[ft.Control] = [
                ft.Text(term.name, size=14, weight=ft.FontWeight.BOLD),
                ft.Text(controls.put(term.text), size=14),
            ]
            rows.append(ft.Column(words, spacing=0, tight=True))
    return ft.Column(rows, spacing=12, tight=True)
