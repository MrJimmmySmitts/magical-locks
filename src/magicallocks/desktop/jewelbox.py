"""The jewellery box on the desktop (Qt): drawn, a crystal picked by a click, and filled."""

from __future__ import annotations

from typing import TYPE_CHECKING

from arcadeshell.qt.style import set_kind
from PySide6.QtCore import QElapsedTimer, Qt, QTimer, Signal
from PySide6.QtGui import QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
from sketchkit.fit import Fit
from sketchkit.qt.sketch import QtSketch

from magicallocks.drawing import jewels
from magicallocks.glasswords import (
    ADD_ONE,
    BOX_TITLE,
    FROM_NEXT,
    crystal_text,
    fill_text,
    picked_title,
    shards_text,
)
from magicallocks.jewelbox import JewelBox
from magicallocks.palette import ours

if TYPE_CHECKING:
    from sketchkit.palette import Palette

    from magicallocks.glasskeep import GlassKeeper

ACROSS, DOWN = 480, 352  # the box as drawn, in pixels
FRAME_MS = 16  # between frames, while shards pour


class BoxView(QWidget):
    """The box, drawn (the drawing is shared: :mod:`magicallocks.drawing.jewels`)."""

    picked = Signal(str)
    """An unlock's place was clicked: its key."""

    def __init__(self, box: JewelBox, colours: Palette) -> None:
        """Draw ``box`` in the game's own theme for ``colours``."""
        super().__init__()
        self.box = box
        self.colours = ours(colours)
        self.setFixedSize(ACROSS, DOWN)
        self._frames = QTimer(self)
        self._frames.setInterval(FRAME_MS)
        self._frames.timeout.connect(self._frame)
        self._clock = QElapsedTimer()
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def fit(self) -> Fit:
        """Return how the box's units sit on the view."""
        return Fit.of(jewels.WIDTH, jewels.HEIGHT, self.width(), self.height(), 0.0)

    def show_box(self) -> None:
        """Draw the box as it is now, and on while shards are pouring."""
        if not self.box.pouring.still and not self._frames.isActive():
            self._clock.start()
            self._frames.start()
        self.update()

    def _frame(self) -> None:
        self.box.pouring.tick(self._clock.restart() / 1000)
        if self.box.pouring.still:
            self._frames.stop()
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Pick the unlock clicked."""
        at = self.fit().to_game(event.position().x(), event.position().y())
        key = jewels.unlock_at(at.x, at.y)
        if key is not None:
            self.picked.emit(key)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Draw the box."""
        del event
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            jewels.draw(
                QtSketch(painter, self.fit(), self.colours), self.box.pouring, self.box.picked.key
            )
        finally:
            painter.end()


class JewelDialog(QDialog):
    """The box, what's picked in it, and the buttons that pour shards."""

    def __init__(
        self,
        keeper: GlassKeeper,
        colours: Palette,
        parent: QWidget | None = None,
        *,
        moves: bool = True,
    ) -> None:
        """Open the box kept in ``keeper`` (``moves``: its shards are seen pouring in)."""
        super().__init__(parent)
        self.setWindowTitle(BOX_TITLE)
        self.box = JewelBox(keeper, moves=moves)
        self.view = BoxView(self.box, colours)
        self.view.picked.connect(self.pick)
        self.shards, self.title, self.words = QLabel(), QLabel(), QLabel()
        for label in (self.shards, self.title, self.words):
            label.setTextFormat(Qt.TextFormat.PlainText)
        bold = self.title.font()
        bold.setBold(True)
        self.title.setFont(bold)
        self.one, self.fill, close = QPushButton(ADD_ONE), QPushButton(), QPushButton("Close")
        for button in (self.one, close):
            set_kind(button, kind="secondary")
        set_kind(self.fill, kind="primary")
        self.one.clicked.connect(lambda: self.pour(1))
        self.fill.clicked.connect(lambda: self.pour(self.box.fits))
        close.clicked.connect(self.accept)
        for button in (self.one, self.fill, close):
            button.setAutoDefault(False)
        buttons = QHBoxLayout()
        buttons.setSpacing(12)
        buttons.addWidget(self.one)
        buttons.addWidget(self.fill)
        buttons.addStretch(1)
        buttons.addWidget(close)
        column = QVBoxLayout(self)
        column.setContentsMargins(24, 24, 24, 24)
        column.setSpacing(12)
        for widget in (self.shards, self.view, self.title, self.words, QLabel(FROM_NEXT)):
            column.addWidget(widget)
        column.addLayout(buttons)
        self.show_box()

    def show_box(self) -> None:
        """Show the shards left, and the picked unlock as it is now."""
        box = self.box
        self.shards.setText(f"You have {shards_text(box.glass.shards)}")
        self.title.setText(picked_title(box))
        self.words.setText(f"{box.picked.text}\n{crystal_text(box)}")
        self.fill.setText(fill_text(box))
        self.one.setEnabled(box.fits > 0)
        self.fill.setEnabled(box.fits > 0)
        self.view.show_box()

    def pick(self, key: str) -> None:
        """Pick the unlock ``key``."""
        self.box.pick(key)
        self.show_box()

    def pour(self, shards: int) -> None:
        """Pour ``shards`` into the picked unlock's next crystal."""
        self.box.pour(shards)
        self.show_box()
