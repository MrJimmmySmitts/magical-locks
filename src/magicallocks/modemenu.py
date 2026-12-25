"""Picking what to play: the menu of modes after Play, and the tutorials' (no toolkit).

:func:`modes_menu` has the spec's groups (The Vault, The Hourglass, Classic), each with a
line saying what it is. Each opens where it was left: Classic at the size last picked in it,
the vault as it's kept. The first time a mode is picked its tutorial is offered
(:func:`offered`), and never put before anyone who'd rather not. A new player's first Play asks
the same (:func:`welcome`): Classic's tutorial, which teaches the moves, or straight into The
Vault. :func:`tutorials_menu` has them all, to take at any time.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from arcadeshell.app import PLAY
from arcadeshell.spec import join_variant
from menukit import look
from menukit.menu import Item, Menu, button_size
from menukit.screen import Back, Box, Move, Push, Quit, Stage

from magicallocks.hourglass import HOURGLASS
from magicallocks.lessons import HOURGLASS_LESSON, TUTORIAL, VAULT_LESSON, Lesson
from magicallocks.lock import Size
from magicallocks.modes import Mode, mode_of
from magicallocks.spec import SPEC

if TYPE_CHECKING:
    from sketchkit.sketch import Sketch

    from magicallocks.keeper import Keeper

MODES_TITLE = "What would you like to play?"
TUTORIALS = "Tutorials"
TUTORIALS_HINT = "Each is a small lock to play, with every move explained"
SHOW_ME = "Show me how"
ALONE = "I'll work it out"
BACK = "Back"

TOP = 0.38  # where the buttons start, as a share of the stage's height
BUTTON = 76.0  # a button's height, in the stage's units
HINT = 28.0  # a hint's
STEP = 142.0  # from one button to the next: the button, its hint and a gap
UPRIGHT_STEP = 220.0  # on a phone held upright, where a hint may take two lines
BOTTOM = 0.95  # where the last button ends there, at the most


@dataclass(frozen=True)
class Way:
    """A way to play: its group's key, what it is, its tutorial and what that teaches."""

    key: str
    hint: str
    lesson: Lesson
    teaches: str

    @property
    def name(self) -> str:
        """Return its name, as the spec's group has it."""
        return next(group.name for group in SPEC.groups if group.key == self.key)


CLASSIC = Way("classic", "One lock at a time, from small to huge", TUTORIAL,
              "The moves, one at a time: start here")  # fmt: skip
VAULT = Way("vault", "One enormous lock to come back to, kept as you play", VAULT_LESSON,
            "Zones, charms and runes")  # fmt: skip
RUN = Way("hourglass", "A run against the clock, with upgrades to pick", HOURGLASS_LESSON,
          "Sand, charms and upgrades")  # fmt: skip
WAYS = (VAULT, RUN, CLASSIC)
"""The ways to play, in the spec's order: the first is where the menu begins."""


class HintedMenu(Menu):
    """A menu with a line under each button that has one, saying what it is."""

    def __init__(
        self, title: str, items: tuple[Item, ...], hints: tuple[str, ...], *, subtitle: str = ""
    ) -> None:
        """Make the menu; ``hints`` are the first buttons' (the rest have none)."""
        super().__init__(title, items, subtitle=subtitle)
        self.hints = hints

    def boxes(self, stage: Stage) -> list[Box]:
        """Return where each button is: a column, with room under each for its hint."""
        width, height, _gap = button_size(stage)
        top, count = stage.height * TOP, len(self.items)
        step = STEP
        if stage.upright:
            step = min(UPRIGHT_STEP, (stage.height * BOTTOM - top - height) / max(count - 1, 1))
        else:
            height = BUTTON
        left = stage.middle - width / 2
        return [Box(left, top + index * step, width, height) for index in range(count)]

    def draw(self, sketch: Sketch, stage: Stage) -> None:
        """Draw the menu, then each hint under its button."""
        super().draw(sketch, stage)
        points = sketch.points(HINT)
        under = 1.1 if stage.upright else 0.75  # (its middle, below the button)
        for hint, box in zip(self.hints, self.boxes(stage), strict=False):
            room = stage.width * look.ROOM
            lines = look.wrapped(hint, HINT, room) if stage.upright else (hint,)
            for index, line in enumerate(lines):
                y = box.y + box.height + HINT * (under + index * look.LINES_APART)
                sketch.text(stage.middle, y, line, colour=sketch.colours.muted,
                            points=points)  # fmt: skip


def modes_menu(keeper: Keeper) -> Menu:
    """Return the menu of what to play."""

    def item(way: Way) -> Item:
        return Item(way.name, lambda: _pick(keeper, way))

    items = (*(item(way) for way in WAYS), Item(BACK, Back))
    return HintedMenu(MODES_TITLE, items, tuple(way.hint for way in WAYS))


def tutorials_menu(keeper: Keeper) -> Menu:
    """Return the menu of tutorials, one for each way to play."""

    def item(way: Way) -> Item:
        return Item(way.name, lambda: _learn(keeper, way))

    items = (*(item(way) for way in WAYS), Item(BACK, Back))
    return HintedMenu(
        TUTORIALS, items, tuple(way.teaches for way in WAYS), subtitle=TUTORIALS_HINT
    )


def offered(keeper: Keeper, way: Way) -> Menu:
    """Return the menu that offers ``way``'s tutorial, before it's first played."""
    return _asked(keeper, f"New to {way.name}?", way, way)


def welcome(keeper: Keeper, title: str) -> Menu:
    """Return what a new player is asked: to be shown the moves, or straight into The Vault."""
    return _asked(keeper, title, CLASSIC, VAULT)


def _asked(keeper: Keeper, title: str, learn: Way, play: Way) -> Menu:
    items = (
        Item(SHOW_ME, lambda: _learn(keeper, learn)),
        Item(ALONE, lambda: _open(keeper, play)),
    )
    return Menu(title, items,
                subtitle="A small practice lock can explain each move as you play")  # fmt: skip


def _pick(keeper: Keeper, way: Way) -> Move:
    if keeper.knows(way.key):
        return _open(keeper, way)
    return Push(offered(keeper, way))


def _learn(keeper: Keeper, way: Way) -> Move:
    keeper.begin(join_variant(way.lesson.key, Mode.STANDARD.key), way.key)
    return Quit(PLAY)


def _open(keeper: Keeper, way: Way) -> Move:
    """Open ``way`` where it was left, and remember it as the one picked."""
    variant = keeper.save.classic
    if way is not CLASSIC:
        size = Size.ANCIENTS.key if way is VAULT else HOURGLASS.key
        variant = join_variant(size, mode_of(keeper.save.size).key)
    keeper.remember_variant(SPEC, variant)
    keeper.begin(variant, way.key)
    return Quit(PLAY)
