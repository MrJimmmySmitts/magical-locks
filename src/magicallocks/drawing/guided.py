"""A lesson drawn: its lock under a spotlight, and a card explaining each move (no toolkit).

While a move is shown, every stone it isn't about is drawn dimmed: in the same colours faded
toward the screen's (:func:`dimmed`), so the rest can still be read. The stones to touch glow
gold; the numbers that prove the move are ringed, in a box round all the stones they touch.
The stone what's said is about is ringed in the words' own colour.

Under the stones, in the lock's own room for it, a card says what the last touch did and the
move to try, over its button. It's all drawn in the lock's units, so it's the same on the
desktop and the phone, and it zooms and moves with the lock.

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

from magicallocks.coach import straight
from magicallocks.drawing import lock as plain
from magicallocks.drawing import zones
from magicallocks.drawing.glow import aura
from magicallocks.drawing.walls import draw_parts
from magicallocks.guided import CARD, GuidedLock
from magicallocks.lock import Cell, Lock
from magicallocks.palette import arcane
from magicallocks.walled import WalledLesson

DIM = 0.62  # how far a stone outside the spotlight fades toward the screen
SPOT_INSET = 0.02  # the ring round a lit stone, in from its edge, in stones
CARD_TEXT = 0.42  # the card's words' height, in stones
LINE = 0.55  # from one line of the card to the next, in stones
CHAR = 0.47  # about how wide a letter is, for its height
CARD_MARGIN = 0.3  # round the card, inside the lock's room for it, in stones
WORDS_ROOM = 5.1  # the card's height for words, over its button, in stones
SPOT_GLOW = 0.3  # how far a lit stone's glow reaches past it, in stones
CARD_GLOW = 0.35  # how far the card's, in stones
WIDE_TEXT = 1.15  # how much bigger a wider lesson's words are (its stones are smaller)
TUTORIAL_COLUMNS = 8  # the stones across Classic's
PART = 0.2  # more room between what's said and the move to try, in stones
CARD_LINES = 9
"""The most lines of words a card holds."""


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


def card_scale(columns: int) -> float:
    """Return how much bigger a card ``columns`` stones wide is written than Classic's."""
    return WIDE_TEXT if columns > TUTORIAL_COLUMNS else 1.0


def card_lines(words: str, columns: int) -> list[str]:
    """Return ``words`` broken into the lines a card ``columns`` stones wide holds."""
    room = columns - 2 * CARD_MARGIN - 0.6
    return textwrap.wrap(words, max(int(room / (CARD_TEXT * card_scale(columns) * CHAR)), 12))


def draw(sketch: Sketch, game: Lock) -> None:
    """Draw ``game``: a lesson under its spotlight with its card, or any other lock as it is."""
    if not isinstance(game, GuidedLock):
        zones.draw(sketch, game)
        return
    plain.draw_rim(sketch, game)
    sketch.frame(0, 0, game.width, game.height)
    _draw_card(sketch, game)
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


def _draw_card(sketch: Sketch, game: GuidedLock) -> None:
    """Draw the card under the stones: what the last touch did, a move to try, the button."""
    colours = sketch.colours
    columns = game.size.columns
    foot = float(game.size.rows)
    wide, height = columns - 2 * CARD_MARGIN, CARD - 2 * CARD_MARGIN
    aura(sketch, (CARD_MARGIN, foot + CARD_MARGIN, wide, height), arcane(colours),
         spread=CARD_GLOW, radius=0.3)  # fmt: skip
    sketch.box(CARD_MARGIN, foot + CARD_MARGIN, wide, height, fill=colours.raised,
               line=colours.primary, radius=0.3)  # fmt: skip
    said = card_lines(game.said, columns)
    shown = card_lines(game.advice.words, columns) if game.advice is not None else []
    lines = [(line, colours.text) for line in said] + [(line, colours.amber) for line in shown]
    room = WORDS_ROOM if not game.over else height
    scale = card_scale(columns)
    y = (
        foot
        + CARD_MARGIN
        + room / 2
        - ((len(lines) - 1) * LINE * scale + (PART if shown else 0)) / 2
    )
    points = sketch.points(CARD_TEXT)
    most = int(CARD_LINES / scale)
    for index, (line, ink) in enumerate(lines[:most]):  # (never over the button)
        if index and index == len(said):
            y += PART
        sketch.text(columns / 2, y, line, colour=ink, points=points * scale)
        y += LINE * scale
    if game.over:
        return
    show = game.button
    sketch.box(show.x, foot + show.y, show.width, show.height, fill=arcane(colours), radius=0.25)
    sketch.text(show.x + show.width / 2, foot + show.y + show.height / 2, show.label,
                colour=colours.on_primary, points=points, bold=True)  # fmt: skip
