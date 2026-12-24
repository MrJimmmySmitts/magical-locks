"""A lesson drawn: its lock under a spotlight, and a card explaining each move (no toolkit).

While a move is shown, every stone it isn't about is drawn dimmed: in the same colours faded
toward the screen's (:func:`dimmed`), so the rest can still be read. The stones to touch glow
gold; the numbers that prove the move are ringed, in a box round all the stones they touch.
The stone what's said is about is ringed in the words' own colour.

Under the stones is its card (:mod:`magicallocks.lessoncard`), a page of its own.

Any other lock is drawn as :func:`magicallocks.drawing.zones.draw` draws it (a vault
walled into zones, the rest as :func:`magicallocks.drawing.lock.draw` draws them):
:func:`draw` is the spec's drawing for every lock.
"""

from __future__ import annotations

import dataclasses
import functools

from sketchkit.palette import Palette, mix
from sketchkit.sketch import Sketch

from magicallocks.coach import straight
from magicallocks.drawing import lock as plain
from magicallocks.drawing import zones
from magicallocks.drawing.glow import aura
from magicallocks.drawing.walls import draw_parts
from magicallocks.guided import GuidedLock
from magicallocks.lessoncard import CARD
from magicallocks.lock import Cell, Lock
from magicallocks.walled import WalledLesson

DIM = 0.62  # how far a stone outside the spotlight fades toward the screen
SPOT_INSET = 0.02  # the ring round a lit stone, in from its edge, in stones
SPOT_GLOW = 0.3  # how far a lit stone's glow reaches past it, in stones


@functools.cache
def dimmed(colours: Palette) -> Palette:
    """Return ``colours`` faded toward the screen's (its ``bg``), for stones out of the light."""
    faded = {
        part.name: mix(getattr(colours, part.name), colours.bg, DIM)
        for part in dataclasses.fields(colours)
        if part.name not in {"name", "bg"}
    }
    return dataclasses.replace(colours, **faded)


def distant(sketch: Sketch, game: Lock) -> None:
    """Draw ``game`` zoomed out too far to touch: a lesson as ever, any other lock plainly."""
    if isinstance(game, GuidedLock):
        draw(sketch, game)  # (a lesson is small: its spotlight and card stay)
        return
    zones.distant(sketch, game)


def draw(sketch: Sketch, game: Lock) -> None:
    """Draw ``game``: a lesson under its spotlight with its card, or any other lock as it is."""
    if not isinstance(game, GuidedLock):
        zones.draw(sketch, game)
        return
    plain.draw_rim(sketch, game)
    sketch.frame(0, 0, game.width, game.height)
    CARD.draw(sketch, game.card, game)
    colours = sketch.colours
    advice = game.advice
    light = advice.light if advice is not None else frozenset()
    numbers, about = game.numbers, game.about
    spot = light | numbers | about if light or numbers else frozenset()
    faded = dimmed(colours)

    def colours_of(cell: Cell) -> Palette:
        return colours if not spot or cell in spot else faded

    for x, y in light:
        aura(sketch, (x, y, 1, 1), colours.amber, spread=SPOT_GLOW, radius=0.16)
    plain.draw_stones(sketch, game, game.cells(), colours_of)
    if isinstance(game, WalledLesson):
        draw_parts(sketch, game)
    for number in numbers or {cell for cell in about if game.energy(cell)} & game.dissipated:
        _draw_reach(sketch, game, number)
    for x, y in light | numbers | about:
        line = colours.primary if (x, y) in numbers else colours.text
        line = colours.amber if (x, y) in light else line
        sketch.box(x + SPOT_INSET, y + SPOT_INSET, 1 - 2 * SPOT_INSET, 1 - 2 * SPOT_INSET,
                   line=line, radius=0.16)  # fmt: skip


def _draw_reach(sketch: Sketch, game: Lock, number: Cell) -> None:
    """Draw a box round all the stones ``number`` counts: where its traps can be.

    In a Cross that's two, one along its row and one down its column.
    """
    reach = [number, *game.counted(number)]
    if straight(game, number):
        for way in (0, 1):
            _draw_round(sketch, [cell for cell in reach if cell[way] == number[way]])
        return
    _draw_round(sketch, reach)


def _draw_round(sketch: Sketch, reach: list[Cell]) -> None:
    """Draw a box round the stones in ``reach``."""
    left, top = min(x for x, _y in reach), min(y for _x, y in reach)
    right, foot = max(x for x, _y in reach) + 1, max(y for _x, y in reach) + 1
    sketch.box(left, top, right - left, foot - top, line=sketch.colours.primary, radius=0.25)
