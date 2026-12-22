"""A run of The Hourglass drawn: its sectors uncovered, walled, in the dark (no toolkit).

Only the sectors uncovered are drawn, their stones as any lock's
(:mod:`magicallocks.drawing.lock`); the rest is dark ground. Each has walls of the rim's
gold, and one not touched yet says how many traps it holds, so the player can choose where
to go. A cleared one is ringed in green. The map is drawn by sector, not by stone.
"""

from __future__ import annotations

from collections.abc import Iterator, Set
from weakref import WeakKeyDictionary

from arcadekit.vector import Vec
from sketchkit.palette import Palette, mix
from sketchkit.sketch import Sketch

from magicallocks.drawing import lock as plain
from magicallocks.drawing.done import faded
from magicallocks.drawing.glow import glowing_frame
from magicallocks.hourglass import Run
from magicallocks.sectors import Sector

DARK = 0.6  # how much of the screen's colour goes into the ground still covered
WALL = 3.0  # a wall, in pixels
RING = 0.15  # a cleared sector's ring, in from its walls, in stones
COUNT_TEXT = 1.5  # how tall the traps an untouched sector holds are written, in stones
READABLE = 11.0  # the smallest they're written, in points

Finished = tuple[int, int, str, str]  # a finished stone: its place, its number and its colour
_cleared: WeakKeyDictionary[Run, tuple[Palette, dict[Sector, list[Finished]]]] = (
    WeakKeyDictionary()
)
"""Each run's cleared sectors, as they were last coloured (:func:`_draw_cleared`)."""


def draw(sketch: Sketch, game: Run) -> None:
    """Draw the run's sectors in sight, stone by stone (in rows, if there are too many)."""
    _ground(sketch, game)
    sectors = list(_in_sight(sketch, game))
    colours = sketch.colours
    if len(sectors) * game.sectors.side**2 > plain.WHOLE_UP_TO:
        _draw_far(sketch, game, sectors, numbers=True)
    else:
        across, down = plain.in_sight(sketch, game)
        # (every floor before any stone: the phone keeps its stones on small tiles, but
        # draws all that comes after a shape too big for one on a single canvas)
        side = game.sectors.side
        for row, start, end in _joined(sorted((y, x) for x, y in game.uncovered)):
            sketch.box(start * side, row * side, (end - start) * side, side, fill=colours.surface)
        for sector in sectors:
            left, top, width, height = game.sectors.box(sector)
            columns = range(max(left, across.start), min(left + width, across.stop))
            rows = range(max(top, down.start), min(top + height, down.stop))
            if sector in game.solved:
                _draw_cleared(sketch, game, sector, columns, rows)
                continue
            cells = [(x, y) for y in rows for x in columns]
            plain.draw_stones(sketch, game, cells, lambda _cell: colours, floored=True)
    _walls(sketch, game, sectors)


def _draw_cleared(sketch: Sketch, game: Run, sector: Sector, columns: range, rows: range) -> None:
    """Draw a cleared sector's stones in ``columns`` and ``rows``, over its floor.

    As :func:`~magicallocks.drawing.lock.draw_stones` would, all finished with; but nothing
    in it changes again, so what each shows is worked out once, not at every drawing.
    """
    colours = sketch.colours
    kept = _cleared.get(game)
    if kept is None or kept[0] != colours:
        kept = _cleared[game] = (colours, {})
    shown = kept[1].get(sector)
    if shown is None:
        shown = kept[1][sector] = list(_finished(game, sector, colours))
    points = sketch.points(plain.TEXT)
    stone, star = plain.done_stone(colours)
    for x, y, number, ink in shown:
        if x not in columns or y not in rows:
            continue
        if number:
            sketch.text(x + 0.5, y + 0.5, number, colour=ink, points=points, bold=True)
        else:
            plain.draw_stone(sketch, (x, y), stone)
            sketch.text(x + 0.5, y + 0.5, plain.SEAL, colour=star, points=points, bold=True)


def _finished(game: Run, sector: Sector, colours: Palette) -> Iterator[Finished]:
    """Yield what a cleared ``sector``'s stones show: its numbers, and its traps (no number)."""
    for cell in game.sectors.cells(sector):
        if cell in game.traps:
            yield *cell, "", ""
        elif energy := game.energy(cell):
            yield *cell, str(energy), faded(plain.energy_colour(energy, colours), colours)


def distant(sketch: Sketch, game: Run) -> None:
    """Draw the run zoomed out too far to touch: its stones in rows, without numbers."""
    _ground(sketch, game)
    sectors = list(_in_sight(sketch, game))
    _draw_far(sketch, game, sectors, numbers=False)
    _walls(sketch, game, sectors)


def overview(sketch: Sketch, game: Run, seen: tuple[float, float, float, float]) -> None:
    """Draw the run's map: a box for each sector uncovered, lighter as it's opened."""
    _ground(sketch, game)
    colours = sketch.colours
    dark, _line = plain.charged(colours)
    for sector in sorted(game.uncovered):
        cells = list(game.sectors.cells(sector))
        opened = sum(cell in game.dissipated for cell in cells) / len(cells)
        solved = sector in game.solved
        sketch.box(*game.sectors.box(sector),
                   fill=colours.surface if solved else mix(dark, colours.surface, opened),
                   line=colours.green if solved else plain.rim_colours(colours)[1])  # fmt: skip
    glowing_frame(sketch, seen, colours.primary, width=plain.SOLVED_GLOW)


def _ground(sketch: Sketch, game: Run) -> None:
    """Draw the dark ground every sector starts under."""
    colours = sketch.colours
    sketch.frame(0, 0, game.width, game.height)
    sketch.box(0, 0, game.width, game.height, fill=mix(colours.raised, colours.bg, DARK))


def _in_sight(sketch: Sketch, game: Run) -> Iterator[Sector]:
    """Yield the uncovered sectors in sight."""
    across, down = plain.in_sight(sketch, game)
    for sector in sorted(game.uncovered):
        left, top, width, height = game.sectors.box(sector)
        if (left < across.stop and left + width > across.start
                and top < down.stop and top + height > down.start):  # fmt: skip
            yield sector


def _draw_far(sketch: Sketch, game: Run, sectors: list[Sector], *, numbers: bool) -> None:
    for sector in sectors:
        left, top, width, height = game.sectors.box(sector)
        plain.draw_far(sketch, game, range(left, left + width), range(top, top + height),
                       numbers=numbers)  # fmt: skip


def _walls(sketch: Sketch, game: Run, sectors: list[Sector]) -> None:
    """Draw the sectors' walls, the cleared ones' rings, and the untouched ones' traps.

    A plain outline each: a vault's glowing rings (thirteen shapes each) made a drag on
    the phone miss a frame.
    """
    colours = sketch.colours
    gold = plain.rim_colours(colours)[1]
    points = sketch.points(COUNT_TEXT)
    side = game.sectors.side
    for (ax, ay), (bx, by) in _wall_lines(game.uncovered):
        sketch.line(Vec(ax * side, ay * side), Vec(bx * side, by * side), colour=gold, width=WALL)
    for sector in sectors:
        left, top, width, height = game.sectors.box(sector)
        if sector in game.solved:
            sketch.box(left + RING, top + RING, width - 2 * RING, height - 2 * RING,
                       line=colours.green)  # fmt: skip
        elif sector not in game.dealt and points >= READABLE:
            sketch.text(left + width / 2, top + height / 2, f"{game.traps_at(sector)} traps",
                        colour=colours.text, points=points, bold=True)  # fmt: skip


def _wall_lines(uncovered: Set[Sector]) -> list[tuple[Sector, Sector]]:
    """Return the walls round ``uncovered`` sectors, each as long as it runs unbroken.

    From corner to corner, in sectors. They're the whole run's, not only those in sight:
    a long wall stays the same as the view moves, so the phone is seldom sent one again
    (one a sector, they all were as more came near, and a drag missed a frame).
    """
    level = sorted({(y + below, x) for x, y in uncovered for below in (0, 1)})
    upright = sorted({(x + right, y) for x, y in uncovered for right in (0, 1)})
    return [((start, at), (end, at)) for at, start, end in _joined(level)] + [
        ((at, start), (at, end)) for at, start, end in _joined(upright)
    ]


def _joined(pieces: list[tuple[int, int]]) -> Iterator[tuple[int, int, int]]:
    """Yield each line's place, start and end, from its sorted (place, start) unit pieces."""
    line: tuple[int, int, int] | None = None
    for at, start in pieces:
        if line and line[0] == at and line[2] == start:
            line = (at, line[1], start + 1)
            continue
        if line:
            yield line
        line = (at, start, start + 1)
    if line:
        yield line
