"""The game's colours: a dark theme lit by deep arcane purple, and a light one.

The :class:`~sketchkit.palette.Palette` they fill in is sketchkit's. The dark theme is
a purple-black world, its primary (headings, focus, what's picked out) a magical
purple, and :func:`arcane` the deeper purple its glows are made of; the light theme
is plain, with the same deep purple for its accent. Green stays for what's solved,
amber for seals and the rim's gold, red for traps.

The lock is always drawn in these colours, even inside another app that draws its
own screens in its own (:func:`ours` picks which, by how dark the app's are).
"""

from __future__ import annotations

from sketchkit.palette import Palette

LIGHT = Palette(
    name="light",
    bg="#EEF1F7",
    surface="#FFFFFF",
    raised="#FFFFFF",
    field="#F5F7FB",
    track="#E9EDF4",
    border="#DDE2EB",
    shadow="#DADFEA",
    text="#0D1117",
    muted="#5B6474",
    faint="#9AA2B1",
    hover="#F1F4FE",
    primary="#5418C2",
    primary_hover="#43109E",
    on_primary="#FFFFFF",
    primary_soft="#E9DEFC",
    green="#047857",
    amber="#B45309",
    purple="#6D28D9",
    red="#DC2626",
)
DARK = Palette(
    name="dark",
    bg="#0A0614",
    surface="#150D25",
    raised="#21143A",
    field="#0E0819",
    track="#0E0819",
    border="#35225A",
    shadow="#040208",
    text="#F0E9FF",
    muted="#A898CC",
    faint="#55457A",
    hover="#1E1336",
    primary="#A974FF",
    primary_hover="#C29BFF",
    on_primary="#FFFFFF",
    primary_soft="#2B1656",
    green="#10B981",
    amber="#F5B03B",
    purple="#D17BFF",
    red="#F0506A",
)

ARCANE = {"light": "#6A2BE0", "dark": "#7B2FF7"}
"""The deep purple of the magic itself, the glows' colour, a theme at a time (by name)."""
SPARKLE = {"light": "#8F5BFF", "dark": "#F3E8FF"}
"""A sparkle's colour: near white on the dark, a bright violet on the light."""
DARK_UP_TO = 0.4
"""The most light (0 black, 1 white) an app's background has for its screens to be dark."""


def arcane(colours: Palette) -> str:
    """Return the magic's deep purple in the theme ``colours``."""
    return ARCANE.get(colours.name, ARCANE["dark"])


def sparkle(colours: Palette) -> str:
    """Return a sparkle's colour in the theme ``colours``."""
    return SPARKLE.get(colours.name, SPARKLE["dark"])


def alpha(colour: str, opacity: float) -> str:
    """Return ``colour`` (``#RRGGBB``) see-through: at ``opacity``, from 0 to 1."""
    level = round(max(0.0, min(1.0, opacity)) * 255)
    return f"#{level:02X}{colour.lstrip('#')[-6:]}"


def lightness(colour: str) -> float:
    """Return how light ``colour`` (``#RRGGBB``) looks, from 0 (black) to 1 (white)."""
    code = colour.lstrip("#")[-6:]
    red, green, blue = (int(code[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def ours(colours: Palette) -> Palette:
    """Return the game's own theme for screens drawn in ``colours``: dark, or light.

    ``colours`` itself if it's one of the game's; otherwise (an app's own palette, as
    Number Go Up's) the game's dark theme if its background is dark, else the light.
    """
    if colours in (DARK, LIGHT):
        return colours
    return DARK if lightness(colours.bg) <= DARK_UP_TO else LIGHT
