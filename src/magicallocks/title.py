"""Magical Locks' title menu, before any lock (menukit's; no toolkit).

arcadeshell shows it before the game, and again whenever the player leaves a lock
(:attr:`~arcadeshell.app.App.menu`). **Carry on the vault** goes back to the Vault of
the Ancients kept in the mode last played (it can't be pressed while there's none),
**Play** has a menu of the modes (:mod:`magicallocks.modemenu`; the first time, it asks whether
to be shown how), **Tutorials** one of a practice lock for each; **Locks** and **Relics** are
pages to read (the locks opened and the fastest times, the relics found), and **Settings** has
the controls, and on the desktop the theme and full screen (:mod:`magicallocks.settingsmenu`).
On the desktop, **Tester form** opens the testers' questions in the browser
(:mod:`magicallocks.testform`), and **Quit** closes the game; a phone has neither (it can't open
the form's file).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from arcadeshell.app import PLAY, Frame
from arcadeshell.spec import join_variant
from menukit.flow import Flow
from menukit.menu import Item, Menu
from menukit.reading import Reading
from menukit.screen import Move, Push, Quit

from magicallocks.drawing.menus import ArcaneLook
from magicallocks.lock import Size
from magicallocks.modemenu import TUTORIALS, modes_menu, tutorials_menu, welcome
from magicallocks.modes import Mode, mode_of
from magicallocks.replay import TitleMenu
from magicallocks.settingsmenu import SETTINGS, GameSettings
from magicallocks.spec import SPEC
from magicallocks.testform import open_form
from magicallocks.vaultwords import relic_lines
from magicallocks.words import arcanist_text, record_lines

if TYPE_CHECKING:
    from magicallocks.keeper import Keeper

TITLE = "Magical Locks"
CARRY_ON = "Carry on the vault"
LOCKS = "Locks"
RELICS = "Relics"
TESTER_FORM = "Tester form"
NEW_HERE = "New to Magical Locks?"


def title(keeper: Keeper, frame: Frame) -> Flow:
    """Return the title menu for ``keeper``'s arcanist, in ``frame`` (the desktop or a phone)."""
    keeper.dress(frame)
    vault = kept_vault(keeper)
    items: tuple[Item, ...] = (
        Item(CARRY_ON, lambda: _carry_on(keeper, vault), enabled=vault is not None),
        Item("Play", lambda: _start(keeper)),
        Item(TUTORIALS, lambda: Push(tutorials_menu(keeper))),
        Item(LOCKS, lambda: Push(Reading(LOCKS, record_lines(keeper.save)))),
        Item(RELICS, lambda: Push(Reading(RELICS, relic_lines(keeper.save.relics)))),
    )
    settings = Item(SETTINGS, lambda: Push(GameSettings(keeper, lambda: _tour(keeper))))
    if frame.touch:
        items += (settings,)
    else:
        form = Item(TESTER_FORM, lambda: _tester_form(keeper))
        items += (form, settings, Item("Quit", Quit))
    level = arcanist_text(keeper.progress)
    if frame.touch:
        menu: Menu = TitleMenu(TITLE, items, lambda: _tour(keeper), subtitle=level, leave=Quit())
    else:
        menu = Menu(TITLE, items, subtitle=level, leave=Quit())
    return Flow(menu, look=ArcaneLook(), turns=frame.touch)


def kept_vault(keeper: Keeper) -> str | None:
    """Return the vault's size in the mode last played, if one's kept."""
    mode = mode_of(keeper.save.size) if keeper.save.taught else Mode.STANDARD
    variant = join_variant(Size.ANCIENTS.key, mode.key)
    if not keeper.vaults.path(mode).exists():
        return None
    return variant


def _carry_on(keeper: Keeper, variant: str | None) -> Move | None:
    if variant is None:
        return None
    keeper.remember_variant(SPEC, variant)
    return Quit(PLAY)


def _start(keeper: Keeper) -> Move:
    """Go to the modes; a new arcanist is asked first whether they'd like to be shown how."""
    if keeper.save.toured:
        return Push(modes_menu(keeper))
    return Push(welcome(keeper, NEW_HERE))


def _tour(keeper: Keeper) -> Move:
    keeper.touring = True
    return Quit(PLAY)


def _tester_form(keeper: Keeper) -> Move:
    return Push(Reading(TESTER_FORM, open_form(keeper.path.parent)))
