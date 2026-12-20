"""A lesson drawn: its lock under a spotlight, and a card saying what to do (no toolkit).

While a step lights some stones, every other stone is drawn dimmed: in the same
colours faded toward the screen's (:func:`dimmed`), so what's lit stands out while
the rest can still be read. The lit stones glow gold and are ringed in it, and the
card glows arcane purple. Under the stones, in the lock's own room for
it, a card says what the step teaches and, on its last line, how to go on
(brighter once a touch has gone astray). The card is drawn in the lock's units,
so it's the same on the desktop and the phone, and it zooms and moves with it.

Any other lock is drawn as :func:`magicallocks.drawing.zones.draw` draws it (a vault
walled into zones, the rest as :func:`magicallocks.drawing.lock.draw` draws them):
:func:`draw` is the spec's drawing for every lock.
"""

from __future__ import annotations

import dataclasses
import functools
import textwrap

from sketchkit.palette import Palette, mix
from sketchkit.sketch import Sketch

from magicallocks.drawing import lock as plain
from magicallocks.drawing import zones
from magicallocks.drawing.glow import aura
from magicallocks.guided import CARD, GuidedLock
from magicallocks.lock import Cell, Lock
from magicallocks.palette import arcane

DIM = 0.62  # how far a stone outside the spotlight fades toward the screen
SPOT_INSET = 0.02  # the ring round a lit stone, in from its edge, in stones
CARD_TEXT = 0.42  # the card's words' height, in stones
LINE = 0.58  # from one line of the card to the next, in stones
CHAR = 0.47  # about how wide a letter is, for its height
CARD_MARGIN = 0.3  # round the card, inside the lock's room for it, in stones
SPOT_GLOW = 0.3  # how far a lit stone's glow reaches past it, in stones
CARD_GLOW = 0.35  # how far the card's, in stones
CARD_LINES = 6
"""The most lines a card holds, its last line (how to go on) among them."""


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


def card_lines(words: str, columns: int) -> list[str]:
    """Return ``words`` broken into the lines a card ``columns`` stones wide holds."""
    room = columns - 2 * CARD_MARGIN - 0.6
    return textwrap.wrap(words, max(int(room / (CARD_TEXT * CHAR)), 12))


def draw(sketch: Sketch, game: Lock) -> None:
    """Draw ``game``: a lesson under its spotlight with its card, or any other lock as it is."""
    if not isinstance(game, GuidedLock):
        zones.draw(sketch, game)
        return
    plain.draw_rim(sketch, game)
    sketch.frame(0, 0, game.width, game.height)
    colours = sketch.colours
    step = game.teaching
    spot = step.spot if step is not None else frozenset()
    faded = dimmed(colours)

    def colours_of(cell: Cell) -> Palette:
        return colours if not spot or cell in spot else faded

    for x, y in spot:
        aura(sketch, (x, y, 1, 1), colours.amber, spread=SPOT_GLOW, radius=0.16)
    plain.draw_stones(sketch, game, game.cells(), colours_of)
    for x, y in spot:
        sketch.box(x + SPOT_INSET, y + SPOT_INSET, 1 - 2 * SPOT_INSET, 1 - 2 * SPOT_INSET,
                   line=colours.amber, radius=0.16)  # fmt: skip
    _draw_card(sketch, game)


def _draw_card(sketch: Sketch, game: GuidedLock) -> None:
    """Write the card under the stones: what the step says, and how to go on."""
    colours = sketch.colours
    columns = game.size.columns
    top = game.size.rows + CARD_MARGIN
    height = CARD - 2 * CARD_MARGIN
    aura(sketch, (CARD_MARGIN, top, columns - 2 * CARD_MARGIN, height), arcane(colours),
         spread=CARD_GLOW, radius=0.3)  # fmt: skip
    sketch.box(CARD_MARGIN, top, columns - 2 * CARD_MARGIN, height, fill=colours.raised,
               line=colours.primary, radius=0.3)  # fmt: skip
    words, hint = game.card
    lines = card_lines(words, columns)[: CARD_LINES - 1]  # (never over the stones)
    count = len(lines) + (1 if hint else 0)
    y = top + height / 2 - (count - 1) * LINE / 2
    points = sketch.points(CARD_TEXT)
    middle = columns / 2
    for line in lines:
        sketch.text(middle, y, line, colour=colours.text, points=points)
        y += LINE
    if hint:
        ink = colours.amber if game.missed else colours.muted
        sketch.text(middle, y, hint, colour=ink, points=points, bold=True)
