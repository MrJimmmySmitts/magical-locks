"""The Vault of the Ancients' special sectors drawn: guardians and runes (no toolkit).

Over the stones (:mod:`magicallocks.drawing.zones` draws them), each special
sector not yet solved is outlined, glowing, a guardian in red and a rune's sector in
violet, and named at its top while the name can be read: "Guardian", or the
rune's name (:data:`~magicallocks.runes.NAMES`), a timed one's with the seconds
its clock has left. A veiled stone dissipated, which shows no number, shows a
dot instead (at any size, unlike text), so it's never taken for a quiet one. A rune's sector in an
uncovered zone is marked before it's touched, so the player knows what's coming.
"""

from __future__ import annotations

from sketchkit.sketch import Sketch

from magicallocks.drawing.glow import glowing_frame
from magicallocks.runes import NAMES, Rule, veiled
from magicallocks.vault import ZONE, Vault
from magicallocks.vaultmap import SECTOR, Sector

LABEL = 1.3  # a sector's name, in stones tall
DOT = 0.3  # a veiled stone's dot, in stones a side
READABLE = 11.0  # the smallest a name is written, in points
INSET = 0.25  # a special sector's outline, in from its edges (in stones)
GLOW = 8.0  # its glow, in pixels wide


def draw_marks(
    sketch: Sketch, game: Vault, zones: list[tuple[int, int]], *, words: bool, dots: bool = True
) -> None:
    """Outline and name the special sectors in ``zones`` (not covered, not solved).

    ``dots``: a veiled sector's dissipated stones get their dots (as ``words`` has it).
    """
    colours = sketch.colours
    layout = game.hoard.layout
    label = sketch.points(LABEL)
    clocks = game.clocks.seconds_left(game.ticks)
    side = ZONE // SECTOR
    for zone in zones:
        if game.is_covered(zone):
            continue
        for across in range(zone[0] * side, (zone[0] + 1) * side):
            for down in range(zone[1] * side, (zone[1] + 1) * side):
                sector = (across, down)
                rule = layout.rules.get(sector)
                guardian = sector in layout.guardians
                if (rule is None and not guardian) or sector in game.solved:
                    continue
                left, top = across * SECTOR, down * SECTOR
                colour = colours.red if guardian else colours.purple
                glowing_frame(sketch, (left + INSET, top + INSET, SECTOR - 2 * INSET,
                                       SECTOR - 2 * INSET), colour, width=GLOW)  # fmt: skip
                if words and label >= READABLE:
                    name = "Guardian" if guardian else NAMES[rule] if rule else ""
                    if sector in clocks:
                        seconds = clocks[sector]
                        name = f"{name} · {seconds // 60}:{seconds % 60:02d}"
                    sketch.text(left + SECTOR / 2, top + LABEL, name, colour=colour,
                                points=label, bold=True)  # fmt: skip
                if rule is Rule.VEILED and words and dots:
                    _veiled_dots(sketch, game, sector)


def _veiled_dots(sketch: Sketch, game: Vault, sector: Sector) -> None:
    """Put a dot on each veiled stone dissipated in ``sector``."""
    edge = (1 - DOT) / 2
    for x, y in game.sectors.cells(sector):
        if (x, y) in game.dissipated and veiled((x, y)):
            sketch.box(x + edge, y + edge, DOT, DOT, fill=sketch.colours.purple)
