"""The locks as arcadeshell's screens show them: :data:`SPEC` (no toolkit).

One :class:`~arcadeshell.spec.GameSpec` for the desktop and the phone: the five
sizes, the drawing and its map, clicks and taps, and how to play. An app that
brings the game into its own (with its own key, name or arcanist) makes a copy
with :func:`dataclasses.replace`.
"""

from __future__ import annotations

from arcadeshell.spec import GameSpec

from magicallocks.drawing.lock import draw, overview, traps_left
from magicallocks.levels import make_lock
from magicallocks.lock import SIZES, Lock

CONTROLS = (
    "First click opens  ·  click to seal a trap  ·  hold the click to dissipate  ·"
    "  click a number to clear round it  ·  double-click to play again"
)
"""How to play, on the desktop: the mouse works as a finger does on the phone."""
TOUCH_HELP = (
    "Each stone of the lock holds arcane energy, and some hide traps. Dissipate every stone"
    " that isn't a trap to open the lock.",
    "A number is how many traps are round that stone.",
    "Your first tap dissipates a stone and always opens a quiet patch; no lock needs a guess.",
    "After that, tap a stone to seal it as a trap; tap it again to take the seal off.",
    "Press and hold a stone to dissipate it.",
    "Tap a number to dissipate the stones round it, once at least that many are sealed.",
    "Drag to move round the lock, and pinch to zoom; the map shows where you are.",
    "Stones can be tapped once they're big enough: zoom in if it says so.",
    "The sanctum is in sectors: clear one and its traps are shown and sealed.",
    "Opening locks raises the arcanist's level, which opens bigger locks.",
)
"""How to play, on the phone."""

SPEC = GameSpec(
    key="locks",
    name="Magical Locks",
    make=make_lock,
    draw=draw,
    icon="🔐",
    timed=True,
    ready="",
    variants=SIZES,
    counter="TRAPS LEFT",
    shown=traps_left,
    over_banner=False,
    controls=CONTROLS,
    touch_help=TOUCH_HELP,
    taps=True,
    tap_flags=True,
    zooms=True,
    overview=overview,
    look=Lock.look,
)
"""The locks, smallest first."""
