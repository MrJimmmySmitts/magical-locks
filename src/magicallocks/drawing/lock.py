"""A magical lock drawn: rune stones, energies, seals and traps (no toolkit; no art yet).

Stones still charged glow faintly violet; dissipated ones are flat, showing
the energy around them in each number's own colour, as in the original (1
blue, 2 green, ...). A seal is a star. When a trap goes off, the traps show:
the one that went off flares red, and a seal on a stone that wasn't a trap is
crossed out. (A lock that isn't open yet says what opens it in the banner over the
play: :func:`magicallocks.words.closed_note`.)

The lock is set in a rim (:func:`draw_rim`), a band of tarnished gold round its
face, so its edge is plain however far the view is moved past it: beyond the rim
there's only the screen, never anything like a stone.

A lock in sectors (the sanctum and bigger) shows where they meet; a solved one
is ringed in green with its traps sealed by the lock (a dimmer star than the
player's own seals), and for a moment a note over the stone
that solved it says how many are left (:func:`news_text`); so does a note over
the stone where a trap went off and reset the lock. Until the traps of a reset
are dealt, a number that counts some of them isn't shown.

Only the stones in sight are drawn (:meth:`~sketchkit.sketch.Sketch.seen`): an
archive has twelve thousand, and a phone shows a few hundred. The map
(:func:`overview`) draws a row of stones of one colour as a single box.
"""

from __future__ import annotations

import functools
import math
from collections.abc import Callable, Iterable

from arcadekit.vector import Vec
from sketchkit.palette import Palette, mix
from sketchkit.sketch import Sketch

from magicallocks.lock import Cell, Lock, News
from magicallocks.vaultnews import ZoneNews
from magicallocks.vaultwords import zone_news_text

GAP = 0.06  # between stones, in stones
SEAL = "✦"
SOLVED_SEAL = 0.45  # how much a solved sector's traps' stars fade into their stones
WRONG = "✕"
TEXT = 0.6  # the numbers' height, in stones
BORDER = 0.75  # round the map, in stones
GLOW = 0.22  # how much violet goes into a charged stone
TRAP = 0.22  # a trap's radius, in stones
FLARE = 0.46  # the ring round the trap that went off
NEWS_TEXT = 0.6  # a solved sector's note, in stones
NEWS_WIDTH = 9.0  # its band, in stones
NEWS_CHAR = 0.32  # the band's width for each letter of a long note, in stones
SECTOR_LINE = 2.0  # where sectors meet, in pixels
RIM = 0.45  # the band round the lock's face, in stones
RIM_GOLD = 0.4  # how much gold goes into it


def solved_seal(colours: Palette) -> str:
    """Return the colour of a solved sector's traps' stars: a dimmer amber than a seal's.

    The lock seals them itself, so they're told apart from the player's own seals.
    """
    fill, _line = charged(colours)
    return mix(colours.amber, fill, SOLVED_SEAL)


def energy_colour(energy: int, colours: Palette) -> str:
    """Return the colour of an energy's number, each its own (1 blue, 2 green, ...)."""
    return _energy_colours(colours).get(energy, colours.text)


@functools.cache
def _energy_colours(colours: Palette) -> dict[int, str]:
    """Return each energy's colour in ``colours``, worked out once (a few thousand a paint)."""
    return {
        1: colours.primary,
        2: colours.green,
        3: colours.red,
        4: mix(colours.purple, colours.text, 0.45),  # (apart from the primary, if alike)
        5: colours.amber,
        6: mix(colours.green, colours.primary, 0.5),
        7: colours.text,
        8: colours.muted,
    }


@functools.cache
def charged(colours: Palette) -> tuple[str, str]:
    """Return a charged stone's fill and outline (worked out once a palette: every stone asks)."""
    return mix(colours.track, colours.purple, GLOW), mix(colours.border, colours.purple, 0.4)


WHOLE_UP_TO = 1600
"""The most stones in sight drawn one by one (a whole sanctum is 1,536). Further out,
they're drawn as the map draws them (:func:`_draw_far`): an archive's view on the
desktop opens with nearly three thousand, which one by one miss a frame (28 ms a
paint), and a phone pinched out to the whole archive would send twelve thousand
shapes at once."""
READABLE = 6.0  # the smallest number worth drawing, in points
FAR_LINE = 1.0  # the gaps between stones, far out, in pixels


def _stone(sketch: Sketch, cell: Cell, fill: str, line: str | None = None) -> None:
    x, y = cell
    sketch.box(x + GAP, y + GAP, 1 - 2 * GAP, 1 - 2 * GAP, fill=fill, line=line, radius=0.12)


def _draw_far(
    sketch: Sketch, game: Lock, across: range, down: range, *, numbers: bool = True
) -> None:
    """Draw the stones in sight as the map does, with the gaps between them as lines.

    Each run of alike stones along a row is one box, and the gaps are a line along
    each row and down each column: a few hundred shapes however many stones. Seals
    are amber, and after a lock stays shut its traps red; the numbers are written
    only while they can be read (and never without ``numbers``).
    """
    colours = sketch.colours
    fill, _line = charged(colours)
    sprung = game.over and not game.won
    size = sketch.points(TEXT)
    readable = numbers and size >= READABLE

    def colour(cell: Cell) -> str:
        if sprung and cell in game.traps and cell not in game.seals:
            return colours.red
        if readable and cell in game.seals:  # (a solved sector's traps are sealed too)
            return fill  # (its star is written on it)
        return _map_colour(game, cell, colours, fill)

    for row in down:
        _draw_runs(sketch, row, across, colour)
    left, right, top, bottom = across.start, across.stop, down.start, down.stop
    for column in range(left + 1, right):
        sketch.line(Vec(column, top), Vec(column, bottom), colour=colours.surface,
                    width=FAR_LINE)  # fmt: skip
    for row in range(top + 1, bottom):
        sketch.line(Vec(left, row), Vec(right, row), colour=colours.surface, width=FAR_LINE)
    if not readable:
        return
    for cell in ((x, y) for y in down for x in across):
        middle = (cell[0] + 0.5, cell[1] + 0.5)
        if game.revealed(cell):
            sketch.text(*middle, SEAL, colour=solved_seal(colours), points=size, bold=True)
            continue
        if cell in game.seals:
            wrong = sprung and cell not in game.traps
            mark, ink = (WRONG, colours.red) if wrong else (SEAL, colours.amber)
            sketch.text(*middle, mark, colour=ink, points=size, bold=True)
            continue
        energy = game.energy(cell) if cell in game.dissipated else 0
        if energy and game.told(cell):
            colour_of = energy_colour(energy, colours)
            sketch.text(*middle, str(energy), colour=colour_of, points=size, bold=True)


def _draw_runs(sketch: Sketch, row: int, across: range, colour: Callable[[Cell], str]) -> None:
    """Draw ``row``'s stones in ``across``, each run of one colour as a single box."""
    start, fill = across.start, ""
    for column in range(across.start, across.stop + 1):
        here = colour((column, row)) if column < across.stop else ""
        if here != fill:
            if fill:
                sketch.box(start + GAP, row + GAP, column - start - 2 * GAP, 1 - 2 * GAP,
                           fill=fill)  # fmt: skip
            start, fill = column, here


def in_sight(sketch: Sketch, game: Lock) -> tuple[range, range]:
    """Return the columns and rows of the stones in sight (all of them, if it can't say)."""
    seen = sketch.seen()
    columns, rows = game.size.columns, game.size.rows
    if seen is None:
        return range(columns), range(rows)
    left, top, right, bottom = seen
    return (
        range(max(math.floor(left), 0), min(math.ceil(right), columns)),
        range(max(math.floor(top), 0), min(math.ceil(bottom), rows)),
    )


def draw(sketch: Sketch, game: Lock) -> None:
    """Draw the lock's face: charged stones raised, dissipated ones flat with their energies."""
    draw_rim(sketch, game)
    sketch.frame(0, 0, game.width, game.height)
    across, down = in_sight(sketch, game)
    if len(across) * len(down) > WHOLE_UP_TO:
        _draw_far(sketch, game, across, down)
        _draw_overlays(sketch, game)
        return
    colours = sketch.colours
    draw_stones(sketch, game, ((x, y) for y in down for x in across), lambda _cell: colours)
    _draw_overlays(sketch, game)


def draw_distant(sketch: Sketch, game: Lock) -> None:
    """Draw the lock zoomed out too far to touch: as the map draws it, with no numbers.

    The stones in sight go in runs of one colour, as far out (:func:`_draw_far`)
    however few there are, so nothing a finger can't yet point at is drawn stone
    by stone; the sectors and a note go over them as ever.
    """
    draw_rim(sketch, game)
    sketch.frame(0, 0, game.width, game.height)
    across, down = in_sight(sketch, game)
    _draw_far(sketch, game, across, down, numbers=False)
    _draw_overlays(sketch, game)


def draw_stones(
    sketch: Sketch, game: Lock, cells: Iterable[Cell], colours_of: Callable[[Cell], Palette]
) -> None:
    """Draw ``cells``' stones one by one, each in its own colours (a lesson dims some)."""
    size = sketch.points(TEXT)
    sprung = game.over and not game.won
    for cell in cells:
        colours = colours_of(cell)
        x, y = cell
        middle = (x + 0.5, y + 0.5)
        if cell in game.dissipated:
            _stone(sketch, cell, colours.surface)
            energy = game.energy(cell)
            if energy and game.told(cell):
                colour = energy_colour(energy, colours)
                sketch.text(*middle, str(energy), colour=colour, points=size, bold=True)
        elif sprung and cell in game.traps and cell not in game.seals:
            _draw_trap(sketch, game, cell)
        else:
            fill, line = charged(colours)
            _stone(sketch, cell, fill, line)
            if game.revealed(cell):  # (sealed by the lock when its sector was solved)
                ink = solved_seal(colours)
                sketch.text(*middle, SEAL, colour=ink, points=size, bold=True)
            elif cell in game.seals:
                wrong = sprung and cell not in game.traps
                mark, ink = (WRONG, colours.red) if wrong else (SEAL, colours.amber)
                sketch.text(*middle, mark, colour=ink, points=size, bold=True)


def rim_colours(colours: Palette) -> tuple[str, str]:
    """Return the rim's fill and its outline: tarnished gold, unlike any stone or the screen."""
    return mix(colours.border, colours.amber, RIM_GOLD), colours.amber


def draw_rim(sketch: Sketch, game: Lock) -> None:
    """Draw the band round the lock's face (under it), so where the lock ends is plain."""
    fill, line = rim_colours(sketch.colours)
    sketch.box(-RIM, -RIM, game.width + 2 * RIM, game.height + 2 * RIM, fill=fill, line=line,
               radius=RIM)  # fmt: skip


def _draw_overlays(sketch: Sketch, game: Lock) -> None:
    """Draw what goes over the stones: the sectors, a note, and a closed lock's words."""
    _draw_sectors(sketch, game)
    news = game.news
    if news is not None:
        _draw_news(sketch, game, news)


def news_text(news: News) -> str:
    """Return what's said as a sector is solved, or a trap resets the lock (or a vault's zone)."""
    if isinstance(news, ZoneNews):
        return zone_news_text(news)
    if not news.trap:
        return f"Sector solved · {news.sectors_left} left"
    if news.lives is None:
        return "A trap went off · the lock resets"
    lives = "1 life" if news.lives == 1 else f"{news.lives} lives"
    return f"A trap went off · {lives} left"


def lives_text(game: Lock) -> str:
    """Return the lives left (the score bar's own figure): ``3/5``, or ``∞`` in Zen."""
    if game.lives is None:
        return "∞"
    return f"{game.lives}/{game.most_lives}"


def _draw_sectors(sketch: Sketch, game: Lock) -> None:
    """Draw where sectors meet, and ring each solved one (a lock of one sector: nothing)."""
    sectors = game.sectors
    if len(sectors) == 1:
        return
    colours = sketch.colours
    across, down = in_sight(sketch, game)  # (only the stretch in sight: a vault has dozens)
    left, right, top, bottom = across.start, across.stop, down.start, down.stop
    side = sectors.side
    for column in range(
        max(-(-left // side), 1) * side, min(right, game.size.columns - 1) + 1, side
    ):
        sketch.line(Vec(column, top), Vec(column, bottom), colour=colours.faint,
                    width=SECTOR_LINE)  # fmt: skip
    for row in range(max(-(-top // side), 1) * side, min(bottom, game.size.rows - 1) + 1, side):
        sketch.line(Vec(left, row), Vec(right, row), colour=colours.faint, width=SECTOR_LINE)
    for sector in game.solved:
        left, top, width, height = sectors.box(sector)
        sketch.box(left, top, width, height, line=colours.green)


def _draw_news(sketch: Sketch, game: Lock, news: News) -> None:
    """Write the note on a band over where it happened (kept on the lock)."""
    colours = sketch.colours
    where = news.where
    said = news_text(news)
    width = min(max(NEWS_WIDTH if not news.trap else NEWS_WIDTH + 2, NEWS_CHAR * len(said)),
                game.width)  # fmt: skip
    height = 2 * NEWS_TEXT + 0.4
    x = min(max(where[0] + 0.5 - width / 2, 0.0), game.width - width)
    y = min(max(where[1] - height - 0.5, 0.0), game.height - height)
    ring = colours.red if news.trap else colours.green
    sketch.box(x, y, width, height, fill=colours.surface, line=ring, radius=0.3)
    sketch.text(x + width / 2, y + height / 2, said, colour=colours.text,
                points=sketch.points(NEWS_TEXT), bold=True)  # fmt: skip


def _draw_trap(sketch: Sketch, game: Lock, cell: Cell) -> None:
    colours = sketch.colours
    middle = Vec(cell[0] + 0.5, cell[1] + 0.5)
    went_off = cell == game.sprung
    _stone(sketch, cell, colours.red if went_off else colours.surface)
    sketch.circle(middle, TRAP, fill=colours.on_primary if went_off else colours.purple)
    if went_off:
        sketch.circle(middle, FLARE, line=colours.on_primary)


def overview(sketch: Sketch, game: Lock, seen: tuple[float, float, float, float]) -> None:
    """Draw a map of the whole lock, the part in view (left, top, width, height) outlined.

    Charged stones are dark, dissipated ones plain and seals amber; the sketch's
    units are stones, so it's drawn as small as the sketch is scaled. Stones side
    by side in a row with the same colour are drawn as one box (too small to see
    the gaps between them anyway), so it's a few hundred boxes, not thousands.
    Solved sectors are ringed in green. It's the map screen's, drawn only while
    that's open (:attr:`~arcadeshell.spec.GameSpec.overview`).
    """
    colours = sketch.colours
    sketch.box(-BORDER, -BORDER, game.width + 2 * BORDER, game.height + 2 * BORDER,
               line=colours.faint, fill=colours.border, radius=BORDER)  # fmt: skip
    dark = mix(colours.faint, colours.purple, GLOW)  # darker than on the face
    columns = range(game.size.columns)
    for row in range(game.size.rows):
        _draw_runs(sketch, row, columns, lambda cell: _map_colour(game, cell, colours, dark))
    if len(game.sectors) > 1:
        for sector in game.solved:
            sketch.box(*game.sectors.box(sector), line=colours.green)
    left, top, width, height = seen
    sketch.box(left, top, width, height, line=colours.primary)


def _map_colour(game: Lock, cell: Cell, colours: Palette, dark: str) -> str:
    """Return a stone's colour on the map, ``dark`` if it's still charged."""
    if game.revealed(cell):
        return solved_seal(colours)
    if cell in game.seals:
        return colours.amber
    if cell in game.dissipated:
        return colours.surface
    return dark


def traps_left(game: Lock) -> int:
    """Return the traps not yet sealed (the counter)."""
    return game.traps_left
