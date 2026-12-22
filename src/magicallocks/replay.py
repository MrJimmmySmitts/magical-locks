"""Taking the tour of the modes again, for testing: a button that's hidden until asked for.

Nobody should come across it by accident, so nothing on the screen says it's there. On the
computer, pressing :data:`HIDDEN_KEY` in the settings puts :data:`REPLAY` there; a phone has
no settings of the game's, so there it's :data:`TAPS` taps on the title menu's heading.
"""

from __future__ import annotations

from collections.abc import Callable

from menukit.menu import Item, Menu
from menukit.options import OptionsScreen
from menukit.screen import Move, Stage
from settingskit.sheet import Settings
from sketchkit.sketch import Point

REPLAY = "Replay modes tour"
HIDDEN_KEY = "T"
TAPS = 5
HEADING_ENDS = 0.36  # of the stage's height down: the title and the line under it


class SettingsScreen(OptionsScreen):
    """The settings, where :data:`HIDDEN_KEY` shows the button that calls ``replay``."""

    def __init__(self, title: str, settings: Settings, replay: Callable[[], Move]) -> None:
        """Make the screen, the button hidden."""
        super().__init__(title, settings)
        self._replay: Item | None = Item(REPLAY, replay)

    def key(self, name: str) -> Move | None:
        """Show the button on the secret key; answer any other as the settings do."""
        if name != HIDDEN_KEY:
            return super().key(name)
        if self._replay is not None:
            self.buttons = (self._replay, *self.buttons)
            self._replay = None
        return None


class TitleMenu(Menu):
    """A phone's title menu, where taps on the heading show the button that calls ``replay``."""

    def __init__(
        self, title: str, items: tuple[Item, ...], replay: Callable[[], Move], *,
        subtitle: str = "", leave: Move | None = None,
    ) -> None:  # fmt: skip
        """Make the menu, the button hidden."""
        super().__init__(title, items, subtitle=subtitle, leave=leave)
        self._replay: Item | None = Item(REPLAY, replay)
        self._taps = 0

    def press(self, at: Point, stage: Stage) -> Move | None:
        """Count a tap on the heading; press the button tapped anywhere else."""
        if at.y > stage.height * HEADING_ENDS:
            self._taps = 0
            return super().press(at, stage)
        self._taps += 1
        if self._taps >= TAPS and self._replay is not None:
            self.items = (*self.items, self._replay)
            self._replay = None
        return None
