"""The game on its own, as arcadeshell's screens see it: a :class:`Keeper` (no toolkit).

It's the ``GameHost`` both screens are given: the arcanist's level from their
experience (and the sizes they've opened), the size and mode last picked, the
records in that mode (a top 10 of the fastest openings), and each finished lock
noted in the save
(:mod:`magicallocks.save`), which is written at once. What it says goes to
``tell`` (the screen's status bar, or a message on the phone).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from magicallocks.arcanist import Arcanist
from magicallocks.ledger import RANKING, board_key, note
from magicallocks.progress import Progress
from magicallocks.save import load, store
from magicallocks.words import finished_text

if TYPE_CHECKING:
    from arcadekit.core import ArcadeGame
    from arcadeshell.spec import GameSpec
    from recordkit.board import Board
    from sketchkit.palette import Palette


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

    @property
    def progress(self) -> Progress:
        """Return the arcanist's experience and level."""
        return Progress(self.save.xp)

    def player(self, spec: GameSpec[Any]) -> Arcanist:
        """Return the arcanist: their level, and the sizes they've opened."""
        del spec
        return Arcanist(self.progress.level, frozenset(self.save.records.boards))

    def variant(self, spec: GameSpec[Any]) -> str:
        """Return the size and mode last picked."""
        del spec
        return self.save.size

    def remember_variant(self, spec: GameSpec[Any], variant: str) -> None:
        """Remember ``variant`` (a size and its mode) as the one picked."""
        if spec.variant_or_first(variant) == variant:
            self.save.size = variant
            store(self.path, self.save)

    def records(self, spec: GameSpec[Any], variant: str) -> Board:
        """Return the fastest openings of ``variant`` (the size, in its mode): its top 10."""
        del spec
        return self.save.records.board(board_key(variant), RANKING)

    def finished(self, spec: GameSpec[Any], game: ArcadeGame, variant: str) -> str:
        """Note a finished lock and write the save; return what to say about it."""
        del spec
        done = note(self.save, variant, game)
        store(self.path, self.save)
        self.changed()
        return finished_text(done)

    def prize_earned(self, spec: GameSpec[Any]) -> str | None:
        """Keep no prizes: on its own, the game has none (its spec earns none)."""
        del spec
        return None

    def say(self, message: str) -> None:
        """Tell the player ``message``."""
        self.tell(message)
