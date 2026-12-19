"""Magical Locks' settings: :data:`SHEET`, kept beside the save (settingskit's).

They're checked as they're read, a damaged file put aside, and written each time one
changes. Both are the desktop's: a phone fills its screen and follows its own light or
dark mode, so its title menu has no Settings.
"""

from __future__ import annotations

from pathlib import Path

from settingskit.options import Choice, Toggle
from settingskit.sheet import Sheet
from settingskit.store import NAME

FULL_SCREEN = "full_screen"
THEME = "theme"
DARK_THEME = "Dark"
LIGHT_THEME = "Light"

SHEET = Sheet(
    "magicallocks",
    (
        Choice(THEME, "Theme", (DARK_THEME, LIGHT_THEME)),
        Toggle(FULL_SCREEN, "Full screen"),
    ),
)
"""What the player can change."""


def settings_path(save: Path) -> Path:
    """Return the file the settings are kept in, beside the save at ``save``."""
    return save.parent / NAME
