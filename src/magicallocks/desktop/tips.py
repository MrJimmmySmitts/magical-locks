"""The tooltips over a lock on the desktop (Qt): :mod:`magicallocks.tips`, where the pointer rests.

It needs only arcadeshell's game page, so an app showing the game on its own page can have them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QObject, QRect
from PySide6.QtGui import QHelpEvent
from PySide6.QtWidgets import QToolTip

from magicallocks.controls import Controls
from magicallocks.lock import Lock
from magicallocks.tips import LIVES_TIP, TRAPS_TIP, stone_tip

if TYPE_CHECKING:
    from arcadeshell.qt.page import GamePage


class StoneTips(QObject):
    """Tooltips for the stones on ``page``, and for the figures over them."""

    def __init__(self, page: GamePage) -> None:
        """Listen for the pointer resting on ``page``'s play area."""
        super().__init__(page)
        self.page = page
        page.view.installEventFilter(self)
        bar = page.bar
        for label in (bar.score, bar.score_caption):
            label.setToolTip(TRAPS_TIP)
        for label in (bar.status, bar.status_caption):
            label.setToolTip(LIVES_TIP)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt's name
        """Show the tip of the stone under the pointer, until it leaves that stone."""
        if not isinstance(event, QHelpEvent) or event.type() != QEvent.Type.ToolTip:
            return super().eventFilter(watched, event)
        play = self.page.view.play
        words = ""
        around = QRect()
        if play is not None and not (play.hidden or play.mapping or play.too_far):
            fit = play.fit()
            x, y = fit.to_game(event.pos().x(), event.pos().y())
            if isinstance(play.game, Lock):
                controls = Controls.used(hold=play.spec.tap_flags, touch=False)
                words = controls.put(stone_tip(play.game, x, y))
            left, top = fit.to_screen(int(x), int(y))
            right, foot = fit.to_screen(int(x) + 1, int(y) + 1)
            around = QRect(int(left), int(top), int(right - left), int(foot - top))
        if words:
            QToolTip.showText(event.globalPos(), words, self.page.view, around)
        else:
            QToolTip.hideText()
        return True
