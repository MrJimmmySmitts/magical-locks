"""The Hourglass's button on a game page (Qt): **Shards**, how many there are to pour.

It goes beside the title of arcadeshell's :class:`~arcadeshell.qt.page.GamePage` (its
``extras``) and shows only while a run is on the page. Pressed, it pauses the run and opens
the jewellery box (:class:`~magicallocks.desktop.jewelbox.JewelDialog`). It needs only the
page and where the shards are kept, so an app showing the game on its own page can have it.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from arcadekit.core import Phase
from arcadeshell.qt.style import set_kind
from PySide6.QtWidgets import QPushButton

from magicallocks.desktop.jewelbox import JewelDialog
from magicallocks.glasswords import BOX_TIP, button_text
from magicallocks.hourglass import Run

if TYPE_CHECKING:
    from arcadeshell.qt.page import GamePage

    from magicallocks.glasskeep import GlassKeeper


class GlassButton:
    """The jewellery box, on ``page``: the shards and crystals kept in ``keeper``."""

    def __init__(
        self, page: GamePage, keeper: GlassKeeper, moves: Callable[[], bool] = lambda: True
    ) -> None:
        """Put the button beside ``page``'s title; ``moves``: whether things may be animated."""
        self.moves = moves
        self.page = page
        self.keeper = keeper
        self.button = QPushButton()
        set_kind(self.button, kind="secondary", size="small")
        self.button.setToolTip(BOX_TIP)
        self.button.clicked.connect(lambda _checked=False: self.open())
        self._shown: tuple[object, int] | None = None
        page.extras.addWidget(self.button)
        page.view.changed.connect(self.show)
        self.show()

    def show(self) -> None:
        """Show the button only for a run (its shards read again only when they change)."""
        game = self.page.view.game
        self.button.setVisible(isinstance(game, Run))
        now = (game, self.keeper.changes)
        if isinstance(game, Run) and now != self._shown:
            self._shown = now
            self.button.setText(button_text(self.keeper.glass()))

    def make(self) -> JewelDialog:
        """Pause the run, and return the box to open."""
        view = self.page.view
        if view.game is not None and view.game.phase is Phase.PLAYING:
            view.set_paused(True)
        return JewelDialog(self.keeper, view.host.colours, self.page, moves=self.moves())

    def open(self) -> None:
        """Show the box until it's closed."""
        dialog = self.make()
        dialog.exec()
        self.closed(dialog)

    def closed(self, dialog: JewelDialog) -> None:
        """Keep what was poured; a crystal filled before the run began counts at once."""
        filled = dialog.box.close()
        game = self.page.view.game
        if filled and game is not None and game.phase is Phase.READY:
            self.page.new_game()
        self.show()
