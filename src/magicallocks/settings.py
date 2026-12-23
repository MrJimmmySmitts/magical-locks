"""Magical Locks' settings: :data:`SHEET`, kept beside the save (settingskit's).

They're checked as they're read, a damaged file put aside, and written each time one
changes. A phone has only the controls (:data:`ON_A_PHONE`): it fills its screen and follows
its own light or dark mode.
"""

from __future__ import annotations

from pathlib import Path

from settingskit.options import Choice, Toggle
from settingskit.sheet import Sheet
from settingskit.store import NAME

CONTROLS = "controls"
FULL_SCREEN = "full_screen"
THEME = "theme"
DARK_THEME = "Dark"
LIGHT_THEME = "Light"
STANDARD = "Standard"
HOLD_TO_OPEN = "Hold to open"
ON_A_PHONE = (CONTROLS,)
"""The settings a phone shows."""

SHEET = Sheet(
    "magicallocks",
    (
        Choice(CONTROLS, "Controls", (STANDARD, HOLD_TO_OPEN)),
        Choice(THEME, "Theme", (DARK_THEME, LIGHT_THEME)),
        Toggle(FULL_SCREEN, "Full screen"),
    ),
)
"""What the player can change."""


def settings_path(save: Path) -> Path:
    """Return the file the settings are kept in, beside the save at ``save``."""
    return save.parent / NAME
