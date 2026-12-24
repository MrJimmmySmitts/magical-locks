"""The card under a lesson's stones: a page of two pieces, its words and its button (no toolkit).

It's in the lock's own room for it (:data:`TALL`), in the lock's units, so it's the same on the
desktop and the phone, and it zooms and moves with the lock. :class:`Words` says what the last
touch did and the move to try; :class:`ShowMe` is the button, and says what pressing it does.
"""

from __future__ import annotations

import textwrap
from typing import TYPE_CHECKING

from hudkit.pieces import Page, Piece
from hudkit.place import Anchor, Box, Place
from sketchkit.sketch import Point, Sketch

from magicallocks.drawing.glow import aura
from magicallocks.palette import arcane

if TYPE_CHECKING:
    from magicallocks.guided import GuidedLock

TALL = 7.0
"""The card's room under the stones, in stones."""
LINES = 9
"""The most lines of words a card holds."""
TEXT = 0.42  # the words' height, in stones
LINE = 0.55  # from one line to the next, in stones
CHAR = 0.47  # about how wide a letter is, for its height
MARGIN = 0.3  # round the card, inside its room, in stones
WORDS_ROOM = 5.1  # the height for words, over the button, in stones
GLOW = 0.35  # how far the card's glow reaches, in stones
WIDE_TEXT = 1.15  # how much bigger a wider lesson's words are (its stones are smaller)
TUTORIAL_COLUMNS = 8  # the stones across Classic's
PART = 0.2  # more room between what's said and the move to try, in stones


def scale_for(columns: float) -> float:
    """Return how much bigger a card ``columns`` stones wide is written than Classic's."""
    return WIDE_TEXT if columns > TUTORIAL_COLUMNS else 1.0


def lines_of(words: str, columns: float) -> list[str]:
    """Return ``words`` broken into the lines a card ``columns`` stones wide holds."""
    room = columns - 2 * MARGIN - 0.6
    return textwrap.wrap(words, max(int(room / (TEXT * scale_for(columns) * CHAR)), 12))


class Words(Piece["GuidedLock"]):
    """The card itself, and on it what the last touch did and the move to try."""

    def __init__(self) -> None:
        """Be all of the card."""
        super().__init__("words", None)

    def takes(self, game: GuidedLock) -> bool:
        """Return that there's nothing here to press."""
        del game
        return False

    def draw(self, sketch: Sketch, box: Box, game: GuidedLock) -> None:
        """Draw it, its words in the middle of the room the button leaves."""
        colours = sketch.colours
        wide, height = box.width - 2 * MARGIN, box.height - 2 * MARGIN
        area = (box.x + MARGIN, box.y + MARGIN, wide, height)
        aura(sketch, area, arcane(colours), spread=GLOW, radius=0.3)
        sketch.box(*area, fill=colours.raised, line=colours.primary, radius=0.3)
        said = lines_of(game.said, box.width)
        shown = lines_of(game.advice.words, box.width) if game.advice is not None else []
        lines = [(line, colours.text) for line in said] + [(line, colours.amber) for line in shown]
        room = height if game.over else WORDS_ROOM
        scale = scale_for(box.width)
        apart = (len(lines) - 1) * LINE * scale + (PART if shown else 0)
        y = box.y + MARGIN + room / 2 - apart / 2
        points = sketch.points(TEXT) * scale
        # (however many lines there are, never over the button)
        for index, (line, ink) in enumerate(lines[: int(LINES / scale)]):
            if index and index == len(said):
                y += PART
            sketch.text(box.centre.x, y, line, colour=ink, points=points)
            y += LINE * scale


class ShowMe(Piece["GuidedLock"]):
    """The button that lights the next move the numbers prove, till the lesson's over."""

    label = "Show me a move"

    def __init__(self) -> None:
        """Be in the middle of the card, near its foot."""
        super().__init__("show me", Place(Anchor.TOP, 4.6, 0.95, down=5.5))

    def shown(self, game: GuidedLock) -> bool:
        """Return whether there's a move left to show."""
        return not game.over

    def draw(self, sketch: Sketch, box: Box, game: GuidedLock) -> None:
        """Draw it."""
        del game
        colours, middle = sketch.colours, box.centre
        sketch.box(*box.sides, fill=arcane(colours), radius=0.25)
        sketch.text(middle.x, middle.y, self.label, colour=colours.on_primary,
                    points=sketch.points(TEXT), bold=True)  # fmt: skip

    def press(self, at: Point, box: Box, game: GuidedLock) -> None:
        """Light the move."""
        del at, box
        game.show_move()


SHOW_ME = ShowMe()
CARD = Page((Words(), SHOW_ME), key="card")
"""The card of any lesson: put it on :attr:`~magicallocks.guided.GuidedLock.card`."""
