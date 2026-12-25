"""How Magical Locks' menus look: lit by arcane purple (a menukit :class:`Look`).

Behind every screen, clouds of deep purple light drift slowly and sparkles glitter
over them; the title glows, a sparkle twinkling either side of it; buttons and setting
rows are dark panels, the one picked out ringed in purple and glowing, sparkles on
two of its corners. That's the dark theme's: the light theme's menus are plain
(menukit's own look, in its deep purple). Only shapes and colours: no art. Sizes are
in the stage's units (1600 by 900). No toolkit.
"""

from __future__ import annotations

import math

from menukit import look as plain
from menukit.look import Look
from menukit.screen import Box, Stage
from sketchkit.sketch import Sketch

from magicallocks.drawing import glow
from magicallocks.drawing.glow import lit
from magicallocks.palette import alpha, arcane, sparkle

SPARKLES = 26  # glittering behind a menu
SPARKLE = 13.0  # a sparkle's reach, about, in the stage's units
CLOUDS = (  # the purple light behind: (across, down) as shares of the stage, and its size
    (0.18, 0.28, 520.0),
    (0.82, 0.62, 600.0),
    (0.5, 1.05, 760.0),
)
CLOUD_DRIFT = 40.0  # how far a cloud drifts, in the stage's units
CLOUD_SPEED = 0.12  # radians a second
CLOUD_PEAK = 0.4
CLOUD_STEPS = 14
TITLE_RINGS = ((2.5, 0.22), (6.0, 0.08))  # the title's glow: how far round, how strong
TITLE_HAZE = 0.42  # the haze behind the title, as a share of its height
TITLE_HAZE_PEAK = 0.3
TITLE_SPARKLE = 30.0  # the sparkles beside the title: their reach
PICKED_GLOW = 16.0  # how far a picked button's glow reaches past it
PICKED_SPARKLE = 18.0  # its sparkles, on two corners: their reach
TWINKLE = 1.3  # radians a second: how fast a picked button's sparkle twinkles


class ArcaneLook(Look):
    """Magical Locks' menus, lit by arcane purple (in the dark theme)."""

    def behind(self, sketch: Sketch, stage: Stage) -> None:
        """Draw the drifting purple clouds and the sparkles glittering over them."""
        if not lit(sketch):
            return
        colours = sketch.colours
        deep = arcane(colours)
        for i, (across, down, size) in enumerate(CLOUDS):
            turn = self.clock * CLOUD_SPEED + i * 2.1
            middle = (stage.width * across + CLOUD_DRIFT * math.cos(turn),
                      stage.height * down + CLOUD_DRIFT * math.sin(turn * 0.8))  # fmt: skip
            glow.halo(sketch, middle, size / 2, deep, peak=CLOUD_PEAK, steps=CLOUD_STEPS)
        glow.twinkles(
            sketch, (0.0, 0.0, stage.width, stage.height), count=SPARKLES, size=SPARKLE,
            clock=self.clock, colour=sparkle(colours), glow=deep,
        )  # fmt: skip

    def heading(self, sketch: Sketch, stage: Stage, title: str, subtitle: str, top: float) -> None:
        """Write ``title`` glowing in purple, a sparkle either side, and ``subtitle`` under it."""
        if not lit(sketch):
            super().heading(sketch, stage, title, subtitle, top)
            return
        colours = sketch.colours
        over, under = plain.set_heading(stage, title, subtitle, top)
        for line, y in over.lines:
            self._title(sketch, stage, line, over.size, y)
        if under is None:
            return
        for line, y in under.lines:
            sketch.text(stage.middle, y, line, colour=colours.muted,
                        points=sketch.points(under.size))  # fmt: skip

    def _title(self, sketch: Sketch, stage: Stage, title: str, size: float, top: float) -> None:
        """Write a line of a title, glowing, with a sparkle either side."""
        colours = sketch.colours
        deep = arcane(colours)
        points = sketch.points(size)
        wide = min(len(title) * size * plain.CHARACTER_WIDTH * 0.95, stage.width * 0.8)
        haze = size * TITLE_HAZE
        glow.aura(sketch, (stage.middle - wide / 2, top - haze, wide, 2 * haze), deep,
                  spread=size * 0.6, radius=haze, peak=TITLE_HAZE_PEAK, steps=12)  # fmt: skip
        for far, strength in TITLE_RINGS:  # (the glow: the title again, faint, all round it)
            for k in range(8):
                angle = math.pi * k / 4
                sketch.text(stage.middle + far * math.cos(angle), top + far * math.sin(angle),
                            title, colour=alpha(colours.primary, strength), points=points,
                            bold=True)  # fmt: skip
        sketch.text(stage.middle, top, title, colour=colours.primary, points=points, bold=True)
        for side, phase in ((-1, 0.0), (1, math.pi)):
            beat = 0.75 + 0.25 * math.sin(self.clock * TWINKLE + phase)
            glow.sparkle(sketch, (stage.middle + side * (wide / 2 + TITLE_SPARKLE * 1.6), top),
                         TITLE_SPARKLE * beat, sparkle(colours), glow=deep)  # fmt: skip

    def _panel(self, sketch: Sketch, box: Box, *, focused: bool, enabled: bool = True) -> None:
        """Draw a button's or row's panel: ringed in purple and glowing while it's picked."""
        colours = sketch.colours
        area = (box.x, box.y, box.width, box.height)
        if focused and enabled:
            glow.aura(sketch, area, arcane(colours), spread=PICKED_GLOW, radius=plain.CORNER,
                      peak=0.55)  # fmt: skip
            sketch.box(*area, line=colours.primary, fill=colours.primary_soft,
                       radius=plain.CORNER)  # fmt: skip
            inset = box.height * 0.18
            corners = ((box.x + box.width - inset, box.y), (box.x + inset, box.y + box.height))
            for i, corner in enumerate(corners):
                beat = 0.6 + 0.4 * math.sin(self.clock * TWINKLE + i * math.pi)
                glow.sparkle(sketch, corner, PICKED_SPARKLE * beat, sparkle(colours),
                             glow=arcane(colours))  # fmt: skip
        else:
            sketch.box(*area, line=colours.border if enabled else colours.field,
                       fill=colours.surface, radius=plain.CORNER)  # fmt: skip

    def button(
        self, sketch: Sketch, box: Box, label: str, *, focused: bool = False, enabled: bool = True
    ) -> None:
        """Draw a button as a dark panel: glowing purple while it's picked out."""
        if not lit(sketch):
            super().button(sketch, box, label, focused=focused, enabled=enabled)
            return
        colours = sketch.colours
        self._panel(sketch, box, focused=focused, enabled=enabled)
        if focused and enabled:
            words = colours.primary_hover
        else:
            words = colours.text if enabled else colours.faint
        sketch.text(box.x + box.width / 2, box.centre_y, label, colour=words,
                    points=sketch.points(plain.LABEL), bold=focused)  # fmt: skip

    def row(
        self, sketch: Sketch, box: Box, label: str, value: str, *, focused: bool = False
    ) -> None:
        """Draw a setting's row as a dark panel, its label left and its value right."""
        if not lit(sketch):
            super().row(sketch, box, label, value, focused=focused)
            return
        colours = sketch.colours
        self._panel(sketch, box, focused=focused)
        points = sketch.points(plain.LABEL * 0.9)
        sketch.text(
            box.x + box.width * 0.28, box.centre_y, label, colour=colours.text, points=points
        )
        sketch.text(box.x + box.width * 0.74, box.centre_y, value,
                    colour=colours.primary_hover if focused else colours.muted,
                    points=points, bold=focused)  # fmt: skip
