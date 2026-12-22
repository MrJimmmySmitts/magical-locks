"""Tests for the tour of the modes: its samples, when it's taken, and asking for it again."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # no windows pop up

try:
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
except ImportError:  # the desktop is optional
    QApplication = None  # type: ignore[assignment,misc]

try:
    import flet as ft
except ImportError:  # the phone's screen is optional on the desktop
    ft = None  # type: ignore[assignment]

from arcadekit.vector import Vec
from arcadeshell.app import PLAY, Frame
from arcadeshell.tour import Part
from menukit.menu import Menu
from menukit.screen import Push, Quit, Stage

from magicallocks.guided import GuidedLock
from magicallocks.hourglass import Run
from magicallocks.keeper import Keeper
from magicallocks.levels import make_lock
from magicallocks.lock import Lock
from magicallocks.modestour import LESSON_NEXT, modes_tour
from magicallocks.palette import DARK
from magicallocks.replay import REPLAY, TAPS, SettingsScreen
from magicallocks.save import NAME, DamagedError, Save, read, store
from magicallocks.spec import SPEC
from magicallocks.title import title
from magicallocks.vault import Vault

HEADING = Vec(800.0, 180.0)  # on the title menu's 1600 by 900 stage


class SampleTests(unittest.TestCase):
    def test_every_sample_is_safe_and_partly_opened_whatever_its_seed(self) -> None:
        tour = modes_tour()
        for at in tour.stops:
            for seed in range(12):
                with self.subTest(at.stop.key, seed=seed):
                    lock = make_lock(seed, at.variant, tour.player)
                    at.ready(lock)
                    self.assertIsNone(lock.closed)
                    self.assertFalse(lock.over)
                    self.assertIsNone(lock.mistake, "no trap went off")
                    self.assertTrue(lock.dissipated)
                    self.assertLessEqual(lock.seals, lock.traps, "every seal is right")

    def test_the_vault_and_the_run_have_a_sector_cleared_and_no_upgrade_waiting(self) -> None:
        tour = modes_tour()
        kinds = {at.stop.key: at for at in tour.stops}
        for key, kind in (("vault", Vault), ("hourglass", Run)):
            lock = make_lock(3, kinds[key].variant, tour.player)
            kinds[key].ready(lock)
            self.assertIsInstance(lock, kind)
            self.assertTrue(lock.solved)
            if isinstance(lock, Run):
                self.assertEqual(lock.offered, ())
                self.assertEqual(len(lock.uncovered), 5)

    def test_it_shows_each_way_to_play_then_the_difficulties(self) -> None:
        tour = modes_tour()
        groups = [SPEC.groups[0].name, SPEC.groups[1].name, SPEC.groups[2].name]
        shown = [at.stop.title for at in tour.stops if at.part is Part.PLAY]
        self.assertEqual(shown, groups)
        self.assertEqual((tour.stops[0].part, tour.stops[-1].part), (Part.GROUPS, Part.MODES))
        self.assertNotIn(LESSON_NEXT, tour.stops[-1].stop.text)
        self.assertIn(LESSON_NEXT, modes_tour(lesson_next=True).stops[-1].stop.text)


class KeptTests(unittest.TestCase):
    def test_a_save_from_before_the_tour_has_had_it_if_it_was_ever_played(self) -> None:
        old = Save().to_dict()
        del old["toured"]
        self.assertFalse(Save.from_dict(old).toured)
        self.assertTrue(Save.from_dict(old | {"taught": True}).toured)
        self.assertTrue(Save.from_dict(old | {"taught": True, "played": {"vault": 1}}).toured)
        del old["taught"]
        self.assertTrue(Save.from_dict(old | {"played": {"vault": 1}}).toured)
        self.assertTrue(Save.from_dict(Save(toured=True).to_dict()).toured)

    def test_anything_but_true_or_false_is_refused(self) -> None:
        for wrong in ("yes", 1, None, ["DROP TABLE"]):
            with self.assertRaises(DamagedError):
                Save.from_dict(Save().to_dict() | {"toured": wrong})


class AskedForTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / NAME

    def keeper(self, save: Save | None = None) -> Keeper:
        if save is not None:
            store(self.path, save)
        return Keeper(self.path, DARK, lambda _said: None)

    def menu(self, keeper: Keeper, *, touch: bool = False) -> Menu:
        screen = title(keeper, Frame(touch=touch)).screen
        assert isinstance(screen, Menu)
        return screen

    def press(self, menu: Menu, label: str) -> object:
        return next(item for item in menu.items if item.label == label).act()

    def settings(self, keeper: Keeper) -> SettingsScreen:
        move = self.press(self.menu(keeper), "Settings")
        assert isinstance(move, Push) and isinstance(move.screen, SettingsScreen)
        return move.screen

    def test_the_first_play_has_the_tour_then_the_lesson_and_only_once(self) -> None:
        keeper = self.keeper()
        self.assertEqual(self.press(self.menu(keeper), "Play"), Quit(PLAY))
        tour = keeper.tour()
        assert tour is not None
        self.assertIn(LESSON_NEXT, tour.stops[-1].stop.text)
        self.assertEqual(keeper.variant(SPEC), "tutorial.standard")
        self.assertTrue(read(self.path).toured, "kept, even if the game's closed mid-tour")
        self.press(self.menu(keeper), "Play")
        self.assertIsNone(keeper.tour())

    def test_going_straight_to_the_tutorial_leaves_the_tour_for_play(self) -> None:
        keeper = self.keeper()
        self.press(self.menu(keeper), "Tutorial")
        self.assertIsNone(keeper.tour())
        self.press(self.menu(keeper), "Play")
        self.assertIsNotNone(keeper.tour())

    def test_the_replay_is_hidden_in_the_settings_until_t_is_pressed(self) -> None:
        keeper = self.keeper(Save(taught=True, toured=True))
        screen = self.settings(keeper)
        self.assertEqual([item.label for item in screen.buttons], ["Back"])
        self.assertIsNone(screen.key("T"))
        screen.key("T")
        self.assertEqual([item.label for item in screen.buttons], [REPLAY, "Back"], "just one")
        screen.focus = len(screen.keys)
        self.assertEqual(screen.key("Enter"), Quit(PLAY))
        tour = keeper.tour()
        assert tour is not None
        self.assertIn(LESSON_NEXT, tour.stops[-1].stop.text)
        self.assertEqual(keeper.variant(SPEC), "tutorial.standard", "as a new player's ends")
        self.assertEqual(keeper.variant(SPEC), keeper.save.size, "then their own again")
        self.assertEqual([item.label for item in self.settings(keeper).buttons], ["Back"])

    def test_on_a_phone_its_taps_on_the_heading(self) -> None:
        keeper = self.keeper(Save(taught=True, toured=True))
        menu, stage = self.menu(keeper, touch=True), Stage()
        labels = [item.label for item in menu.items]
        for _ in range(TAPS - 1):
            menu.press(HEADING, stage)
        menu.press(Vec(10.0, 880.0), stage)  # (a tap elsewhere starts the count again)
        menu.press(HEADING, stage)
        self.assertEqual([item.label for item in menu.items], labels)
        for _ in range(TAPS):
            menu.press(HEADING, stage)
        self.assertEqual([item.label for item in menu.items], [*labels, REPLAY])
        box = menu.boxes(stage)[-1]
        self.assertEqual(menu.press(Vec(box.x + 5, box.y + 5), stage), Quit(PLAY))
        self.assertIsNotNone(keeper.tour())

    @unittest.skipIf(QApplication is None, "PySide6 isn't installed")
    def test_in_the_window_it_ends_on_the_lesson_with_nothing_kept(self) -> None:
        from arcadeshell.qt.app import GameWindow

        from magicallocks.desktop.main import DESKTOP

        app = QApplication.instance() or QApplication([])
        window = GameWindow(DESKTOP, self.path, seed=1)
        self.addCleanup(window.close)
        window.show()
        app.processEvents()
        window.menu.flow.key("Enter")  # (Play: there's no vault to carry on)
        window.menu.step(0.01)
        QTest.qWait(50)
        tour = window.tour
        assert tour is not None
        kinds = []
        for _ in range(tour.count):
            kinds.append(type(window.page.view.game))
            tour.next()
        self.assertEqual(kinds, [Lock, Lock, Vault, Run, Lock])
        self.assertIsInstance(window.page.view.game, GuidedLock)
        self.assertEqual([each.name for each in self.path.parent.glob("vault*")], [])
        kept = read(self.path)
        self.assertEqual((kept.shards, kept.played, kept.relics), (0, {}, []))

    @unittest.skipIf(QApplication is None, "PySide6 isn't installed")
    def test_a_new_player_starts_at_the_lesson_however_they_leave_the_tour(self) -> None:
        from arcadeshell.qt.app import GameWindow

        from magicallocks.desktop.main import DESKTOP

        app = QApplication.instance() or QApplication([])
        for way in ("skipped", "back to the menu", "closed"):
            with self.subTest(way), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / NAME
                window = GameWindow(DESKTOP, path, seed=1)
                window.show()
                app.processEvents()
                window.menu.flow.key("Enter")
                window.menu.step(0.01)
                QTest.qWait(50)
                tour = window.tour
                assert tour is not None
                tour.next()
                if way == "skipped":
                    tour.card.skip.click()
                else:
                    if way == "closed":
                        window.close()
                        window = GameWindow(DESKTOP, path, seed=1)
                        window.show()
                    else:
                        window.quit()
                    app.processEvents()
                    window.menu.flow.key("Enter")
                    window.menu.step(0.01)
                    QTest.qWait(50)
                self.assertIsInstance(window.page.view.game, GuidedLock)
                window.close()

    @unittest.skipIf(ft is None, "Flet isn't installed")
    def test_on_the_phone_it_ends_on_the_lesson_too(self) -> None:
        from magicallocks.phone.app import build

        page = mock.MagicMock()
        page.overlay = []
        page.platform_brightness = ft.Brightness.DARK
        phone = build(page, self.path, seed=1)
        phone.menu.flow.key("Enter")
        phone.menu.step(0.01)
        tour, screen = phone.tour, phone.screen
        assert tour is not None and screen is not None
        self.assertEqual(len(page.overlay), 1)
        for _ in tour.tour.stops:
            tour.next()
        self.assertEqual(page.overlay, [])
        self.assertIsInstance(screen.play.game, GuidedLock)


if __name__ == "__main__":
    unittest.main()
