"""Drawing the jewellery box: a lined case, open, with a crystal for each unlock (no toolkit).

The box is :data:`WIDTH` by :data:`HEIGHT` units, the same on both screens: two rows of
:data:`PLACES`, an unlock to each, its crystals side by side in a cut and colour of its own
and its name under them. An empty crystal is an outline; shards fill it from the bottom; a
full one shines. The picked unlock's place is ringed. :func:`unlock_at` says which place a
press is on.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, NamedTuple

from sketchkit.palette import Palette, mix
from sketchkit.sketch import XY

from magicallocks.palette import arcane
from magicallocks.unlocks import CARD, HEART, LONGER, POCKET, SIGHT, UNLOCKS

if TYPE_CHECKING:
    from sketchkit.sketch import Sketch

    from magicallocks.pouring import Pouring
    from magicallocks.unlocks import Crystal

WIDTH, HEIGHT = 120.0, 88.0
LID = 18.0  # the open lid, over the case
RADIUS = 7.0  # a crystal's, about its middle
SMALLEST = 8.5  # points: a name is never smaller


class Place(NamedTuple):
    """An unlock's place in the box."""

    key: str
    x: float
    y: float
    width: float
    height: float


def _row(keys: Sequence[str], y: float) -> list[Place]:
    gap, left, height = 3.0, 6.0, 29.0
    width = (WIDTH - 2 * left - gap * (len(keys) - 1)) / len(keys)
    return [Place(key, left + i * (width + gap), y, width, height) for i, key in enumerate(keys)]


PLACES = (*_row((LONGER, SIGHT), 22.0), *_row((POCKET, HEART, CARD), 54.0))


def _cut(*right: tuple[float, float]) -> tuple[XY, ...]:
    """Return a cut from the corners of its ``right`` side, top to bottom: the left mirrors it."""
    left = [(-x, y) for x, y in reversed(right) if x]
    return tuple(XY(x, y) for x, y in (*right, *left))


CUTS: dict[str, tuple[XY, ...]] = {
    LONGER: _cut((0, -1), (0.7, -0.5), (0.7, 0.5), (0, 1)),
    SIGHT: _cut((0, -1), (0.7, -0.7), (1, 0), (0.7, 0.7), (0, 1)),
    POCKET: _cut((0, -1), (0.75, 0.05), (0.6, 0.7), (0, 1)),
    HEART: _cut((0, -0.5), (0.4, -0.9), (0.85, -0.75), (1, -0.25), (0, 1)),
    CARD: _cut((0.5, -1), (0.8, -0.7), (0.8, 0.7), (0.5, 1)),
}
"""Each unlock's cut: its crystals' corners, about their middle."""
SPARKS = ((0, -1), (0.87, -0.5), (0.87, 0.5), (0, 1), (-0.87, 0.5), (-0.87, -0.5))
"""Which ways a filled crystal throws its sparks."""
_NAMES = {unlock.key: unlock.name for unlock in UNLOCKS}


def unlock_at(x: float, y: float) -> str | None:
    """Return the key of the unlock whose place (``x``, ``y``) is in, if any."""
    for place in PLACES:
        if 0 <= x - place.x <= place.width and 0 <= y - place.y <= place.height:
            return place.key
    return None


def draw(sketch: Sketch, pouring: Pouring, picked: str) -> None:
    """Draw the box, its crystals as ``pouring`` shows them, with the unlock ``picked`` ringed."""
    colours = sketch.colours
    wood, gold = mix(colours.surface, colours.amber, 0.22), colours.amber
    lining = mix(colours.surface, arcane(colours), 0.35)
    sketch.box(4, 1, WIDTH - 8, LID + 4, fill=wood, line=gold, radius=5)
    sketch.box(8, 5, WIDTH - 16, LID - 3, fill=lining, radius=3)
    _sparkles(sketch, gold)
    sketch.box(1, LID, WIDTH - 2, HEIGHT - LID - 1, fill=wood, line=gold, radius=4)
    for place in PLACES:
        _place(sketch, place, pouring, ringed=place.key == picked)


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


def _place(sketch: Sketch, place: Place, pouring: Pouring, *, ringed: bool) -> None:
    """Draw one unlock's place: its crystals and its name."""
    colours = sketch.colours
    velvet = mix(colours.field, arcane(colours), 0.3 if ringed else 0.14)
    line = colours.primary if ringed else colours.border
    sketch.box(place.x, place.y, place.width, place.height, fill=velvet, line=line, radius=3)
    crystals = pouring.crystals(place.key)
    step = min(place.width / len(crystals), RADIUS * 2.5)
    first = place.x + place.width / 2 - step * (len(crystals) - 1) / 2
    for i, crystal in enumerate(crystals):
        middle = XY(first + i * step, place.y + 10.5)
        _crystal(sketch, place.key, middle, crystal)
        shine = pouring.shine(place.key, i)
        if shine is not None:
            _burst(sketch, place.key, middle, shine)
    into = next((i for i, crystal in enumerate(crystals) if not crystal.full), None)
    if into is not None:
        for way in pouring.falling(place.key):
            _falling(sketch, place, first + into * step, crystals[into], way)
    size = max(sketch.points(4.4), SMALLEST)
    ink = colours.text if ringed else colours.muted
    sketch.text(place.x + place.width / 2, place.y + place.height - 5, _NAMES[place.key],
                colour=ink, points=size, bold=ringed)  # fmt: skip


def _crystal(sketch: Sketch, key: str, middle: XY, crystal: Crystal) -> None:
    """Draw one crystal, filled from the bottom by the shards in it."""
    colours = sketch.colours
    colour = _colour(colours, key)
    corners = [XY(middle.x + p.x * RADIUS, middle.y + p.y * RADIUS) for p in CUTS[key]]
    sketch.shape(corners, fill=mix(colours.field, colour, 0.1))
    if crystal.shards:
        top, bottom = min(p.y for p in corners), max(p.y for p in corners)
        level = bottom - (bottom - top) * crystal.shards / crystal.holds
        body = corners if crystal.full else below(corners, level)
        sketch.shape(body, fill=colour if crystal.full else mix(colours.field, colour, 0.7))
    if crystal.full:
        shine = mix(colour, "#FFFFFF", 0.45)
        table = [
            XY(middle.x + p.x * RADIUS * 0.5, middle.y + p.y * RADIUS * 0.5) for p in CUTS[key]
        ]
        sketch.shape(table, fill=mix(colour, "#FFFFFF", 0.22))
        for corner, inner in zip(corners, table, strict=True):
            sketch.line(corner, inner, colour=shine, width=1.0)
        _star(sketch, middle.x + RADIUS * 0.6, middle.y - RADIUS * 0.7, 2.0, colours.text)
    sketch.shape(corners, line=colour if crystal.shards else mix(colours.field, colour, 0.55))


def _falling(sketch: Sketch, place: Place, x: float, crystal: Crystal, way: float) -> None:
    """Draw a shard falling to the level in ``crystal``, ``way`` (0 to 1) of the way there."""
    top, bottom = place.y + 1.5, place.y + 10.5 + RADIUS
    level = bottom - 2 * RADIUS * crystal.shards / crystal.holds
    y = top + (level - top) * way * way
    colour = mix(_colour(sketch.colours, place.key), "#FFFFFF", 0.35)
    sketch.shape([XY(x, y - 1.5), XY(x + 0.8, y), XY(x, y + 1.5), XY(x - 0.8, y)], fill=colour)


def _burst(sketch: Sketch, key: str, middle: XY, shine: float) -> None:
    """Draw the sparks thrown out round a crystal just filled, ``shine`` (0 to 1) through."""
    colour = mix(_colour(sketch.colours, key), "#FFFFFF", 0.5)
    out, size = RADIUS * (0.7 + 0.6 * shine), 2.4 * (1 - shine)
    for dx, dy in SPARKS:
        _star(sketch, middle.x + dx * out, middle.y + dy * out, size, colour)


def _colour(colours: Palette, key: str) -> str:
    return {LONGER: colours.amber, SIGHT: colours.primary, POCKET: colours.green,
            HEART: colours.red, CARD: colours.purple}[key]  # fmt: skip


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
