"""Magical Locks as an app of its own: arcadeshell's :class:`~arcadeshell.app.App` (no toolkit).

It opens on the title menu (:mod:`magicallocks.title`). The vault's Charms and Abandon
vault go beside the title on each toolkit's own: :mod:`magicallocks.desktop.main` and
:mod:`magicallocks.phone.app` add them. An app that holds the game itself (Number Go Up)
takes :mod:`magicallocks.embed` instead, and none of this.
"""

from __future__ import annotations

from dataclasses import replace

from arcadeshell.app import App

from magicallocks.keeper import Keeper
from magicallocks.palette import DARK, LIGHT
from magicallocks.save import NAME, save_dir
from magicallocks.spec import SPEC, with_controls
from magicallocks.title import TITLE, title
from magicallocks.words import arcanist_text, record_lines

ALONE = replace(SPEC, lists_groups=False)
"""The game, without its list of modes: the title menu has them."""

APP: App[Keeper] = App(
    title=TITLE,
    name="locks",
    spec=ALONE,
    light=LIGHT,
    dark=DARK,
    make_host=Keeper,
    save_path=lambda: save_dir() / NAME,
    level_text=lambda keeper: arcanist_text(keeper.progress),
    record_lines=lambda keeper: record_lines(keeper.save),
    records_label="Locks",
    records_tip="The locks you've opened, and your fastest times",
    size=(1120, 820),  # (the page's bar and the vault's buttons fit across)
    menu=title,
    spec_for=lambda keeper: with_controls(ALONE, hold=keeper.holds),
    tour=lambda keeper: keeper.tour(),
)
"""Magical Locks, standing alone on the desktop and the phone."""
