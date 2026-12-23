"""The compendium on a game page (Qt): its button, and what it opens.

**Compendium** goes beside the title of arcadeshell's :class:`~arcadeshell.qt.page.GamePage`
(its ``extras``) in every mode. Pressed, it pauses the game and opens the words' meanings
(:mod:`magicallocks.compendium`) at the page for what's being played, in the words of the
controls in use. It needs only the page, so an app showing the game on its own page can have
it too.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from arcadekit.core import Phase
from arcadeshell.qt.style import set_kind
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from magicallocks.compendium import COMPENDIUM, COMPENDIUM_TIP, PAGES, Page, page_for
from magicallocks.controls import Controls

if TYPE_CHECKING:
    from arcadeshell.qt.page import GamePage

ACROSS, DOWN = 560, 600  # the dialog, in pixels
MARGIN = 24
GAP = 12
NAME_WIDTH = 150  # the column of names
TEXT, HEADING = 14, 19  # the words' sizes, in pixels


class CompendiumDialog(QDialog):
    """The compendium, a page at a time."""

    def __init__(self, page: Page, controls: Controls, parent: QWidget | None = None) -> None:
        """Open it at ``page``, in the words of ``controls``."""
        super().__init__(parent)
        self.setWindowTitle(COMPENDIUM)
        self.controls = controls
        self.resize(ACROSS, DOWN)
        self.pages = {each.name: QPushButton(each.name) for each in PAGES}
        row = QHBoxLayout()
        row.setSpacing(8)
        for each, button in zip(PAGES, self.pages.values(), strict=True):
            button.setAutoDefault(False)
            button.clicked.connect(lambda _checked=False, to=each: self.show_page(to))
            row.addWidget(button)
        row.addStretch(1)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QFrame.Shape.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.area.viewport().setAutoFillBackground(False)  # (on the dialog's own colour)
        close = QPushButton("Close")
        set_kind(close, kind="secondary")
        close.clicked.connect(self.accept)
        foot = QHBoxLayout()
        foot.addStretch(1)
        foot.addWidget(close)
        column = QVBoxLayout(self)
        column.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        column.setSpacing(GAP)
        column.addLayout(row)
        column.addWidget(self.area, 1)
        column.addLayout(foot)
        self.show_page(page)

    def show_page(self, page: Page) -> None:
        """Show ``page``, from its top."""
        self.page = page
        for each, button in self.pages.items():
            set_kind(button, kind="primary" if each == page.name else "secondary")
        body = QWidget()
        column = QVBoxLayout(body)
        column.setContentsMargins(0, 0, GAP, 0)
        column.setSpacing(GAP)
        for section in page.sections:
            column.addWidget(_words(section.heading, size=HEADING))
            for term in section.terms:
                row = QHBoxLayout()
                row.setSpacing(GAP)
                name = _words(term.name)
                name.setFixedWidth(NAME_WIDTH)
                row.addWidget(name)
                row.addWidget(_words(self.controls.put(term.text), bold=False), 1)
                column.addLayout(row)
        column.addStretch(1)
        self.area.setWidget(body)
        body.setAutoFillBackground(False)  # (which setWidget turns on)


def _words(text: str, *, bold: bool = True, size: int = TEXT) -> QLabel:
    """Return a label of plain ``text``, wrapped, its top in line with its neighbour's."""
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
    weight = "bold" if bold else "normal"  # (set as the app's own stylesheet sets its text)
    label.setStyleSheet(f"font-size: {size}px; font-weight: {weight};")
    return label


class CompendiumButton:
    """The button that opens the compendium, on ``page``."""

    def __init__(self, page: GamePage) -> None:
        """Put the button beside ``page``'s title."""
        self.page = page
        self.button = QPushButton(COMPENDIUM)
        set_kind(self.button, kind="secondary", size="small")
        self.button.setToolTip(COMPENDIUM_TIP)
        self.button.clicked.connect(lambda _checked=False: self.make().exec())
        page.extras.addWidget(self.button)

    def make(self) -> CompendiumDialog:
        """Pause the game, and return the compendium to open."""
        view = self.page.view
        if view.game is not None and view.game.phase is Phase.PLAYING:
            view.set_paused(True)
        hold = view.spec is not None and view.spec.tap_flags
        return CompendiumDialog(
            page_for(view.variant), Controls.used(hold=hold, touch=False), self.page
        )
