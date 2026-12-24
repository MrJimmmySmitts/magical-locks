"""The walls of a tutorial in parts, and what's covered, over its stones (no toolkit).

As the modes themselves draw them: gold walls between parts, a green ring round each sector
cleared, a slab over each part still covered, and (in a run) how many traps an uncovered
part holds before it's begun. The vault's Cross is outlined and named as a vault's runes are.
A zone with a ward raised is ringed in the primary colour.
"""

from __future__ import annotations

from arcadekit.vector import Vec
from sketchkit.palette import mix
from sketchkit.sketch import Sketch

from magicallocks.drawing import lock as plain
from magicallocks.drawing.glow import glowing_frame
from magicallocks.runes import NAMES, Rune
from magicallocks.runlesson import PracticeRun
from magicallocks.vaultlesson import MARKED, PracticeVault
from magicallocks.walled import Part, WalledLesson

WALL = 3.0  # a wall, in pixels
RING = 0.12  # a ring, in from its walls, in stones
COVER = 0.5  # how much of the screen's colour goes into a slab
TEXT = 0.55  # the words' height, in stones
GLOW = 6.0  # the glow round the rune's sector, in pixels wide
NAME_PLATE = (2.0, 0.7)  # the plate under a rune's name, in stones
PLATE = (3.1, 0.95)  # the plate under a count of traps, in stones


def draw_parts(sketch: Sketch, game: WalledLesson) -> None:
    """Draw ``game``'s slabs, rings and walls over its stones."""
    colours = sketch.colours
    fill, gold = plain.rim_colours(colours)
    points = sketch.points(TEXT)
    columns, rows = game.size.columns, game.size.rows
    side = game.sectors.side
    for part in game.parts():
        left, top, wide, high = _box(game, part)
        middle = (left + wide / 2, top + high / 2)
        if part not in game.uncovered:
            sketch.box(left, top, wide, high, fill=mix(mix(colours.raised, fill, 0.3),
                                                       colours.bg, COVER))  # fmt: skip
            sketch.text(*middle, "Covered", colour=colours.muted, points=points, bold=True)
            continue
        for x in range(left + side, left + wide, side):  # (where its sectors meet)
            sketch.line(Vec(x, top), Vec(x, top + high), colour=colours.faint, width=1.0)
        if isinstance(game, PracticeRun) and part not in game.opened:
            across, down = PLATE
            sketch.box(middle[0] - across / 2, middle[1] - down / 2, across, down,
                       fill=colours.raised, line=gold, radius=0.2)  # fmt: skip
            sketch.text(*middle, f"{game.traps_in(part)} traps", colour=colours.text,
                        points=points, bold=True)  # fmt: skip
        elif isinstance(game, PracticeVault) and part in game.warded:
            sketch.box(left + RING, top + RING, wide - 2 * RING, high - 2 * RING,
                       line=colours.primary, radius=0.2)  # fmt: skip
    for sector in sorted(game.solved):
        left, top, wide, high = game.sectors.box(sector)
        sketch.box(left + RING, top + RING, wide - 2 * RING, high - 2 * RING,
                   line=colours.green, radius=0.2)  # fmt: skip
    wide, high = game.part_size
    for x in range(0, columns + 1, wide):
        sketch.line(Vec(x, 0), Vec(x, rows), colour=gold, width=WALL)
    for y in range(0, rows + 1, high):
        sketch.line(Vec(0, y), Vec(columns, y), colour=gold, width=WALL)
    if isinstance(game, PracticeVault) and MARKED not in game.solved:
        _draw_rune(sketch, game)


def _draw_rune(sketch: Sketch, game: PracticeVault) -> None:
    """Outline the Cross, once its zone is uncovered, with its name on its lower edge."""
    left, top, wide, high = game.sectors.box(MARKED)
    if game.part_of((left, top)) not in game.uncovered:
        return
    colours = sketch.colours
    glowing_frame(sketch, (left + RING, top + RING, wide - 2 * RING, high - 2 * RING),
                  colours.purple, width=GLOW)  # fmt: skip
    middle, foot = left + wide / 2, top + high
    across, down = NAME_PLATE
    sketch.box(middle - across / 2, foot - down / 2, across, down, fill=colours.raised,
               line=colours.purple, radius=0.2)  # fmt: skip
    sketch.text(middle, foot, NAMES[Rune.CROSS], colour=colours.purple,
                points=sketch.points(TEXT), bold=True)  # fmt: skip


def _box(game: WalledLesson, part: Part) -> tuple[int, int, int, int]:
    wide, high = game.part_size
    return part[0] * wide, part[1] * high, wide, high
