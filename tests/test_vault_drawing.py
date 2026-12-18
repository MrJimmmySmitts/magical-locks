"""The Vault of the Ancients drawn: walls between zones, covered zones, cleared ones ringed."""

from __future__ import annotations

import unittest

from test_drawing import Recorder

from magicallocks.drawing.lock import rim_colours
from magicallocks.drawing.zones import COVERED, READABLE, draw, overview
from magicallocks.palette import LIGHT
from magicallocks.spec import SPEC
from magicallocks.vault import START, ZONE, ZONES, Vault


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
        self.assertIs(SPEC.overview, overview)
        sketch = middle_in_sight()
        SPEC.draw(sketch, Vault(1))  # type: ignore[arg-type]
        _fill, wall = rim_colours(LIGHT)
        walls = [args for args, fill in zip(sketch.named("box"), sketch.fills("box"),
                                            strict=True) if fill == wall]  # fmt: skip
        self.assertEqual(len(walls), 2 * (ZONES - 1), "a wall down and across between zones")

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


if __name__ == "__main__":
    unittest.main()
