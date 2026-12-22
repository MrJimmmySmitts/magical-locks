"""The Hourglass's button on a phone's game screen (Flet): **Shards**, how many there are to pour.

It goes beside the title of arcadeshell's game screen (its host's ``extras``), shown only
while The Hourglass is picked (:meth:`GlassButton.show`). Tapped, it pauses the run and pops
up the jewellery box (:class:`~magicallocks.phone.jewelbox.JewelView`). It needs only the
page, the game screen and where the shards are kept, so an app showing the game on its own
screen can have it too.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from typing import TYPE_CHECKING

import flet as ft
from arcadekit.core import Phase
from arcadeshell.flet.title_button import title_button

from magicallocks.glasswords import BOX_TITLE, button_text
from magicallocks.hourglass import HOURGLASS
from magicallocks.jewelbox import JewelBox
from magicallocks.modes import size_key
from magicallocks.phone.jewelbox import JewelView

if TYPE_CHECKING:
    from arcadeshell.flet.screen import GameScreen

    from magicallocks.glasskeep import GlassKeeper

AROUND = 128.0  # pixels: the pop-up's own margins, both sides
SCREEN = 412.0  # pixels: a phone's width, until the page says


class GlassButton:
    """The jewellery box, on ``page``: the shards and crystals kept in ``keeper``."""

    def __init__(
        self,
        page: ft.Page,
        screen: Callable[[], GameScreen | None],
        keeper: GlassKeeper,
        moves: Callable[[], bool] = lambda: True,
    ) -> None:
        """Make the button; ``screen`` gives the game screen it's on, once there is one.

        ``moves``: whether things may be animated.
        """
        self.moves = moves
        self.page = page
        self.screen = screen
        self.keeper = keeper
        self.view: JewelView | None = None  # while the box is open
        self.button = title_button(BOX_TITLE, self.open, visible=False)

    def show(self, variant: str) -> None:
        """Show the button and its shards if ``variant`` is The Hourglass's, or hide it."""
        self.button.visible = size_key(variant) == HOURGLASS.key
        self.refresh()

    def refresh(self) -> None:
        """Show the shards there are now (as a run ends, or the box is closed)."""
        if self.button.visible:
            self.button.content = button_text(self.keeper.glass())
        with contextlib.suppress(RuntimeError):  # not on the page yet
            self.button.update()

    def open(self) -> JewelView | None:
        """Pause the run and pop up the jewellery box; return what's in the pop-up."""
        screen = self.screen()
        if screen is None:
            return None
        if screen.play.game.phase is Phase.PLAYING and not screen.play.paused:
            screen.toggle_pause()
        width = float(self.page.width or SCREEN) - AROUND
        self.view = JewelView(
            self.page, JewelBox(self.keeper, moves=self.moves()), screen.host.colours, width
        )
        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(BOX_TITLE),
                content=self.view.control,
                actions=[ft.TextButton("Close", on_click=lambda _e: self.page.pop_dialog())],
                scrollable=True,
                on_dismiss=lambda _e: self.closed(),
            )
        )
        self.refresh()
        return self.view

    def closed(self) -> None:
        """Keep what was poured; a crystal filled before the run began counts at once."""
        screen, view = self.screen(), self.view
        self.view = None
        filled = view is not None and view.box.close()
        if filled and screen is not None and screen.play.game.phase is Phase.READY:
            screen.new_game()
        self.refresh()
