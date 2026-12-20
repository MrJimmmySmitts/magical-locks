"""Magical Locks' glow and sparkles, in the theme's colours (no art, no toolkit).

A glow is see-through layers round a thing, each wider than the last, stacked so it's
strongest by the thing and fades away from it, as light does; a glowing frame is the
same, made of lines. A sparkle is a four-pointed star, and :func:`twinkles` scatters
some that grow and fade on a clock (the menus have one; a lock in play is still, so
it's lit but never moves).

Only the dark theme glows (:func:`lit`): in the light one, a glow is left out and a
glowing frame is a plain outline.

Sizes are in whatever units the sketch is drawing in (stones on a lock, the stage's
units in a menu).
"""

from __future__ import annotations

import math

from arcadekit.vector import Vec
from sketchkit.sketch import XY, Sketch

from magicallocks.palette import LIGHT, alpha

STEPS = 8  # a glow's layers: more, and it fades more smoothly
FRAME_STEPS = 3  # a glowing frame's (lines are costlier)
PEAK = 0.35  # how strong a glow is at its heart, from 0 to 1
WAIST = 0.18  # a sparkle's waist, as a share of its reach
WIDE = 0.72  # how far a sparkle's side points reach, against its top and bottom
TWINKLE_SPEED = 0.55  # a sparkle's twinkles a second, about


def lit(sketch: Sketch) -> bool:
    """Return whether the sketch's theme glows: the dark one does, the light one doesn't."""
    return sketch.colours != LIGHT


def layer(peak: float, steps: int) -> float:
    """Return how strong each of ``steps`` layers is for them all, stacked, to make ``peak``."""
    return 1.0 - (1.0 - max(0.0, min(peak, 0.99))) ** (1.0 / steps)


def aura(
    sketch: Sketch, area: tuple[float, float, float, float], colour: str,
    *, spread: float, radius: float = 0.0, peak: float = PEAK, steps: int = STEPS,
) -> None:  # fmt: skip
    """Glow round the box ``area`` (x, y, width, height), out to ``spread`` past its edge.

    Drawn under the thing it lights: the layers are filled, outermost first, each a
    little smaller, so it's strongest (``peak``) over the box and fades out from it.
    """
    if not lit(sketch):
        return
    x, y, width, height = area
    fill = alpha(colour, layer(peak, steps))
    for i in reversed(range(steps)):
        grow = spread * (i + 1) / steps
        sketch.box(x - grow, y - grow, width + 2 * grow, height + 2 * grow, fill=fill,
                   radius=radius + grow)  # fmt: skip


def halo(
    sketch: Sketch, centre: tuple[float, float], radius: float, colour: str,
    *, peak: float = PEAK, steps: int = STEPS,
) -> None:  # fmt: skip
    """Glow in a round patch ``radius`` out from ``centre``, strongest (``peak``) in the middle."""
    if not lit(sketch):
        return
    fill = alpha(colour, layer(peak, steps))
    for i in reversed(range(steps)):
        sketch.circle(Vec(*centre), radius * (i + 1) / steps, fill=fill)


def glowing_frame(
    sketch: Sketch, area: tuple[float, float, float, float], colour: str, *, width: float
) -> None:
    """Outline the box ``area`` in ``colour`` with a glow ``width`` pixels wide along it.

    The glow is thick see-through lines round it (rounded at their ends, so the
    corners round off), then the outline itself.
    """
    x, y, across, down = area
    if not lit(sketch):
        sketch.box(x, y, across, down, line=colour)
        return
    corners = (Vec(x, y), Vec(x + across, y), Vec(x + across, y + down), Vec(x, y + down))
    see_through = alpha(colour, layer(PEAK, FRAME_STEPS))
    for i in reversed(range(FRAME_STEPS)):
        thick = width * (i + 1) / FRAME_STEPS
        for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
            sketch.line(a, b, colour=see_through, width=thick)
    sketch.box(x, y, across, down, line=colour)


def star(centre: tuple[float, float], reach: float, *, turn: float = 0.0) -> list[XY]:
    """Return the points round a four-pointed star at ``centre``, upright, ``reach`` tall.

    Its side points are shorter (:data:`WIDE`), as a glint is; ``turn`` (radians) tilts it.
    """
    cx, cy = centre
    points = []
    for k in range(8):
        angle = turn - math.pi / 2 + math.pi * k / 4
        tip = reach if k % 4 == 0 else reach * WIDE  # (up and down, or a side)
        out = reach * WAIST if k % 2 else tip
        points.append(XY(cx + out * math.cos(angle), cy + out * math.sin(angle)))
    return points


def sparkle(
    sketch: Sketch, centre: tuple[float, float], reach: float, colour: str,
    *, glow: str | None = None, turn: float = 0.0,
) -> None:  # fmt: skip
    """Draw a sparkle at ``centre``: a star ``reach`` out, on a glow of ``glow`` if given."""
    if reach <= 0:
        return
    if glow is not None:
        halo(sketch, centre, reach * 0.9, glow, peak=0.4, steps=4)
    sketch.shape(star(centre, reach, turn=turn), fill=colour, line=None)


def twinkles(
    sketch: Sketch, area: tuple[float, float, float, float],
    *, count: int, size: float, clock: float, colour: str, glow: str, seed: int = 0,
) -> None:  # fmt: skip
    """Scatter ``count`` sparkles over ``area``, each growing and fading on its own beat.

    Each has its own place, size and pace (from ``seed``, so the same each frame), and
    is at its brightest once a beat; in between it's gone, so the sky glitters.
    """
    x, y, width, height = area
    if width <= 0 or height <= 0:
        return
    for i in range(count):
        key = i * 7919 + seed * 104729 + 17
        across = x + width * ((key % 997) / 997)
        down = y + height * (((key // 997) % 991) / 991)
        pace = TWINKLE_SPEED * (0.6 + ((key // 13) % 5) * 0.2)
        beat = (clock * pace + (key % 613) / 613) % 1.0
        bright = max(0.0, math.sin(beat * math.pi)) ** 3
        if bright < 0.05:
            continue
        reach = size * (0.5 + ((key // 11) % 4) * 0.25) * bright
        sparkle(sketch, (across, down), reach, colour, glow=glow, turn=(beat - 0.5) * 0.4)
