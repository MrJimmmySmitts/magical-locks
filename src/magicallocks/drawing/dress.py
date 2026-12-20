"""A lock drawn in Magical Locks' own colours, whatever the screens round it use (no toolkit).

Inside another app (Number Go Up) the screens are drawn in that app's palette; the
lock itself keeps the game's arcane purple, dark or light as the app's screens are
(:func:`magicallocks.palette.ours`). The spec's drawings go through :func:`dressed`.
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from typing import Concatenate, ParamSpec

from sketchkit.sketch import Sketch

from magicallocks.palette import ours

P = ParamSpec("P")


Drawing = Callable[Concatenate[Sketch, P], None]


def dressed(draw: Drawing[P]) -> Drawing[P]:
    """Return ``draw`` (its sketch first) drawing in the game's own colours.

    The sketch's colours are swapped for the game's for the drawing, then put back.
    """

    @functools.wraps(draw)
    def in_ours(sketch: Sketch, *args: P.args, **kwargs: P.kwargs) -> None:
        theirs = sketch.colours
        sketch.colours = ours(theirs)
        try:
            draw(sketch, *args, **kwargs)
        finally:
            sketch.colours = theirs

    return in_ours
