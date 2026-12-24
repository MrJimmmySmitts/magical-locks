"""The Shards button and the jewellery box it opens, on the desktop and the phone."""

from __future__ import annotations

import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from arcadekit.core import Phase
from sketchkit.sketch import XY
from test_hourglass import clear

from magicallocks.drawing import jewels
from magicallocks.glasskeep import GlassKeeper, SavedGlass
from magicallocks.hourglass import START_SECONDS, Run
from magicallocks.jewelbox import JewelBox
from magicallocks.keeper import Keeper
from magicallocks.palette import DARK, LIGHT
from magicallocks.pouring import POUR_SECONDS, SHINE_SECONDS, Pouring
from magicallocks.save import NAME, Save, store
from magicallocks.unlocks import COSTS

RUN = "hourglass.standard"


def saved(folder: Path) -> Path:
    """Return the path of a save with 12 shards and The Hourglass picked last."""
    store(folder / NAME, Save(size=RUN, taught=True, shards=12))
    return folder / NAME


class DesktopTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:  # the desktop is optional
            self.skipTest("PySide6 isn't installed")
        from arcadeshell.qt.app import GameWindow

        from magicallocks.desktop.glassbar import GlassButton
        from magicallocks.desktop.main import DESKTOP

        self.app = QApplication.instance() or QApplication([])
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.window = GameWindow(DESKTOP, saved(Path(folder.name)), seed=1)
        self.addCleanup(self.window.close)
        self.window.show()
        self.window.play()  # (from the title menu)
        self.app.processEvents()
        host = self.window.host
        assert isinstance(host, Keeper)
        assert isinstance(host.unlocks, GlassButton)
        self.bar = host.unlocks
        self.view = self.window.page.view

    def run_in_play(self) -> Run:
        assert isinstance(self.view.game, Run)
        return self.view.game

    def test_it_shows_the_shards_and_only_for_a_run(self) -> None:
        self.assertFalse(self.bar.button.isHidden())
        self.assertEqual(self.bar.button.text(), "Shards · 12")
        clear(self.run_in_play())
        self.view.set_paused(False)
        self.view.tick(0.02)
        self.assertEqual(self.bar.button.text(), "Shards · 13")
        self.window.page.pick("trinket.standard")
        self.assertTrue(self.bar.button.isHidden())

    def test_a_crystal_filled_before_the_run_begins_counts_at_once(self) -> None:
        dialog = self.bar.make()
        self.assertEqual(dialog.shards.text(), "You have 12 shards")
        self.assertEqual(dialog.fill.text(), "Fill it · 5")
        dialog.one.click()
        self.assertIn("1 of 5 shards in this crystal", dialog.words.text())
        dialog.fill.click()
        self.assertEqual(dialog.title.text(), "Longer glass · 1 of 3")
        self.assertEqual(dialog.fill.text(), "Add all · 7")
        self.bar.closed(dialog)
        self.assertEqual(self.run_in_play().seconds_left, START_SECONDS + 10)
        self.assertEqual(self.bar.button.text(), "Shards · 7")

    def test_a_click_picks_the_crystals_it_is_on(self) -> None:
        from PySide6.QtCore import QPoint, Qt
        from PySide6.QtTest import QTest

        dialog = self.bar.make()
        dialog.show()
        for place in jewels.CRYSTALS:
            box = jewels.BOX.box_of(place.key, jewels.WHOLE)
            x, y = dialog.view.fit().to_screen(box.x + 5, box.y + 5)
            QTest.mouseClick(dialog.view, Qt.MouseButton.LeftButton, pos=QPoint(int(x), int(y)))
            self.assertEqual(dialog.box.picked.key, place.key)
        dialog.pour(5)
        self.assertFalse(dialog.box.pouring.still)
        QTest.qWait(200)
        self.assertFalse(dialog.view.grab().isNull(), "drawn as it pours")
        QTest.qWait(1500)
        self.assertTrue(dialog.box.pouring.still, "and it stops")
        dialog.close()

    def test_opened_in_a_run_it_pauses_it_and_leaves_it_be(self) -> None:
        run = self.run_in_play()
        clear(run)
        self.view.set_paused(False)
        dialog = self.bar.make()
        self.assertTrue(self.view.paused)
        dialog.fill.click()
        self.bar.closed(dialog)
        self.assertIs(self.view.game, run)


class PhoneTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            import flet as ft
        except ImportError:  # the phone is optional
            self.skipTest("Flet isn't installed")
        from magicallocks.phone.app import build
        from magicallocks.phone.glassbar import GlassButton

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.page = mock.MagicMock()
        self.page.platform_brightness = ft.Brightness.DARK
        self.phone = build(self.page, saved(Path(folder.name)), seed=1)
        self.screen: Any = self.phone.play()  # (from the title menu)
        self.keeper = self.phone.host.host
        assert isinstance(self.keeper, Keeper)
        assert isinstance(self.keeper.unlocks, GlassButton)
        self.bar = self.keeper.unlocks

    def test_it_shows_the_shards_and_only_for_the_hourglass(self) -> None:
        self.assertTrue(self.bar.button.visible)
        self.assertEqual(self.bar.button.content, "Shards · 12")
        self.phone.host.remember_variant(self.screen.spec, "trinket.standard")
        self.assertFalse(self.bar.button.visible)

    def test_it_is_a_real_button_as_pause_is(self) -> None:
        keeper: Any = self.keeper
        for button in (self.bar.button, keeper.bar.charms, keeper.bar.abandon):
            self.assertIs(type(button), type(self.screen.pause_button))

    def test_a_run_has_no_difficulty_list_even_picked_from_hardcore(self) -> None:
        keeper: Any = self.keeper
        for variant in (RUN, "hourglass"):  # (Hardcore's key is nothing)
            keeper.save.size = variant
            screen: Any = self.phone.play()
            self.assertIsInstance(screen.play.game, Run)
            self.assertFalse(screen.modes.control.visible, variant)

    def opened(self) -> Any:
        """Open the box; return what's in the pop-up."""
        view = self.bar.open()
        assert view is not None
        return view

    def test_a_crystal_filled_before_the_run_begins_counts_at_once(self) -> None:
        view = self.opened()
        self.page.show_dialog.assert_called_once()
        view.one.on_click(None)
        view.fill.on_click(None)
        self.assertEqual(view.title.value, "Longer glass · 1 of 3")
        self.assertEqual(view.shards.value, "You have 7 shards")
        self.bar.closed()
        self.assertEqual(self.bar.button.content, "Shards · 7")
        self.assertEqual(self.screen.play.game.seconds_left, START_SECONDS + 10)

    def test_the_shards_are_seen_pouring_and_then_it_rests(self) -> None:
        view = self.opened()
        self.page.run_task.reset_mock()
        view.pour(1)
        view.pour(4)
        self.page.run_task.assert_called_once_with(view.flow)
        before = view.canvas.shapes
        asyncio.run(view.flow())
        self.assertIsNot(view.canvas.shapes, before)
        self.assertTrue(view.box.pouring.still)
        self.bar.closed()
        self.bar.moves = lambda: False
        view = self.opened()
        view.pour(5)
        self.assertTrue(view.box.pouring.still, "with animations down")

    def test_a_tap_picks_the_crystals_it_is_on(self) -> None:
        view = self.opened()
        shapes = view.canvas.shapes
        for place in jewels.CRYSTALS:
            box = jewels.BOX.box_of(place.key, jewels.WHOLE)
            view.tap(*view.fit.to_screen(box.x + 5, box.y + 5))
            self.assertEqual(view.box.picked.key, place.key)
        self.assertIsNot(view.canvas.shapes, shapes, "it's ringed")
        view.tap(1.0, 1.0)
        self.assertEqual(view.box.picked.key, "card", "the lid picks nothing")
        view.pour(12)
        self.assertTrue(view.one.disabled and view.fill.disabled)

    def test_opened_in_a_run_it_pauses_it_and_leaves_it_be(self) -> None:
        run = self.screen.play.game
        clear(run)
        self.assertIs(run.phase, Phase.PLAYING)
        view = self.opened()
        self.assertTrue(self.screen.play.paused)
        view.pour(5)
        self.bar.closed()
        self.assertIs(self.screen.play.game, run)

    def test_a_run_over_shows_its_shards(self) -> None:
        run = self.screen.play.game
        clear(run)
        run.end()
        self.phone.host.finished(self.screen.spec, run, RUN)
        self.assertEqual(self.bar.button.content, "Shards · 13")


class PouringTests(unittest.TestCase):
    def test_the_level_rises_to_what_was_poured_and_shines_as_it_fills(self) -> None:
        pouring = Pouring({"longer": 2})
        self.assertTrue(pouring.still)
        pouring.to("longer", 5)
        self.assertEqual(pouring.crystals("longer")[0].shards, 2, "from where it was")
        levels = []
        while pouring.falling("longer") or pouring.crystals("longer")[0].shards < 5:
            pouring.tick(0.05)
            levels.append(pouring.crystals("longer")[0].shards)
        self.assertEqual(levels, sorted(levels))
        self.assertGreater(len(set(levels)), 5)
        self.assertEqual(pouring.shine("longer", 0), 0.0)
        pouring.tick(SHINE_SECONDS)
        self.assertTrue(pouring.still)

    def test_more_poured_meanwhile_carries_on_from_the_level_showing(self) -> None:
        pouring = Pouring({})
        pouring.to("card", 30)
        pouring.tick(POUR_SECONDS / 2)
        showing = pouring.crystals("card")[0].shards
        pouring.to("card", 40)
        self.assertEqual(pouring.crystals("card")[0].shards, showing)
        pouring.tick(POUR_SECONDS)
        self.assertEqual(pouring.crystals("card")[0].shards, 40)
        self.assertTrue(pouring.still, "not full, so no shine")

    def test_with_animations_down_it_is_there_at_once(self) -> None:
        pouring = Pouring({})
        pouring.to("longer", 5, moves=False)
        self.assertTrue(pouring.still and pouring.crystals("longer")[0].full)

    def test_every_moment_of_it_can_be_drawn(self) -> None:
        try:
            from sketchkit.flet.canvas import CanvasSketch
        except ImportError:  # the phone is optional
            self.skipTest("Flet isn't installed")
        from sketchkit.fit import Fit

        for colours in (DARK, LIGHT):
            box = JewelBox(GlassKeeper(SavedGlass(Save(shards=500), lambda: None)))
            for key, costs in COSTS.items():
                box.pick(key)
                box.pour(costs[0])
            pouring = box.pouring
            drawn = set()
            while not pouring.still:
                sketch = CanvasSketch(Fit(3.0, 0.0, 0.0), colours)
                jewels.BOX.draw(sketch, jewels.WHOLE, box)
                drawn.add(len(sketch.marks))
                pouring.tick(1 / 30)
            self.assertGreater(len(drawn), 2)


class DrawingTests(unittest.TestCase):
    def test_a_crystal_fills_from_the_bottom(self) -> None:
        for key, cut in ((place.key, place.cut) for place in jewels.CRYSTALS):
            low = jewels.below(cut, 0.5)
            self.assertTrue(low, key)
            self.assertAlmostEqual(min(corner.y for corner in low), 0.5)
            self.assertEqual(max(corner.y for corner in low), max(corner.y for corner in cut))
            self.assertEqual(jewels.below(cut, -2.0), list(cut), "a full one's all of it")

    def test_every_unlock_has_a_place_in_the_box(self) -> None:
        self.assertEqual({place.key for place in jewels.CRYSTALS}, set(COSTS))
        for place in jewels.CRYSTALS:
            box = jewels.BOX.box_of(place.key, jewels.WHOLE)
            self.assertLessEqual(box.right, jewels.WIDTH)
            self.assertLessEqual(box.bottom, jewels.HEIGHT)

    def test_a_press_finds_the_crystals_drawn_there_and_never_the_case(self) -> None:
        box = JewelBox(GlassKeeper(SavedGlass(Save(shards=5), lambda: None)))
        for place in jewels.CRYSTALS:
            its = jewels.BOX.box_of(place.key, jewels.WHOLE)
            self.assertIs(jewels.BOX.press(its.centre, jewels.WHOLE, box), True)
            self.assertEqual(box.picked.key, place.key)
        for at in (XY(60, 10), XY(2, 50), XY(60, 52.5), XY(-4, 30)):
            self.assertIsNone(jewels.BOX.press(at, jewels.WHOLE, box))
        self.assertEqual(box.picked.key, "card")


if __name__ == "__main__":
    unittest.main()
