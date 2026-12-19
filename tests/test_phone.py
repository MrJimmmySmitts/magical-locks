"""Tests for the phone's screen (Flet), on a stand-in page: nothing here needs a phone."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

try:
    import flet as ft
except ImportError:  # the phone's screen is optional on the desktop
    ft = None  # type: ignore[assignment]

from records_help import book

from magicallocks.lock import Lock, Size
from magicallocks.palette import DARK, LIGHT
from magicallocks.save import NAME, Save, read, store

PADLOCK = f"{Size.PADLOCK.key}.standard"  # picked last, and opened once


def stand_in(light: bool = False) -> mock.MagicMock:
    page = mock.MagicMock()
    page.platform_brightness = ft.Brightness.LIGHT if light else ft.Brightness.DARK
    return page


@unittest.skipIf(ft is None, "Flet isn't installed")
class PhoneTests(unittest.TestCase):
    def setUp(self) -> None:
        from magicallocks.phone.app import build

        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.path = Path(self._dir.name) / NAME
        store(self.path, Save(xp=4, size=PADLOCK, records=book({PADLOCK: 90_000}),
                              opened={PADLOCK: 1}, taught=True))  # fmt: skip
        self.page = stand_in()
        self.phone = build(self.page, self.path, seed=1)
        self.screen = self.phone.play()  # (from the title menu)
        self.screen.play.width, self.screen.play.height = 360.0, 560.0
        self.host: object = self.screen.host

    def test_it_fills_the_page_and_starts_its_clock(self) -> None:
        self.page.add.assert_called_once()
        self.assertEqual(self.page.run_task.call_count, 2, "the title's clock, then the game's")
        self.assertEqual(self.page.title, "Magical Locks")
        self.assertEqual(self.page.bgcolor, DARK.bg)
        self.assertIsInstance(self.screen.play.game, Lock)
        self.assertEqual(self.screen.record_text(), "1:30")
        self.assertEqual(self.screen.status.value, "5/5", "the lives left")

    def test_the_arcanist_and_locks_beside_the_title(self) -> None:
        from arcadeshell.flet.app import PhoneHost

        host = self.host
        assert isinstance(host, PhoneHost)
        self.assertEqual(host.level.value, "Arcanist 2 · 1/6 XP")
        dialog = host.show_records()
        self.page.show_dialog.assert_called_with(dialog)

    def test_an_opened_lock_is_kept_and_said(self) -> None:
        game = self.screen.play.game
        assert isinstance(game, Lock)
        game.point(4.5, 4.5, alt=False)
        for cell in game.cells():
            if cell not in game.traps:
                game.dissipate(cell)
        self.screen.frame(1 / 60)
        self.assertEqual(read(self.path).opened, {PADLOCK: 2}, "one more")
        shown = [call.args[0] for call in self.page.show_dialog.call_args_list]
        self.assertTrue(any(isinstance(said, ft.SnackBar) for said in shown), "said")
        self.assertIsInstance(shown[-1], ft.AlertDialog, "then the records pop up")
        self.assertIn("New record!", shown[-1].title.value)

    def test_it_pauses_in_the_background_and_carries_on_after(self) -> None:
        lifecycle = self.page.on_app_lifecycle_state_change
        self.screen.play.game.start()
        lifecycle(SimpleNamespace(state=ft.AppLifecycleState.PAUSE))
        self.assertTrue(self.screen.play.paused)
        lifecycle(SimpleNamespace(state=ft.AppLifecycleState.RESUME))
        self.assertEqual(self.page.run_task.call_count, 3, "the clock again")

    def test_a_light_phone_gets_the_light_theme(self) -> None:
        from arcadeshell.flet.app import PhoneHost

        from magicallocks.phone.app import PHONE, main

        page = stand_in(light=True)
        with mock.patch.dict("os.environ", {"MAGICALLOCKS_HOME": self._dir.name}):
            main(page)
        self.assertEqual(page.bgcolor, LIGHT.bg)
        self.assertIs(PhoneHost(page, PHONE, self.path).colours, LIGHT)


if __name__ == "__main__":
    unittest.main()
