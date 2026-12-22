"""The Vault of the Ancients drawn: a lock's stones, walled into zones (no toolkit).

The stones are drawn as any lock's (:func:`magicallocks.drawing.lock.draw`); over
them go the zones' walls, a band of the rim's tarnished gold (so a zone reads as
a chamber of its own, which its numbers are), a cleared zone ringed in gold, and
each zone still covered as a slab over its stones, named so while it can be read (a
sealed one, waiting for its key, tinted violet), and a zone with a ward raised ringed
in the primary colour, glowing. The guardians and runes are marked over the stones
(:mod:`magicallocks.drawing.marks`).
The map (:func:`overview`) shows the same, small, drawn by sector rather than by
stone (a stone is under a pixel there): a zone not yet played or cleared is one
box, and a zone in play a box for each sector, lighter as more of it is opened.
"""

from __future__ import annotations

from sketchkit.palette import mix
from sketchkit.sketch import Sketch

from magicallocks.drawing import lock as plain
from magicallocks.drawing import run
from magicallocks.drawing.glow import glowing_frame
from magicallocks.drawing.marks import draw_marks
from magicallocks.hourglass import Run
from magicallocks.lock import Lock
from magicallocks.vault import ZONE, ZONES, Vault, Zone

WALL = 0.3  # a wall's width, in stones
COVER = 0.5  # how much of the screen's colour goes into a covered zone's slab
SLAB_GOLD = 0.3  # how much of the walls' gold goes into it (the rest dark stone)
COVERED = "Covered · clear a zone beside it"
SEALED = "Sealed · its key is hidden in the vault"
SEALED_TINT = 0.35  # how much violet goes into a sealed zone's slab
WARD_INSET = 2.0  # a raised ward's ring, in from the zone's walls (in walls)
COVERED_TEXT = 1.6  # its height, in stones
READABLE = 11.0  # the smallest it's written, in points
MAP_WALL = 1.0  # a wall on the map, in stones
WARD_GLOW = 10.0  # a raised ward's glowing ring, in pixels wide


def draw(sketch: Sketch, game: Lock) -> None:
    """Draw ``game``: a vault walled into zones, a run, or any other lock (or its mistake)."""
    if isinstance(game, Run):
        run.draw(sketch, game)
        return
    game = game.mistake or game  # (a trap just went off: the lock as it left it)
    plain.draw(sketch, game)
    if isinstance(game, Vault):
        _draw_zones(sketch, game, WALL, words=True)


def distant(sketch: Sketch, game: Lock) -> None:
    """Draw ``game`` zoomed out too far to touch: its stones plain, its zones and names as ever."""
    if isinstance(game, Run):
        run.distant(sketch, game)
        return
    game = game.mistake or game
    plain.draw_distant(sketch, game)
    if isinstance(game, Vault):
        _draw_zones(sketch, game, WALL, words=True, dots=False)


def overview(sketch: Sketch, game: Lock, seen: tuple[float, float, float, float]) -> None:
    """Draw the map of ``game``; a vault's by sector, with its zones on it."""
    if isinstance(game, Run):
        run.overview(sketch, game, seen)
        return
    if not isinstance(game, Vault):
        plain.overview(sketch, game, seen)
        return
    _map_sectors(sketch, game)
    _draw_zones(sketch, game, MAP_WALL, words=False)
    glowing_frame(sketch, seen, sketch.colours.primary, width=plain.SOLVED_GLOW)  # (over walls)


def _map_sectors(sketch: Sketch, game: Vault) -> None:
    """Draw the vault's ground on the map: a box a zone, or a sector in a zone in play."""
    colours = sketch.colours
    side, border = ZONE * ZONES, plain.BORDER
    sketch.box(-border, -border, side + 2 * border, side + 2 * border,
               line=colours.faint, fill=colours.border, radius=border)  # fmt: skip
    dark = mix(colours.faint, colours.purple, plain.GLOW)  # (as a lock's map has it)
    for zone, state in game.zones.items():
        left, top = zone[0] * ZONE, zone[1] * ZONE
        if game.is_covered(zone):
            continue  # (its slab goes over it)
        if state.cleared or state.to_deal:
            sketch.box(left, top, ZONE, ZONE, fill=colours.surface if state.cleared else dark)
            continue
        for sector in game.zone_sectors(zone):
            cells = list(game.sectors.cells(sector))
            opened = sum(cell in game.dissipated for cell in cells) / len(cells)
            solved = sector in game.solved
            fill = colours.surface if solved else mix(dark, colours.surface, opened)
            sketch.box(*game.sectors.box(sector), fill=fill,
                       line=colours.green if solved else None)  # fmt: skip


def _draw_zones(
    sketch: Sketch, game: Vault, wall: float, *, words: bool, dots: bool = True
) -> None:
    """Draw the covered zones' slabs, the cleared zones' rings, then the walls over them.

    ``words``: the zones' and special sectors' names, while they can be read; ``dots``:
    the dot on each veiled stone dissipated (a stone's detail, left out far off).
    """
    colours = sketch.colours
    fill, line = plain.rim_colours(colours)
    slab = mix(mix(colours.raised, fill, SLAB_GOLD), colours.bg, COVER)
    points = sketch.points(COVERED_TEXT)
    in_sight = _zones_in_sight(sketch)
    for zone in in_sight:
        left, top = zone[0] * ZONE, zone[1] * ZONE
        if game.is_covered(zone):
            sealed = game.hoard.sealed(zone)
            tint = mix(slab, colours.purple, SEALED_TINT) if sealed else slab
            sketch.box(left, top, ZONE, ZONE, fill=tint)
            if words and points >= READABLE:
                sketch.text(left + ZONE / 2, top + ZONE / 2, SEALED if sealed else COVERED,
                            colour=colours.muted, points=points, bold=True)  # fmt: skip
            continue
        if zone in game.hoard.warded:
            inset = WARD_INSET * wall
            ring = (left + inset, top + inset, ZONE - 2 * inset, ZONE - 2 * inset)
            glowing_frame(sketch, ring, colours.primary, width=WARD_GLOW)
        if game.zones[zone].cleared:
            inset = wall
            sketch.box(left + inset, top + inset, ZONE - 2 * inset, ZONE - 2 * inset,
                       line=colours.amber)  # fmt: skip
    draw_marks(sketch, game, in_sight, words=words, dots=words and dots)
    _draw_walls(sketch, in_sight, wall, line)


def _draw_walls(sketch: Sketch, zones: list[Zone], wall: float, colour: str) -> None:
    """Draw the walls between ``zones`` (those in sight), as long as they reach.

    Boxes, so a wall is as thick as the stones are big; each runs only along the
    zones in sight, not the whole vault (most of which is out of sight).
    """
    if not zones:
        return
    across = [zone[0] for zone in zones]
    down = [zone[1] for zone in zones]
    left, right = min(across) * ZONE, (max(across) + 1) * ZONE
    top, bottom = min(down) * ZONE, (max(down) + 1) * ZONE
    for at in range(max(left, ZONE), min(right, ZONE * (ZONES - 1)) + 1, ZONE):
        sketch.box(at - wall / 2, top, wall, bottom - top, fill=colour)
    for at in range(max(top, ZONE), min(bottom, ZONE * (ZONES - 1)) + 1, ZONE):
        sketch.box(left, at - wall / 2, right - left, wall, fill=colour)


def _zones_in_sight(sketch: Sketch) -> list[Zone]:
    """Return the zones in sight (all of them, if the sketch can't say)."""
    seen = sketch.seen()
    if seen is None:
        return [(across, down) for down in range(ZONES) for across in range(ZONES)]
    left, top, right, bottom = seen
    across = range(max(int(left // ZONE), 0), min(int(right // ZONE) + 1, ZONES))
    down = range(max(int(top // ZONE), 0), min(int(bottom // ZONE) + 1, ZONES))
    return [(x, y) for y in down for x in across]
