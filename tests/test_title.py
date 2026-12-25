"""Tests for the title menu (no toolkit): what it offers, where each item goes, the settings."""

from __future__ import annotations

import json
import tempfile
import unittest
from dataclasses import dataclass, field
from pathlib import Path
from unittest import mock

from arcadeshell.app import PLAY, Frame
from menukit.menu import Menu
from menukit.options import OptionsScreen
from menukit.reading import Reading
from menukit.screen import Back, Push, Quit, Stage

from magicallocks.app import APP
from magicallocks.keeper import Keeper
from magicallocks.lock import Size
from magicallocks.modemenu import ALONE, BACK, SHOW_ME, WAYS
from magicallocks.modes import Mode
from magicallocks.palette import DARK, LIGHT
from magicallocks.relics import RELICS
from magicallocks.save import NAME, Save, read, store
from magicallocks.settings import (
    CONTROLS,
    FULL_SCREEN,
    HOLD_TO_OPEN,
    LIGHT_THEME,
    THEME,
    settings_path,
)
from magicallocks.spec import SPEC
from magicallocks.title import CARRY_ON, kept_vault, title
from magicallocks.vaultwords import relic_lines
from magicallocks.words import record_lines

DESKTOP_ITEMS = [CARRY_ON, "Play", "Tutorials", "Locks", "Relics", "Tester form", "Settings",
                 "Quit"]  # fmt: skip
OPENED = {"archive.standard": 1}  # (an archive opened: the vault is open)
CHEST_ZEN = f"{Size.CHEST.key}.zen"
PADLOCK = f"{Size.PADLOCK.key}.standard"


@dataclass
class Window:
    """Where the title is shown, noting what it's asked to do."""

    full: list[bool] = field(default_factory=list)
    light: list[bool] = field(default_factory=list)

    def frame(self, *, touch: bool = False) -> Frame:
        return Frame(touch=touch, full_screen=self.full.append, light=self.light.append)


class TitleTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / NAME
        self.said: list[str] = []

    def keeper(self, save: Save | None = None) -> Keeper:
        if save is not None:
            store(self.path, save)
        return Keeper(self.path, DARK, self.said.append)

    def menu(self, keeper: Keeper, frame: Frame) -> Menu:
        screen = title(keeper, frame).screen
        assert isinstance(screen, Menu)
        return screen

    def press(self, menu: Menu, label: str) -> object:
        return next(item for item in menu.items if item.label == label).act()

    def push(self, menu: Menu, label: str) -> Menu:
        """Press ``label``, and return the menu it opens."""
        move = self.press(menu, label)
        assert isinstance(move, Push) and isinstance(move.screen, Menu)
        return move.screen

    def test_a_new_player_is_asked_once_whether_to_be_shown_how(self) -> None:
        for answer, opens, then, real in (
            (SHOW_ME, "tutorial.standard", "Classic", "trinket.standard"),
            (ALONE, "ancients.standard", "The Vault", "ancients.standard"),
        ):
            with self.subTest(answer):
                keeper = self.keeper(Save())
                asked = self.push(self.menu(keeper, Window().frame()), "Play")
                self.assertEqual([item.label for item in asked.items], [SHOW_ME, ALONE])
                self.assertFalse(read(self.path).toured, "going back, they're asked again")
                self.assertEqual(self.press(asked, answer), Quit(PLAY))
                self.assertIsNone(keeper.tour())
                self.assertEqual(keeper.variant(SPEC), opens)
                kept = self.keeper()
                modes = self.push(self.menu(kept, Window().frame()), "Play")
                self.assertEqual([item.label for item in modes.items][-1], BACK)
                self.assertEqual(modes.items[0].label, "The Vault")
                self.assertEqual(self.press(modes, then), Quit(PLAY))
                self.assertEqual(kept.variant(SPEC), real, "never forced on them")

    def test_going_to_the_practice_lock_first_leaves_nothing_to_ask(self) -> None:
        keeper = self.keeper()
        menu = self.menu(keeper, Window().frame())
        self.press(self.push(menu, "Tutorials"), "Classic")
        self.assertEqual(len(self.push(menu, "Play").items), len(WAYS) + 1, "the modes, at once")

    def test_each_modes_tutorial_is_offered_the_first_time_its_picked(self) -> None:
        for name, lesson, real in (
            ("The Vault", "vault-tutorial.standard", "ancients.standard"),
            ("The Hourglass", "hourglass-tutorial.standard", "hourglass.standard"),
        ):
            for answer, opens in ((SHOW_ME, lesson), (ALONE, real)):
                with self.subTest(name, answer=answer):
                    keeper = self.keeper(Save(taught=True, toured=True))
                    modes = self.push(self.menu(keeper, Window().frame()), "Play")
                    asked = self.push(modes, name)
                    self.assertEqual(asked.title, f"New to {name}?")
                    self.assertEqual(self.press(asked, answer), Quit(PLAY))
                    self.assertEqual(keeper.variant(SPEC), opens)
                    kept = self.keeper()
                    again = self.push(self.menu(kept, Window().frame()), "Play")
                    self.assertEqual(self.press(again, name), Quit(PLAY), "not asked again")
                    self.assertEqual(kept.variant(SPEC), real)
                    self.assertEqual(read(self.path).size, real, "remembered")

    def test_every_tutorial_can_be_taken_at_any_time(self) -> None:
        keeper = self.keeper(Save(taught=True, toured=True))
        tutorials = self.push(self.menu(keeper, Window().frame()), "Tutorials")
        for way in WAYS:
            self.assertEqual(self.press(tutorials, way.name), Quit(PLAY))
            self.assertEqual(keeper.variant(SPEC), f"{way.lesson.key}.standard")
        self.assertEqual(self.press(tutorials, BACK), Back())

    def test_classic_opens_at_its_own_last_size_after_another_mode(self) -> None:
        offered = ["classic", "vault", "hourglass"]
        save = Save(size=CHEST_ZEN, classic=CHEST_ZEN, taught=True, toured=True, offered=offered)
        keeper = self.keeper(save)
        modes = self.push(self.menu(keeper, Window().frame()), "Play")
        self.press(modes, "The Vault")
        self.assertEqual(keeper.variant(SPEC), "ancients.zen", "the difficulty kept")
        self.press(modes, "Classic")
        self.assertEqual(keeper.variant(SPEC), CHEST_ZEN)

    def test_the_modes_say_what_they_are_under_buttons_that_all_fit(self) -> None:
        keeper = self.keeper(Save(taught=True, toured=True))
        modes = self.push(self.menu(keeper, Window().frame()), "Play")
        stage = Stage()
        self.assertLess(modes.boxes(stage)[-1].y + modes.boxes(stage)[-1].height, stage.height)
        said: list[str] = []
        sketch = mock.MagicMock()
        sketch.colours = DARK
        sketch.text.side_effect = lambda _x, _y, words, **_look: said.append(words)
        modes.draw(sketch, stage)
        for way in WAYS:
            self.assertIn(way.hint, said)

    def test_on_a_phone_every_menu_is_upright_with_its_words_big_enough_to_read(self) -> None:
        width, height, least = 360.0, 640.0, 12.0  # a small phone, in its own units
        keeper = self.keeper(Save(taught=True, toured=True, relics=[RELICS[0].key]))
        for path in ((), ("Play",), ("Tutorials",), ("Play", "The Vault"), ("Locks",),
                     ("Relics",), ("Settings",)):  # fmt: skip
            for colours in (DARK, LIGHT):
                with self.subTest(path, light=colours is LIGHT):
                    flow = title(keeper, Window().frame(touch=True))
                    flow.fit_to(width, height)
                    for label in path:
                        assert isinstance(flow.screen, Menu)
                        flow.apply(self.press(flow.screen, label))  # type: ignore[arg-type]
                    stage, sizes = flow.stage, []
                    dp = min(width / stage.width, height / stage.height)
                    sketch = mock.MagicMock()
                    sketch.colours = colours
                    sketch.points.side_effect = lambda size: size
                    flow.draw(sketch)
                    for call in sketch.text.call_args_list:
                        x, y, words = call.args
                        size = call.kwargs["points"]
                        sizes.append(size * dp)
                        half = len(words) * size * 0.5 / 2
                        self.assertGreaterEqual(x - half, 0, words)
                        self.assertLessEqual(x + half, stage.width, words)
                        self.assertLess(y, stage.height, words)
                    self.assertEqual(flow.fault_count, 0)
                    self.assertGreaterEqual(min(sizes), least)

    def test_the_computer_s_menus_keep_their_wide_stage(self) -> None:
        flow = title(self.keeper(), Window().frame())
        flow.fit_to(600.0, 900.0)
        self.assertEqual(flow.stage, Stage())

    def test_the_desktop_has_every_item_and_a_phone_no_form_or_quit(self) -> None:
        keeper = self.keeper()
        menu = self.menu(keeper, Window().frame())
        self.assertEqual([item.label for item in menu.items], DESKTOP_ITEMS)
        self.assertEqual(menu.title, "Magical Locks")
        self.assertEqual(menu.subtitle, "Arcanist 1 · 0/3 XP")
        self.assertFalse(menu.items[0].enabled, "no vault kept")
        self.assertEqual(menu.leave, Quit())
        phone = self.menu(keeper, Window().frame(touch=True))
        self.assertEqual([item.label for item in phone.items], [*DESKTOP_ITEMS[:5], "Settings"])

    def test_carry_on_plays_the_vault_kept_in_the_mode_last_played(self) -> None:
        keeper = self.keeper(Save(size="trinket.standard", opened=OPENED, taught=True))
        self.assertIsNone(kept_vault(keeper), "open, but none kept yet")
        keeper.vaults.path(Mode.STANDARD).write_text("{}", encoding="utf-8")
        picked: list[str] = []
        keeper.picking = picked.append
        menu = self.menu(keeper, Window().frame())
        self.assertTrue(menu.items[0].enabled)
        self.assertEqual(self.press(menu, CARRY_ON), Quit(PLAY))
        self.assertEqual(read(self.path).size, "ancients.standard", "remembered")
        self.assertEqual(keeper.variant(SPEC), "ancients.standard")
        self.assertEqual(picked, ["ancients.standard"], "the vault's buttons hear it")

    def test_a_zen_player_carries_on_their_zen_vault(self) -> None:
        keeper = self.keeper(Save(size="trinket.zen", opened=OPENED, taught=True))
        keeper.vaults.path(Mode.ZEN).write_text("{}", encoding="utf-8")
        self.assertEqual(kept_vault(keeper), "ancients.zen")
        keeper.vaults.path(Mode.ZEN).unlink()
        keeper.vaults.path(Mode.STANDARD).write_text("{}", encoding="utf-8")
        self.assertIsNone(kept_vault(keeper), "another mode's vault isn't this one")

    def test_play_opens_the_size_last_picked_and_tutorial_the_lesson_once(self) -> None:
        keeper = self.keeper(
            Save(size=CHEST_ZEN, classic=CHEST_ZEN, taught=True, toured=True, offered=["classic"])
        )
        menu = self.menu(keeper, Window().frame())
        self.assertEqual(self.press(self.push(menu, "Play"), "Classic"), Quit(PLAY))
        self.assertIsNone(keeper.tour(), "they've played before")
        self.assertEqual(keeper.variant(SPEC), CHEST_ZEN)
        self.assertEqual(self.press(self.push(menu, "Tutorials"), "Classic"), Quit(PLAY))
        self.assertEqual(keeper.variant(SPEC), "tutorial.standard")
        self.assertEqual(keeper.playing, "tutorial.standard")
        self.assertEqual(keeper.variant(SPEC), CHEST_ZEN, "only the once")
        self.assertEqual(read(self.path).size, CHEST_ZEN, "a lesson isn't remembered")

    def test_locks_and_relics_are_pages_to_read(self) -> None:
        keeper = self.keeper(Save(opened={PADLOCK: 3}, relics=[RELICS[0].key], taught=True))
        menu = self.menu(keeper, Window().frame())
        for label, lines in (("Locks", record_lines(keeper.save)),
                             ("Relics", relic_lines(keeper.save.relics))):  # fmt: skip
            move = self.press(menu, label)
            assert isinstance(move, Push)
            page = move.screen
            assert isinstance(page, Reading)
            self.assertEqual((page.title, page.lines), (label, lines))

    def test_the_tester_form_opens_in_the_browser_from_beside_the_save(self) -> None:
        menu = self.menu(self.keeper(), Window().frame())
        with mock.patch("webbrowser.open", return_value=True) as opened:
            move = self.press(menu, "Tester form")
        form = self.path.parent.resolve() / "tester-form.html"
        self.assertTrue(form.is_file())
        opened.assert_called_once_with(form.as_uri())
        assert isinstance(move, Push)
        assert isinstance(move.screen, Reading)
        self.assertIn(str(form), move.screen.lines)

    def test_the_settings_go_to_the_window_and_are_kept(self) -> None:
        keeper = self.keeper()
        window = Window()
        menu = self.menu(keeper, window.frame())
        self.assertEqual((window.full, window.light), ([False], []), "dark: as a window starts")
        move = self.press(menu, "Settings")
        assert isinstance(move, Push)
        options = move.screen
        assert isinstance(options, OptionsScreen)
        self.assertEqual(options.keys, (CONTROLS, THEME, FULL_SCREEN))
        keeper.settings.step(THEME, 1)
        keeper.settings.step(FULL_SCREEN, 1)
        self.assertEqual((window.full, window.light), ([False, True], [True]))
        kept = json.loads(settings_path(self.path).read_text(encoding="utf-8"))["values"]
        self.assertEqual((kept[THEME], kept[FULL_SCREEN]), (LIGHT_THEME, True))
        again = Window()
        self.menu(keeper, again.frame())
        self.assertEqual((again.full, again.light), ([], []), "only the first time")

    def test_the_controls_are_picked_in_the_settings_which_say_what_they_do(self) -> None:
        for touch, standard, held in (
            (False, "click to open a stone, right-click to seal", "press and hold to open"),
            (True, "tap to open a stone, press and hold to seal", "press and hold to open"),
        ):
            with self.subTest(touch=touch):
                settings_path(self.path).unlink(missing_ok=True)
                keeper = self.keeper()
                move = self.press(self.menu(keeper, Window().frame(touch=touch)), "Settings")
                assert isinstance(move, Push)
                options = move.screen
                assert isinstance(options, OptionsScreen)
                self.assertEqual(options.keys[0], CONTROLS)
                self.assertEqual(len(options.keys), 1 if touch else 3, "a phone has just these")
                self.assertIn(standard, options.subtitle)
                self.assertFalse(APP.played(keeper).tap_flags, "standard, unless they say")
                options.step(CONTROLS, 1)
                self.assertIn(held, options.subtitle)
                self.assertTrue(APP.played(keeper).tap_flags)
                self.assertFalse(APP.played(keeper).lists_groups, "the title menu has them")
                self.assertEqual(self.keeper().settings[CONTROLS], HOLD_TO_OPEN, "kept")

    def test_a_kept_light_theme_and_full_screen_apply_at_once(self) -> None:
        first = self.keeper()
        first.settings.set(THEME, LIGHT_THEME)
        first.settings.set(FULL_SCREEN, True)
        window = Window()
        self.menu(self.keeper(), window.frame())
        self.assertEqual((window.full, window.light), ([True], [True]))

    def test_settings_changed_before_any_title_go_nowhere(self) -> None:
        keeper = self.keeper()
        keeper.settings.step(FULL_SCREEN, 1)
        self.assertTrue(keeper.settings[FULL_SCREEN])

    def test_damaged_settings_are_put_aside_and_said(self) -> None:
        settings_path(self.path).write_text('{"theme": "Purple"; DROP TABLE', encoding="utf-8")
        keeper = self.keeper()
        self.assertEqual(keeper.settings[THEME], "Dark")
        self.assertTrue(any("settings were damaged" in said for said in self.said))
        wrong = {"sheet": "magicallocks", "version": 1, "values": {THEME: "Purple"}}
        settings_path(self.path).write_text(json.dumps(wrong), encoding="utf-8")
        self.assertEqual(self.keeper().settings[THEME], "Dark", "a theme there isn't")
        settings_path(self.path).write_bytes(b"{" * 2_000_000)
        self.assertEqual(self.keeper().settings[FULL_SCREEN], False, "far too big")


if __name__ == "__main__":
    unittest.main()
