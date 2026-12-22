"""Magical Locks' title menu, before any lock (menukit's; no toolkit).

arcadeshell shows it before the game, and again whenever the player leaves a lock
(:attr:`~arcadeshell.app.App.menu`). **Carry on the vault** goes back to the Vault of
the Ancients kept in the mode last played (it can't be pressed while there's none),
**Play** opens the size last picked, **Tutorial** the lesson; **Locks** and **Relics**
are pages to read (the locks opened and the fastest times, the relics found).
On the desktop, **Tester form** opens the testers' questions in the browser
(:mod:`magicallocks.testform`), **Settings** has the theme and full screen, and **Quit** closes
the game; a phone has none of them (it can't open the form's file, follows its own light or
dark, and fills its screen).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from arcadeshell.app import PLAY, Frame
from arcadeshell.spec import join_variant
from menukit.flow import Flow
from menukit.menu import Item, Menu
from menukit.options import OptionsScreen
from menukit.reading import Reading
from menukit.screen import Move, Push, Quit

from magicallocks.drawing.menus import ArcaneLook
from magicallocks.lessons import LESSONS
from magicallocks.lock import Size
from magicallocks.modes import Mode, mode_of
from magicallocks.spec import SPEC
from magicallocks.testform import open_form
from magicallocks.vaultuse import picked
from magicallocks.vaultwords import relic_lines
from magicallocks.words import arcanist_text, record_lines

if TYPE_CHECKING:
    from magicallocks.keeper import Keeper

TITLE = "Magical Locks"
CARRY_ON = "Carry on the vault"
LOCKS = "Locks"
RELICS = "Relics"
SETTINGS = "Settings"
TESTER_FORM = "Tester form"


def title(keeper: Keeper, frame: Frame) -> Flow:
    """Return the title menu for ``keeper``'s arcanist, in ``frame`` (the desktop or a phone)."""
    keeper.dress(frame)
    vault = kept_vault(keeper)
    items: tuple[Item, ...] = (
        Item(CARRY_ON, lambda: _carry_on(keeper, vault), enabled=vault is not None),
        Item("Play", lambda: Quit(PLAY)),
        Item("Tutorial", lambda: _play(keeper, join_variant(next(iter(LESSONS)), "standard"))),
        Item(LOCKS, lambda: Push(Reading(LOCKS, record_lines(keeper.save)))),
        Item(RELICS, lambda: Push(Reading(RELICS, relic_lines(keeper.save.relics)))),
    )
    if not frame.touch:
        items += (Item(TESTER_FORM, lambda: _tester_form(keeper)),
                  Item(SETTINGS, lambda: Push(OptionsScreen(SETTINGS, keeper.settings))),
                  Item("Quit", Quit))  # fmt: skip
    menu = Menu(TITLE, items, subtitle=arcanist_text(keeper.progress), leave=Quit())
    return Flow(menu, look=ArcaneLook())


def kept_vault(keeper: Keeper) -> str | None:
    """Return the vault's size in the mode last played, if one's kept and it's open."""
    mode = mode_of(keeper.save.size) if keeper.save.taught else Mode.STANDARD
    variant = join_variant(Size.ANCIENTS.key, mode.key)
    if not picked(variant, keeper.save.opened) or not keeper.vaults.path(mode).exists():
        return None
    return variant


def _carry_on(keeper: Keeper, variant: str | None) -> Move | None:
    if variant is None:
        return None
    keeper.remember_variant(SPEC, variant)
    return Quit(PLAY)


def _tester_form(keeper: Keeper) -> Move:
    return Push(Reading(TESTER_FORM, open_form(keeper.path.parent)))


def _play(keeper: Keeper, variant: str) -> Move:
    keeper.start = variant
    return Quit(PLAY)
