"""The settings from the title menu: each a row, saying what the controls picked do (no toolkit).

A phone shows only its own (:data:`~magicallocks.settings.ON_A_PHONE`).
"""

from __future__ import annotations

from collections.abc import Callable

from menukit.screen import Move

from magicallocks.controls import OPEN, SEAL
from magicallocks.keeper import Keeper
from magicallocks.replay import SettingsScreen
from magicallocks.settings import ON_A_PHONE

SETTINGS = "Settings"
EXPLAINED = f"Controls now: {OPEN} to open a stone, {SEAL} to seal it"


class GameSettings(SettingsScreen):
    """The settings kept by ``keeper``, those for the screen it's on."""

    def __init__(self, keeper: Keeper, replay: Callable[[], Move]) -> None:
        """Make the screen (``replay``: what its hidden button does)."""
        super().__init__(SETTINGS, keeper.settings, replay)
        self.keeper = keeper
        if keeper.frame is not None and keeper.frame.touch:
            self.keys = ON_A_PHONE
        self._explain()

    def step(self, key: str, by: int) -> Move | None:
        """Change the setting, and say what the controls are now."""
        move = super().step(key, by)
        self._explain()
        return move

    def _explain(self) -> None:
        self.subtitle = self.keeper.controls.put(EXPLAINED)
