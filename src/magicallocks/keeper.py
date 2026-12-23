"""The game on its own, as arcadeshell's screens see it: a :class:`Keeper` (no toolkit).

It's the ``GameHost`` both screens are given: the arcanist, the size and mode last picked, the
records in that mode (a top 10 of the fastest openings), and each finished lock
noted in the save
(:mod:`magicallocks.save`), which is written at once. What it says goes to
``tell`` (the screen's status bar, or a message on the phone). It keeps the settings
too (:mod:`magicallocks.settings`), and what the title menu asked for: the next game's
size (:attr:`Keeper.start`, :meth:`Keeper.begin`), whether the tour of the modes comes
first (:attr:`Keeper.touring`) and where it was shown (:attr:`Keeper.frame`).
"""

from __future__ import annotations

from collections.abc import Callable, Collection
from pathlib import Path
from typing import TYPE_CHECKING, Any

from arcadeshell.app import Frame
from arcadeshell.spec import join_variant
from recordkit.book import RecordBook
from settingskit import store as settings_store

from magicallocks.arcanist import Arcanist
from magicallocks.controls import Controls
from magicallocks.glasskeep import GlassKeeper, SavedGlass
from magicallocks.ledger import RANKING, board_key, note
from magicallocks.lessons import LESSONS, lesson_of
from magicallocks.modes import Mode
from magicallocks.modestour import modes_tour
from magicallocks.practice import is_practice, practice_text
from magicallocks.progress import Progress
from magicallocks.save import CLASSIC, load, store
from magicallocks.settings import (
    CONTROLS,
    FULL_SCREEN,
    HOLD_TO_OPEN,
    LIGHT_THEME,
    SHEET,
    THEME,
    settings_path,
)
from magicallocks.vaultkeep import VaultFiles
from magicallocks.words import finished_text

if TYPE_CHECKING:
    from arcadekit.core import ArcadeGame
    from arcadeshell.spec import GameSpec
    from arcadeshell.tour import GameTour
    from recordkit.board import Board
    from sketchkit.palette import Palette

TUTORIAL = join_variant(next(iter(LESSONS)), Mode.STANDARD.key)
"""Where a new arcanist starts: the first lesson."""


class Keeper:
    """The save, kept for the screens; ``changed`` hears of each lock noted."""

    def __init__(
        self,
        path: Path,
        colours: Palette,
        tell: Callable[[str], None],
        changed: Callable[[], None] = lambda: None,
    ) -> None:
        """Read the save at ``path`` (a damaged one is put aside, and ``tell`` hears why)."""
        self.path = path
        self.colours = colours
        self.tell = tell
        self.changed = changed
        self.save, problem = load(path)
        if problem:
            tell(problem)
        self.vaults = VaultFiles(path.parent, tell, self.collect)  # (each mode's, beside the save)
        saved = SavedGlass(self.save, lambda: store(path, self.save))
        self.glass = GlassKeeper(saved, eager=True)
        self.settings, why = settings_store.keep(settings_path(path), SHEET, self._setting)
        if why:
            tell(why)
        self.frame: Frame | None = None  # where the title menu was last shown
        self.start: str | None = None  # the size the next game starts at, if not the last
        self.touring = False  # the tour of the modes comes first, next time play starts
        self.playing = self.save.size  # the size being played (or about to be)
        self.picking: Callable[[str], None] = lambda _variant: None  # hears each size picked
        self.bar: object | None = None  # the vault's buttons, on the screen that shows them
        self.unlocks: object | None = None  # and The Hourglass's
        self.settled: Callable[[], None] = lambda: None  # hears a run's shards paid

    def dress(self, frame: Frame) -> None:
        """Show the title menu in ``frame``; the first time, fill the screen and theme it.

        The light theme, if it's the one set (the dark is how a window starts anyway, so a
        window started light stays so).
        """
        first = self.frame is None
        self.frame = frame
        if first:
            frame.full_screen(bool(self.settings[FULL_SCREEN]))
            if self.settings[THEME] == LIGHT_THEME:
                frame.light(True)

    def _setting(self, key: str) -> None:
        if self.frame is None:
            return
        if key == FULL_SCREEN:
            self.frame.full_screen(bool(self.settings[FULL_SCREEN]))
        elif key == THEME:
            self.frame.light(self.settings[THEME] == LIGHT_THEME)

    def tour(self) -> GameTour | None:
        """Return the tour of the modes, if it was asked for (once each time it is).

        The tutorial is next, for a new player and for one seeing it again alike.
        """
        if not self.touring:
            return None
        self.touring = False
        self.save.toured = True
        store(self.path, self.save)
        self.start = TUTORIAL  # (what the end of the tour puts in place of its samples)
        return modes_tour(lesson_next=True, listed=False)

    def knows(self, mode: str) -> bool:
        """Return whether the tutorial of ``mode`` (a group's key) has been offered."""
        return mode in self.save.offered

    def begin(self, variant: str, mode: str) -> None:
        """Start the next game at ``variant``: they've said how to begin ``mode``.

        They aren't asked again about it, and no tutorial is put before them unasked.
        """
        self.save.taught = self.save.toured = True
        if not self.knows(mode):
            self.save.offered.append(mode)
        store(self.path, self.save)
        self.start = variant

    @property
    def holds(self) -> bool:
        """Return whether they play with the hold-to-open controls, not the standard ones."""
        return self.settings[CONTROLS] == HOLD_TO_OPEN

    @property
    def controls(self) -> Controls:
        """Return the controls they play with, on this screen."""
        touch = self.frame is not None and self.frame.touch
        return Controls.used(hold=self.holds, touch=touch)

    @property
    def progress(self) -> Progress:
        """Return the arcanist's experience and level."""
        return Progress(self.save.xp)

    def player(self, spec: GameSpec[Any]) -> Arcanist:
        """Return the arcanist: what they keep, and the controls they play with."""
        del spec
        return Arcanist(self.vaults, self.glass, self.controls)

    def variant(self, spec: GameSpec[Any]) -> str:
        """Return the size the title menu asked for, or the last picked; at first, the tutorial."""
        del spec
        if self.start is not None:
            chosen, self.start = self.start, None
        elif not self.save.taught:
            chosen = TUTORIAL
        else:
            chosen = self.save.size
        self.playing = chosen
        return chosen

    def remember_variant(self, spec: GameSpec[Any], variant: str) -> None:
        """Remember ``variant`` (a size and its mode) as the one picked; a lesson isn't kept.

        Picking anything means the tutorial's been offered: it isn't again.
        """
        if spec.variant_or_first(variant) != variant:
            return
        self.save.taught = True
        if lesson_of(variant) is None:
            self.save.size = variant
            if variant in CLASSIC:
                self.save.classic = variant
        store(self.path, self.save)
        self.playing = variant
        self.picking(variant)

    def records(self, spec: GameSpec[Any], variant: str) -> Board:
        """Return the fastest openings of ``variant`` (the size, in its mode): its top 10.

        A lesson keeps none, and nor does a run yet (:mod:`magicallocks.practice`).
        """
        del spec
        if is_practice(variant):
            return RecordBook().board(variant, RANKING)
        return self.save.records.board(board_key(variant), RANKING)

    def finished(self, spec: GameSpec[Any], game: ArcadeGame, variant: str) -> str:
        """Note a finished lock and write the save; return what to say about it.

        Practice isn't noted (:mod:`magicallocks.practice`), but a lesson's been taught.
        """
        del spec
        practice = practice_text(variant, game)
        if practice is not None:
            self.save.taught = True
            self.glass.settle()
            store(self.path, self.save)
            self.settled()
            return practice
        done = note(self.save, variant, game)
        store(self.path, self.save)
        self.changed()
        return finished_text(done)

    def collect(self, relics: Collection[str]) -> None:
        """Add the relics found in a vault to the arcanist's collection (saved, if any are new)."""
        new = [key for key in sorted(relics) if key not in self.save.relics]
        if new:
            self.save.relics.extend(new)
            store(self.path, self.save)

    def prize_earned(self, spec: GameSpec[Any]) -> str | None:
        """Keep no prizes: on its own, the game has none (its spec earns none)."""
        del spec
        return None

    def say(self, message: str) -> None:
        """Tell the player ``message``."""
        self.tell(message)
