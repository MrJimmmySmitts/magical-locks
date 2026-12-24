"""Drawing the jewellery box: a lined case, open, with a crystal for each unlock (no toolkit).

The box is :data:`WIDTH` by :data:`HEIGHT` units, the same on both screens: two rows of
places, an unlock to each, its crystals side by side in a cut and colour of its own
and its name under them. An empty crystal is an outline; shards fill it from the bottom; a
full one shines. The picked unlock's place is ringed.

It's a page (:data:`BOX`) of pieces: the :class:`Case`, and on it a :class:`Crystals` for each
unlock, which draws itself and is picked by a press. So what's pressed is what's drawn.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING

from hudkit.pieces import Page, Piece
from hudkit.place import Box, Place
from sketchkit.palette import Palette, mix
from sketchkit.sketch import XY, Point

from magicallocks.palette import arcane
from magicallocks.unlocks import CARD, HEART, LONGER, POCKET, SIGHT, UNLOCKS

if TYPE_CHECKING:
    from sketchkit.sketch import Sketch

    from magicallocks.jewelbox import JewelBox
    from magicallocks.unlocks import Crystal

WIDTH, HEIGHT = 120.0, 88.0
LID = 18.0  # the open lid, over the case
RADIUS = 7.0  # a crystal's, about its middle
SMALLEST = 8.5  # points: a name is never smaller


def _cut(*right: tuple[float, float]) -> tuple[XY, ...]:
    """Return a cut from the corners of its ``right`` side, top to bottom: the left mirrors it."""
    left = [(-x, y) for x, y in reversed(right) if x]
    return tuple(XY(x, y) for x, y in (*right, *left))


SPARKS = ((0, -1), (0.87, -0.5), (0.87, 0.5), (0, 1), (-0.87, 0.5), (-0.87, -0.5))
"""Which ways a filled crystal throws its sparks."""


class Case(Piece["JewelBox"]):
    """The case itself, its lid open: nothing on it to press."""

    def __init__(self) -> None:
        """Be all of the box."""
        super().__init__("case", None)

    def takes(self, game: JewelBox) -> bool:
        """Return that a press goes through it."""
        del game
        return False

    def draw(self, sketch: Sketch, box: Box, game: JewelBox) -> None:
        """Draw it."""
        del box, game
        colours = sketch.colours
        wood, gold = mix(colours.surface, colours.amber, 0.22), colours.amber
        lining = mix(colours.surface, arcane(colours), 0.35)
        sketch.box(4, 1, WIDTH - 8, LID + 4, fill=wood, line=gold, radius=5)
        sketch.box(8, 5, WIDTH - 16, LID - 3, fill=lining, radius=3)
        _sparkles(sketch, gold)
        sketch.box(1, LID, WIDTH - 2, HEIGHT - LID - 1, fill=wood, line=gold, radius=4)


def _sparkles(sketch: Sketch, colour: str) -> None:
    """Draw the lid's mirror catching the light."""
    for x, y, size in (
        (24, 11, 2.2),
        (31, 14, 1.2),
        (60, 11.5, 1.6),
        (90, 10, 1.4),
        (97, 13, 2.0),
    ):
        _star(sketch, x, y, size, colour)


def _star(sketch: Sketch, x: float, y: float, size: float, colour: str) -> None:
    waist = size * 0.22
    tips = ((0, -size), (waist, -waist), (size, 0), (waist, waist),
            (0, size), (-waist, waist), (-size, 0), (-waist, -waist))  # fmt: skip
    points = [XY(x + dx, y + dy) for dx, dy in tips]
    sketch.shape(points, fill=colour)


class Crystals(Piece["JewelBox"]):
    """An unlock's place in the box: its crystals side by side, and its name under them.

    ``cut`` is its crystals' corners, about their middle; ``colour``, theirs in a palette.
    """

    def __init__(
        self, key: str, place: Place, cut: tuple[XY, ...], colour: Callable[[Palette], str]
    ) -> None:
        """Make the place of the unlock ``key``."""
        super().__init__(key, place)
        self.name = next(unlock.name for unlock in UNLOCKS if unlock.key == key)
        self.cut, self.colour = cut, colour

    def press(self, at: Point, box: Box, game: JewelBox) -> bool:
        """Pick it, to pour into; return that something was pressed."""
        del at, box
        game.pick(self.key)
        return True

    def draw(self, sketch: Sketch, box: Box, game: JewelBox) -> None:
        """Draw it, ringed if it's picked."""
        colours, pouring, ringed = sketch.colours, game.pouring, game.picked.key == self.key
        velvet = mix(colours.field, arcane(colours), 0.3 if ringed else 0.14)
        line = colours.primary if ringed else colours.border
        sketch.box(*box.sides, fill=velvet, line=line, radius=3)
        crystals = pouring.crystals(self.key)
        step = min(box.width / len(crystals), RADIUS * 2.5)
        first = box.centre.x - step * (len(crystals) - 1) / 2
        for i, crystal in enumerate(crystals):
            middle = XY(first + i * step, box.y + 10.5)
            self._crystal(sketch, middle, crystal)
            shine = pouring.shine(self.key, i)
            if shine is not None:
                self._burst(sketch, middle, shine)
        into = next((i for i, crystal in enumerate(crystals) if not crystal.full), None)
        if into is not None:
            for way in pouring.falling(self.key):
                self._falling(sketch, box, first + into * step, crystals[into], way)
        size = max(sketch.points(4.4), SMALLEST)
        ink = colours.text if ringed else colours.muted
        sketch.text(box.centre.x, box.bottom - 5, self.name, colour=ink, points=size, bold=ringed)

    def _crystal(self, sketch: Sketch, middle: XY, crystal: Crystal) -> None:
        """Draw one crystal, filled from the bottom by the shards in it."""
        colours = sketch.colours
        colour = self.colour(colours)
        corners = [XY(middle.x + p.x * RADIUS, middle.y + p.y * RADIUS) for p in self.cut]
        sketch.shape(corners, fill=mix(colours.field, colour, 0.1))
        if crystal.shards:
            top, bottom = min(p.y for p in corners), max(p.y for p in corners)
            level = bottom - (bottom - top) * crystal.shards / crystal.holds
            body = corners if crystal.full else below(corners, level)
            sketch.shape(body, fill=colour if crystal.full else mix(colours.field, colour, 0.7))
        if crystal.full:
            shine = mix(colour, "#FFFFFF", 0.45)
            table = [
                XY(middle.x + p.x * RADIUS * 0.5, middle.y + p.y * RADIUS * 0.5) for p in self.cut
            ]
            sketch.shape(table, fill=mix(colour, "#FFFFFF", 0.22))
            for corner, inner in zip(corners, table, strict=True):
                sketch.line(corner, inner, colour=shine, width=1.0)
            _star(sketch, middle.x + RADIUS * 0.6, middle.y - RADIUS * 0.7, 2.0, colours.text)
        sketch.shape(corners, line=colour if crystal.shards else mix(colours.field, colour, 0.55))

    def _falling(self, sketch: Sketch, box: Box, x: float, crystal: Crystal, way: float) -> None:
        """Draw a shard falling to the level in ``crystal``, ``way`` (0 to 1) of the way there."""
        top, bottom = box.y + 1.5, box.y + 10.5 + RADIUS
        level = bottom - 2 * RADIUS * crystal.shards / crystal.holds
        y = top + (level - top) * way * way
        colour = mix(self.colour(sketch.colours), "#FFFFFF", 0.35)
        sketch.shape([XY(x, y - 1.5), XY(x + 0.8, y), XY(x, y + 1.5), XY(x - 0.8, y)], fill=colour)

    def _burst(self, sketch: Sketch, middle: XY, shine: float) -> None:
        """Draw the sparks thrown out round a crystal just filled, ``shine`` (0 to 1) through."""
        colour = mix(self.colour(sketch.colours), "#FFFFFF", 0.5)
        out, size = RADIUS * (0.7 + 0.6 * shine), 2.4 * (1 - shine)
        for dx, dy in SPARKS:
            _star(sketch, middle.x + dx * out, middle.y + dy * out, size, colour)


def below(corners: Sequence[XY], level: float) -> list[XY]:
    """Return the part of the shape ``corners`` at or under the height ``level``."""
    kept = []
    for i, here in enumerate(corners):
        before = corners[i - 1]
        if (before.y >= level) != (here.y >= level):
            along = (level - before.y) / (here.y - before.y)
            kept.append(XY(before.x + (here.x - before.x) * along, level))
        if here.y >= level:
            kept.append(here)
    return kept


def _row(y: float, count: int) -> list[Place]:
    """Return ``count`` places side by side, ``y`` down the box."""
    gap, left, height = 3.0, 6.0, 29.0
    width = (WIDTH - 2 * left - gap * (count - 1)) / count
    return [Place.fixed(Box(left + i * (width + gap), y, width, height)) for i in range(count)]


_UPPER, _LOWER = _row(22.0, 2), _row(54.0, 3)
CRYSTALS = (
    Crystals(LONGER, _UPPER[0], _cut((0, -1), (0.7, -0.5), (0.7, 0.5), (0, 1)),
             lambda colours: colours.amber),
    Crystals(SIGHT, _UPPER[1], _cut((0, -1), (0.7, -0.7), (1, 0), (0.7, 0.7), (0, 1)),
             lambda colours: colours.primary),
    Crystals(POCKET, _LOWER[0], _cut((0, -1), (0.75, 0.05), (0.6, 0.7), (0, 1)),
             lambda colours: colours.green),
    Crystals(HEART, _LOWER[1],
             _cut((0, -0.5), (0.4, -0.9), (0.85, -0.75), (1, -0.25), (0, 1)),
             lambda colours: colours.red),
    Crystals(CARD, _LOWER[2], _cut((0.5, -1), (0.8, -0.7), (0.8, 0.7), (0.5, 1)),
             lambda colours: colours.purple),
)  # fmt: skip
"""Each unlock's place, in a cut and colour of its own."""
WHOLE = Box(0.0, 0.0, WIDTH, HEIGHT)
"""All of the box, in its units."""
BOX = Page((Case(), *CRYSTALS), key="jewellery box")
"""The box's page: put it on :data:`WHOLE`."""
