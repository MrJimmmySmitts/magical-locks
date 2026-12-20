"""The arcane purple restyle: the glow and sparkles, the game's own colours, the menus' look."""

from __future__ import annotations

import dataclasses
import tempfile
import unittest
from pathlib import Path
from typing import Any

from menukit.screen import Box, Stage
from test_drawing import Recorder, padlock
from test_title import Window

from magicallocks.drawing import glow
from magicallocks.drawing.dress import dressed
from magicallocks.drawing.guided import draw
from magicallocks.drawing.menus import ArcaneLook
from magicallocks.keeper import Keeper
from magicallocks.lock import Lock
from magicallocks.palette import ARCANE, DARK, LIGHT, alpha, arcane, lightness, ours
from magicallocks.save import NAME
from magicallocks.spec import SPEC
from magicallocks.title import title

AREA = (2.0, 3.0, 4.0, 5.0)


def faint(marks: list[tuple[str, tuple[Any, ...], dict[str, Any]]]) -> set[str]:
    """Return the see-through colours ``marks`` were drawn in."""
    return {
        value
        for _kind, _args, kwargs in marks
        for value in (kwargs.get("fill"), kwargs.get("line"), kwargs.get("colour"))
        if isinstance(value, str) and len(value) == 9
    }


class PaletteTests(unittest.TestCase):
    def test_the_dark_theme_is_a_purple_black_world_lit_deep_purple(self) -> None:
        self.assertEqual(DARK.bg, "#0A0614")
        self.assertEqual(DARK.primary, "#A974FF")
        self.assertEqual(arcane(DARK), "#7B2FF7")
        self.assertEqual(LIGHT.primary, "#5418C2", "the light theme: the deeper purple only")
        self.assertEqual(LIGHT.bg, "#EEF1F7")

    def test_alpha_makes_a_colour_see_through(self) -> None:
        self.assertEqual(alpha("#7B2FF7", 0.5), "#807B2FF7")
        self.assertEqual(alpha("#7B2FF7", 2.0), "#FF7B2FF7", "never more than whole")
        self.assertEqual(alpha("#7B2FF7", -1.0), "#007B2FF7")

    def test_lightness_runs_from_black_to_white(self) -> None:
        self.assertEqual(lightness("#000000"), 0.0)
        self.assertAlmostEqual(lightness("#FFFFFF"), 1.0)

    def test_another_apps_colours_take_the_games_theme_as_dark_or_light(self) -> None:
        self.assertIs(ours(DARK), DARK)
        self.assertIs(ours(LIGHT), LIGHT)
        midnight = dataclasses.replace(DARK, name="midnight", bg="#0E1726")
        parchment = dataclasses.replace(LIGHT, name="parchment", bg="#F4EBD8")
        self.assertIs(ours(midnight), DARK)
        self.assertIs(ours(parchment), LIGHT)
        self.assertEqual(arcane(midnight), ARCANE["dark"], "a theme of no name: the dark's")


class GlowTests(unittest.TestCase):
    def test_a_glow_is_layers_fading_out_from_the_box(self) -> None:
        sketch = Recorder(DARK)
        glow.aura(sketch, AREA, "#7B2FF7", spread=1.0, steps=4)  # type: ignore[arg-type]
        widths = [args[2] for _kind, args, _ in sketch.glows]
        self.assertEqual(len(widths), 4)
        self.assertEqual(widths, sorted(widths, reverse=True), "outermost first")
        self.assertEqual(widths[0], 4.0 + 2.0, "out to the spread")
        self.assertEqual(sketch.marks, [], "nothing solid")

    def test_its_layers_stacked_make_its_peak(self) -> None:
        each = glow.layer(0.35, 8)
        self.assertAlmostEqual(1 - (1 - each) ** 8, 0.35)

    def test_the_light_theme_never_glows(self) -> None:
        sketch = Recorder(LIGHT)
        glow.aura(sketch, AREA, "#7B2FF7", spread=1.0)  # type: ignore[arg-type]
        glow.halo(sketch, (1.0, 1.0), 2.0, "#7B2FF7")  # type: ignore[arg-type]
        glow.glowing_frame(sketch, AREA, LIGHT.green, width=6.0)  # type: ignore[arg-type]
        self.assertEqual(sketch.glows, [])
        self.assertEqual(sketch.named("box"), [AREA], "the frame, a plain outline")

    def test_a_glowing_frame_is_lines_round_an_outline(self) -> None:
        sketch = Recorder(DARK)
        glow.glowing_frame(sketch, AREA, DARK.green, width=6.0)  # type: ignore[arg-type]
        self.assertEqual(len(sketch.glows), 4 * glow.FRAME_STEPS, "four sides, each layer")
        self.assertEqual(sketch.marks, [("box", AREA, {"line": DARK.green})])

    def test_a_sparkle_is_an_upright_four_pointed_star(self) -> None:
        points = glow.star((0.0, 0.0), 10.0)
        self.assertEqual(len(points), 8)
        self.assertAlmostEqual(points[0].y, -10.0, msg="its top point first, reaching up")
        self.assertAlmostEqual(points[0].x, 0.0)
        self.assertAlmostEqual(points[2].x, 10.0 * glow.WIDE, msg="its sides shorter")

    def test_twinkles_are_the_same_each_frame_and_move_with_the_clock(self) -> None:
        def shapes(clock: float) -> list[Any]:
            sketch = Recorder(DARK)
            glow.twinkles(sketch, (0.0, 0.0, 100.0, 100.0), count=20, size=5.0,  # type: ignore[arg-type]
                          clock=clock, colour="#FFFFFF", glow="#7B2FF7")  # fmt: skip
            return sketch.named("shape")

        self.assertEqual(shapes(1.0), shapes(1.0))
        self.assertNotEqual(shapes(1.0), shapes(1.7))
        self.assertTrue(shapes(1.0), "some are lit")
        self.assertLess(len(shapes(1.0)), 20, "and some are between twinkles")


class LockGlowTests(unittest.TestCase):
    def test_in_the_dark_the_lock_glows_purple_past_its_rim(self) -> None:
        sketch = Recorder(DARK)
        draw(sketch, Lock(1))  # type: ignore[arg-type]
        self.assertIn(alpha(arcane(DARK), glow.layer(0.5, glow.STEPS)), faint(sketch.glows))
        self.assertEqual(len(sketch.named("box")), 1 + 81, "the rim and stones as ever")

    def test_a_trap_that_went_off_glows_red(self) -> None:
        game = padlock()
        game.dissipate((8, 4))
        game.dissipate((0, 0))
        sketch = Recorder(DARK)
        draw(sketch, game.mistake or game)  # type: ignore[arg-type]
        self.assertTrue(any(colour.endswith(DARK.red[1:]) for colour in faint(sketch.glows)))

    def test_in_the_light_nothing_glows(self) -> None:
        sketch = Recorder(LIGHT)
        draw(sketch, Lock(1))  # type: ignore[arg-type]
        self.assertEqual(sketch.glows, [])

    def test_the_spec_draws_in_the_games_colours_in_another_app_and_puts_its_back(self) -> None:
        midnight = dataclasses.replace(DARK, name="midnight", bg="#0E1726", amber="#E8B04B")
        sketch = Recorder(midnight)
        SPEC.draw(sketch, Lock(1))  # type: ignore[arg-type]
        self.assertIs(sketch.colours, midnight)
        self.assertTrue(sketch.glows, "lit, as the game's dark theme")
        self.assertEqual(sketch.marks[0][2]["line"], DARK.amber, "the rim in the game's own gold")

    def test_dressed_keeps_what_it_wraps(self) -> None:
        def drawing(sketch: Any, game: Any) -> None:
            """Draw."""
            raise RuntimeError(sketch.colours.name)

        wrapped = dressed(drawing)
        self.assertEqual(wrapped.__doc__, "Draw.")
        sketch = Recorder(dataclasses.replace(LIGHT, name="parchment"))
        with self.assertRaisesRegex(RuntimeError, "light"):
            wrapped(sketch, None)  # type: ignore[arg-type]
        self.assertEqual(sketch.colours.name, "parchment", "put back even when it fails")


class MenuLookTests(unittest.TestCase):
    def menu(self, colours: Any, clock: float = 1.0) -> Recorder:
        look = ArcaneLook()
        look.clock = clock
        sketch = Recorder(colours)
        stage = Stage()
        look.behind(sketch, stage)  # type: ignore[arg-type]
        look.heading(sketch, stage, "Magical Locks", "Arcanist", 150.0)  # type: ignore[arg-type]
        look.button(sketch, Box(560, 300, 480, 62), "Play", focused=True)  # type: ignore[arg-type]
        look.button(sketch, Box(560, 380, 480, 62), "Quit")  # type: ignore[arg-type]
        look.row(sketch, Box(560, 460, 480, 62), "Theme", "Dark", focused=True)  # type: ignore[arg-type]
        return sketch

    def test_the_dark_menus_glow_and_sparkle(self) -> None:
        sketch = self.menu(DARK)
        self.assertTrue(sketch.glows)
        self.assertTrue(sketch.named("shape"), "sparkles")
        self.assertEqual(sketch.words().count("Magical Locks"), 1, "the title, once, solid")
        self.assertIn(DARK.primary, [kwargs.get("line") for _k, _a, kwargs in sketch.marks],
                      "the picked button ringed in purple")  # fmt: skip

    def test_they_move_with_the_clock(self) -> None:
        self.assertNotEqual(self.menu(DARK, 1.0).glows, self.menu(DARK, 2.5).glows)

    def test_the_light_menus_are_plain(self) -> None:
        sketch = self.menu(LIGHT)
        self.assertEqual(sketch.glows, [])
        self.assertEqual(sketch.named("shape"), [], "no sparkles")
        self.assertEqual(sketch.words(), ["Magical Locks", "Arcanist", "Play", "Quit", "Theme",
                                          "Dark"])  # fmt: skip

    def test_the_title_menu_has_the_arcane_look(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            keeper = Keeper(Path(folder) / NAME, DARK, lambda _words: None)
            flow = title(keeper, Window().frame())
        self.assertIsInstance(flow.look, ArcaneLook)


if __name__ == "__main__":
    unittest.main()
