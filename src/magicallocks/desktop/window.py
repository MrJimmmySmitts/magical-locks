"""The game's window: arcadeshell's game page, the arcanist's level, the locks opened, the theme.

The page (the score bar, the lock, pausing, the five sizes and the fastest
time) is arcadeshell's :class:`~arcadeshell.qt.page.GamePage`; the save is kept
by a :class:`~magicallocks.keeper.Keeper`. Beside the title: the arcanist's
level and experience, the vault's **Charms** and **Abandon vault** (only while a
Vault of the Ancients is played: :mod:`magicallocks.desktop.vaultbar`), **Locks**
(what's been opened), and the theme. What the game says shows in the status bar.
"""

from __future__ import annotations

from pathlib import Path

from arcadeshell.qt.page import GamePage
from arcadeshell.qt.style import set_kind
from PySide6.QtGui import QCloseEvent, QShowEvent
from PySide6.QtWidgets import QLabel, QMainWindow, QMessageBox, QPushButton, QVBoxLayout, QWidget

from magicallocks.desktop.style import stylesheet
from magicallocks.desktop.vaultbar import VaultButtons
from magicallocks.keeper import Keeper
from magicallocks.palette import DARK, LIGHT
from magicallocks.spec import SPEC
from magicallocks.words import arcanist_text, record_lines

SAID_MS = 8000  # how long the status bar shows what's said
TITLE = "Magical Locks"


class LocksWindow(QMainWindow):
    """The locks, in a window of their own; the save is kept at ``path``."""

    def __init__(self, path: Path, *, light: bool = False, seed: int | None = None) -> None:
        """Open the save at ``path`` and put a lock on the page (from ``seed``, or random)."""
        super().__init__()
        self.setWindowTitle(TITLE)
        self.resize(1000, 800)
        self.statusBar()  # (the keeper may have something to say at once)
        self.keeper = Keeper(path, LIGHT if light else DARK, self.say, self.show_arcanist)
        inside = QWidget()
        inside.setObjectName("locks")
        layout = QVBoxLayout(inside)
        layout.setContentsMargins(20, 16, 20, 8)
        self.page = GamePage(self.keeper, self.quit, "Quit")
        self.page.back.setToolTip("Close the game (Esc)")
        layout.addWidget(self.page)
        self.setCentralWidget(inside)

        self.arcanist = QLabel("")
        self.arcanist.setObjectName("arcanist")
        self.locks = QPushButton("Locks")
        set_kind(self.locks, kind="secondary", size="small")
        self.locks.setToolTip("The locks you've opened, and your fastest times")
        self.locks.clicked.connect(lambda _checked=False: self.show_locks())
        self.theme = QPushButton("")
        set_kind(self.theme, kind="secondary", size="small")
        self.theme.clicked.connect(lambda _checked=False: self.toggle_theme())
        self.page.extras.addWidget(self.arcanist)
        self.vault = VaultButtons(
            self.page, self.keeper.vaults, lambda: self.keeper.save.relics, self.say
        )
        for widget in (self.locks, self.theme):
            self.page.extras.addWidget(widget)
        self._restyle()
        self.page.play(SPEC, seed)
        self.show_arcanist()

    def quit(self) -> None:
        """Close the window (Quit, or Esc)."""
        self.close()

    def say(self, message: str) -> None:
        """Show ``message`` in the status bar for a while."""
        self.statusBar().showMessage(message, SAID_MS)

    def show_arcanist(self) -> None:
        """Show the arcanist's level and experience."""
        self.arcanist.setText(arcanist_text(self.keeper.progress))

    def show_locks(self) -> QMessageBox:
        """Show the locks opened and the fastest times, until OK; return the box."""
        box = QMessageBox(self)
        box.setWindowTitle("Locks")
        box.setText("\n".join(record_lines(self.keeper.save)))
        box.exec()
        return box

    def toggle_theme(self) -> None:
        """Swap between the dark theme and the light one."""
        self.keeper.colours = DARK if self.keeper.colours is LIGHT else LIGHT
        self._restyle()

    def _restyle(self) -> None:
        colours = self.keeper.colours
        self.setStyleSheet(stylesheet(colours))
        self.theme.setText("Dark" if colours is LIGHT else "Light")
        self.theme.setToolTip(f"Use the {self.theme.text().lower()} theme")
        self.page.view.update()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 - Qt's name
        """Hand the keyboard to the game once the window shows."""
        super().showEvent(event)
        self.page.opened()

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt's name
        """Stop the game's clock as the window closes."""
        self.page.closing()
        super().closeEvent(event)
