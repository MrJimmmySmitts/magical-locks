"""The Vault of the Ancients drawn: walls between zones, covered zones, cleared ones ringed."""

from __future__ import annotations

import unittest

from test_drawing import Recorder

from magicallocks.drawing.lock import rim_colours
from magicallocks.drawing.zones import COVERED, READABLE, draw, overview
from magicallocks.palette import LIGHT
from magicallocks.spec import SPEC
from magicallocks.vault import START, ZONE, ZONES, Vault
from magicallocks.vaultmap import SECTOR, SIDE


def middle_in_sight(points: float = 20.0) -> Recorder:
    """Return a sketch that sees the middle zone and a little round it."""
    left, top = START[0] * ZONE, START[1] * ZONE
    return Recorder(seen=(left - 2, top - 2, left + ZONE + 2, top + ZONE + 2), points=points)


def ringed(sketch: Recorder) -> int:
    """Return how many boxes the sketch outlined in gold."""
    return sum(1 for kind, _args, kwargs in sketch.marks
               if kind == "box" and kwargs.get("line") == LIGHT.amber)  # fmt: skip


class VaultDrawingTests(unittest.TestCase):
    def test_the_spec_draws_and_maps_a_vault_walled_into_zones(self) -> None:
        self.assertIs(getattr(SPEC.overview, "__wrapped__", None), overview, "in its own colours")
        sketch = middle_in_sight()
        SPEC.draw(sketch, Vault(1))  # type: ignore[arg-type]
        _fill, wall = rim_colours(LIGHT)
        walls = [args for args, fill in zip(sketch.named("box"), sketch.fills("box"),
                                            strict=True) if fill == wall]  # fmt: skip
        self.assertEqual(len(walls), 2 * 4, "the walls round and between the zones in sight")
        whole = Recorder(points=20.0)  # (no telling what's in sight: all of it)
        SPEC.draw(whole, Vault(1))  # type: ignore[arg-type]
        walls = [args for args, fill in zip(whole.named("box"), whole.fills("box"),
                                            strict=True) if fill == wall]  # fmt: skip
        self.assertEqual(len(walls), 2 * (ZONES - 1), "a wall down and across between zones")

    def test_the_walls_and_sector_lines_reach_only_along_what_is_in_sight(self) -> None:
        sketch = middle_in_sight()
        SPEC.draw(sketch, Vault(1))  # type: ignore[arg-type]
        _fill, wall = rim_colours(LIGHT)
        left, top = (START[0] - 1) * ZONE, (START[1] - 1) * ZONE  # (the zones in sight)
        right, bottom = (START[0] + 2) * ZONE, (START[1] + 2) * ZONE
        boxes = zip(sketch.named("box"), sketch.fills("box"), strict=True)
        for x, y, width, height in (args for args, fill in boxes if fill == wall):
            self.assertTrue(left - 1 <= x and x + width <= right + 1, "along those in sight")
            self.assertTrue(top - 1 <= y and y + height <= bottom + 1)
        seen_left, seen_top = START[0] * ZONE - 2, START[1] * ZONE - 2
        seen_right, seen_bottom = seen_left + ZONE + 4, seen_top + ZONE + 4
        lines = sketch.named("line")
        self.assertTrue(lines, "the sectors in sight are lined")
        for a, b in lines:
            self.assertTrue(seen_left <= min(a.x, b.x) and max(a.x, b.x) <= seen_right)
            self.assertTrue(seen_top <= min(a.y, b.y) and max(a.y, b.y) <= seen_bottom)

    def test_too_far_out_to_touch_a_vault_keeps_its_walls_and_names(self) -> None:
        near, far = middle_in_sight(), middle_in_sight()
        vault = Vault(1)
        SPEC.draw(near, vault)  # type: ignore[arg-type]
        SPEC.drawing(too_far=True)(far, vault)  # type: ignore[arg-type]
        _fill, wall = rim_colours(LIGHT)
        self.assertEqual(far.fills("box").count(wall), near.fills("box").count(wall))
        self.assertEqual(far.words().count(COVERED), 8, "the zones round it still say so")

    def test_the_zones_round_the_middle_are_covered_and_say_so_while_readable(self) -> None:
        sketch = middle_in_sight()
        draw(sketch, Vault(1))  # type: ignore[arg-type]
        self.assertEqual(sketch.words().count(COVERED), 8, "the eight round it, in sight")
        small = middle_in_sight(points=READABLE - 1)
        draw(small, Vault(1))  # type: ignore[arg-type]
        self.assertNotIn(COVERED, small.words(), "too small to read: not written")

    def test_a_cleared_zone_is_ringed_and_uncovers_its_neighbours(self) -> None:
        vault = Vault(1)
        vault.zones[START].cleared = True
        vault.uncovered |= {(START[0] + 1, START[1])}
        sketch = middle_in_sight()
        draw(sketch, vault)  # type: ignore[arg-type]
        self.assertEqual(sketch.words().count(COVERED), 7)
        before = middle_in_sight()
        draw(before, Vault(1))  # type: ignore[arg-type]
        self.assertEqual(ringed(sketch) - ringed(before), 1, "a ring in gold (as the rim is)")

    def test_the_map_shows_every_zone_and_never_writes_on_them(self) -> None:
        sketch = Recorder(points=20.0)
        overview(sketch, Vault(1), (0.0, 0.0, 40.0, 30.0))  # type: ignore[arg-type]
        self.assertNotIn(COVERED, sketch.words())
        self.assertEqual(sketch.named("box")[-1], (0.0, 0.0, 40.0, 30.0), "the view, on top")

    def test_the_map_is_drawn_by_sector_not_stone_so_it_stays_small(self) -> None:
        # (A stone is under a pixel on the map: drawn stone by stone, a vault deep into
        # play was tens of thousands of shapes, too many for the phone to send.)
        vault = Vault(1)
        cell = (START[0] * ZONE + 31, START[1] * ZONE + 31)
        vault.pointed(*cell, alt=False)
        sketch = Recorder(points=20.0)
        overview(sketch, vault, (0.0, 0.0, 40.0, 30.0))  # type: ignore[arg-type]
        self.assertLess(len(sketch.named("box")), 400, "a few hundred boxes, not thousands")
        played = [args for args in sketch.named("box")
                  if args[2:] == (SECTOR, SECTOR)]  # fmt: skip
        self.assertEqual(len(played), SIDE * SIDE, "the zone in play, sector by sector")
        for zone in vault.zones:
            vault.zones[zone].cleared = True
        cleared = Recorder(points=20.0)
        overview(cleared, vault, (0.0, 0.0, 40.0, 30.0))  # type: ignore[arg-type]
        self.assertLess(len(cleared.named("box")), 400, "a cleared zone is one box")


if __name__ == "__main__":
    unittest.main()
