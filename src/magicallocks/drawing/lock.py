"""A magical lock drawn: rune stones, energies, seals and traps (no toolkit; no art yet).

Stones still charged glow faintly violet; dissipated ones are flat, showing
the energy around them in each number's own colour, as in the original (1
blue, 2 green, ...). A seal is a star. When a trap goes off, the traps show:
the one that went off flares red, and a seal on a stone that wasn't a trap is
crossed out. A lock that isn't open yet says at which level it opens.

A lock in sectors (the sanctum) shows where they meet; a solved one is ringed
in green with its traps shown, and for a moment a note over the stone that
solved it says how many are left (:func:`news_text`).
"""

from __future__ import annotations

from arcadekit.vector import Vec
from sketchkit.palette import Palette, mix
from sketchkit.sketch import Sketch

from magicallocks.lock import Cell, Lock

GAP = 0.06  # between stones, in stones
SEAL = "✦"
WRONG = "✕"
TEXT = 0.6  # the numbers' height, in stones
BORDER = 0.75  # round the map, in stones
GLOW = 0.22  # how much violet goes into a charged stone
TRAP = 0.22  # a trap's radius, in stones
FLARE = 0.46  # the ring round the trap that went off
CLOSED_TEXT = 0.6  # what a closed lock says, in stones
NEWS_TEXT = 0.6  # a solved sector's note, in stones
NEWS_WIDTH = 9.0  # its band, in stones
SECTOR_LINE = 2.0  # where sectors meet, in pixels


def energy_colour(energy: int, colours: Palette) -> str:
    """Return the colour of an energy's number, each its own (1 blue, 2 green, ...)."""
    shades = {
        1: colours.primary,
        2: colours.green,
        3: colours.red,
        4: mix(colours.purple, colours.text, 0.45),  # (apart from the primary, if alike)
        5: colours.amber,
        6: mix(colours.green, colours.primary, 0.5),
        7: colours.text,
        8: colours.muted,
    }
    return shades.get(energy, colours.text)


def charged(colours: Palette) -> tuple[str, str]:
    """Return a charged stone's fill and outline."""
    return mix(colours.track, colours.purple, GLOW), mix(colours.border, colours.purple, 0.4)


def _stone(sketch: Sketch, cell: Cell, fill: str, line: str | None = None) -> None:
    x, y = cell
    sketch.box(x + GAP, y + GAP, 1 - 2 * GAP, 1 - 2 * GAP, fill=fill, line=line, radius=0.12)


def draw(sketch: Sketch, game: Lock) -> None:
    """Draw the lock's face: charged stones raised, dissipated ones flat with their energies."""
    colours = sketch.colours
    size = sketch.points(TEXT)
    sketch.frame(0, 0, game.width, game.height)
    fill, line = charged(colours)
    sprung = game.over and not game.won
    for cell in game.cells():
        x, y = cell
        middle = (x + 0.5, y + 0.5)
        if cell in game.dissipated:
            _stone(sketch, cell, colours.surface)
            energy = game.energy(cell)
            if energy:
                colour = energy_colour(energy, colours)
                sketch.text(*middle, str(energy), colour=colour, points=size, bold=True)
        elif (sprung and cell in game.traps and cell not in game.seals) or game.revealed(cell):
            _draw_trap(sketch, game, cell)
        else:
            _stone(sketch, cell, fill, line)
            if cell in game.seals:
                wrong = sprung and cell not in game.traps
                mark, ink = (WRONG, colours.red) if wrong else (SEAL, colours.amber)
                sketch.text(*middle, mark, colour=ink, points=size, bold=True)
    _draw_sectors(sketch, game)
    news = game.news
    if news is not None:
        _draw_news(sketch, game, *news)
    if game.closed_until is not None:
        _draw_closed(sketch, game, game.closed_until)


def news_text(left: int) -> str:
    """Return what's said as a sector is solved, with ``left`` still to solve."""
    return f"Sector solved · {left} left"


def _draw_sectors(sketch: Sketch, game: Lock) -> None:
    """Draw where sectors meet, and ring each solved one (no sectors: nothing)."""
    sectors = game.sectors
    if sectors is None:
        return
    colours = sketch.colours
    for column in range(sectors.side, game.size.columns, sectors.side):
        sketch.line(Vec(column, 0), Vec(column, game.height), colour=colours.faint,
                    width=SECTOR_LINE)  # fmt: skip
    for row in range(sectors.side, game.size.rows, sectors.side):
        sketch.line(Vec(0, row), Vec(game.width, row), colour=colours.faint, width=SECTOR_LINE)
    for sector in game.solved:
        left, top, width, height = sectors.box(sector)
        sketch.box(left, top, width, height, line=colours.green)


def _draw_news(sketch: Sketch, game: Lock, where: Cell, left: int) -> None:
    """Write the solved sector's note on a band over ``where`` (kept on the lock)."""
    colours = sketch.colours
    width = min(NEWS_WIDTH, game.width)
    height = 2 * NEWS_TEXT + 0.4
    x = min(max(where[0] + 0.5 - width / 2, 0.0), game.width - width)
    y = min(max(where[1] - height - 0.5, 0.0), game.height - height)
    sketch.box(x, y, width, height, fill=colours.surface, line=colours.green, radius=0.3)
    sketch.text(x + width / 2, y + height / 2, news_text(left), colour=colours.text,
                points=sketch.points(NEWS_TEXT), bold=True)  # fmt: skip


def _draw_trap(sketch: Sketch, game: Lock, cell: Cell) -> None:
    colours = sketch.colours
    middle = Vec(cell[0] + 0.5, cell[1] + 0.5)
    went_off = cell == game.sprung
    _stone(sketch, cell, colours.red if went_off else colours.surface)
    sketch.circle(middle, TRAP, fill=colours.on_primary if went_off else colours.purple)
    if went_off:
        sketch.circle(middle, FLARE, line=colours.on_primary)


def _draw_closed(sketch: Sketch, game: Lock, level: int) -> None:
    colours = sketch.colours
    height = 3 * CLOSED_TEXT + 1
    top = (game.height - height) / 2
    sketch.box(1, top, game.width - 2, height, fill=colours.surface, line=colours.border,
               radius=0.4)  # fmt: skip
    points = sketch.points(CLOSED_TEXT)
    middle = game.width / 2
    name = f"The {game.size.label.lower()} won't open yet"
    sketch.text(middle, top + 0.5 + CLOSED_TEXT, name, colour=colours.text, points=points,
                bold=True)  # fmt: skip
    opens = f"It opens at arcanist level {level}"
    sketch.text(middle, top + 0.5 + 2.2 * CLOSED_TEXT, opens, colour=colours.muted,
                points=points)  # fmt: skip


def overview(sketch: Sketch, game: Lock, seen: tuple[float, float, float, float]) -> None:
    """Draw a map of the whole lock, the part in view (left, top, width, height) outlined.

    Charged stones are dark, dissipated ones plain and seals amber; the sketch's
    units are stones, so it's drawn as small as the sketch is scaled. Stones side
    by side in a row with the same colour are drawn as one box (too small to see
    the gaps between them anyway), so it's a few dozen boxes, not hundreds.
    """
    colours = sketch.colours
    sketch.box(-BORDER, -BORDER, game.width + 2 * BORDER, game.height + 2 * BORDER,
               line=colours.faint, fill=colours.border, radius=BORDER)  # fmt: skip
    dark = mix(colours.faint, colours.purple, GLOW)  # darker than on the face
    for row in range(game.size.rows):
        start, fill = 0, ""
        for column in range(game.size.columns + 1):
            here = _map_colour(game, (column, row), colours, dark)
            if here != fill:
                if fill:
                    sketch.box(start + GAP, row + GAP, column - start - 2 * GAP, 1 - 2 * GAP,
                               fill=fill)  # fmt: skip
                start, fill = column, here
    if game.sectors is not None:
        for sector in game.solved:
            sketch.box(*game.sectors.box(sector), line=colours.green)
    left, top, width, height = seen
    sketch.box(left, top, width, height, line=colours.primary)


def _map_colour(game: Lock, cell: Cell, colours: Palette, dark: str) -> str:
    """Return a stone's colour on the map ("" past the end of the row)."""
    if cell[0] >= game.size.columns:
        return ""
    if cell in game.seals:
        return colours.amber
    if cell in game.dissipated:
        return colours.surface
    return dark


def traps_left(game: Lock) -> int:
    """Return the traps not yet sealed (the counter)."""
    return game.traps_left
