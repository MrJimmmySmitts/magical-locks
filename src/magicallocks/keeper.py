"""The game on its own, as arcadeshell's screens see it: a :class:`Keeper` (no toolkit).

It's the ``GameHost`` both screens are given: the arcanist (the locks they've
opened, which open bigger ones), the size and mode last picked, the
records in that mode (a top 10 of the fastest openings), and each finished lock
noted in the save
(:mod:`magicallocks.save`), which is written at once. What it says goes to
``tell`` (the screen's status bar, or a message on the phone).
"""

from __future__ import annotations

from collections.abc import Callable, Collection
from pathlib import Path
from typing import TYPE_CHECKING, Any

from arcadeshell.spec import join_variant
from recordkit.book import RecordBook

from magicallocks.arcanist import Arcanist
from magicallocks.finds import Kind
from magicallocks.ledger import RANKING, board_key, note
from magicallocks.lessons import LESSONS, lesson_of
from magicallocks.modes import Mode
from magicallocks.progress import Progress
from magicallocks.save import load, store
from magicallocks.vault import Vault
from magicallocks.vaultkeep import VaultFiles
from magicallocks.vaultwords import NOT_USED, SCRYING
from magicallocks.words import finished_text

if TYPE_CHECKING:
    from arcadekit.core import ArcadeGame
    from arcadeshell.spec import GameSpec
    from recordkit.board import Board
    from sketchkit.palette import Palette


def abandonable(game: ArcadeGame | None) -> bool:
    """Return whether ``game`` is a vault in play, which the arcanist may abandon."""
    return isinstance(game, Vault) and game.closed is None and not game.over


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

    @property
    def progress(self) -> Progress:
        """Return the arcanist's experience and level."""
        return Progress(self.save.xp)

    def player(self, spec: GameSpec[Any]) -> Arcanist:
        """Return the arcanist: the locks they've opened, by size and mode, and their vaults."""
        del spec
        return Arcanist(dict(self.save.opened), self.vaults)

    def variant(self, spec: GameSpec[Any]) -> str:
        """Return the size and mode last picked; the first time, the tutorial."""
        del spec
        if not self.save.taught:
            return join_variant(next(iter(LESSONS)), Mode.STANDARD.key)
        return self.save.size

    def remember_variant(self, spec: GameSpec[Any], variant: str) -> None:
        """Remember ``variant`` (a size and its mode) as the one picked; a lesson isn't kept.

        Picking anything means the tutorial's been offered: it isn't again.
        """
        if spec.variant_or_first(variant) != variant:
            return
        self.save.taught = True
        if lesson_of(variant) is None:
            self.save.size = variant
        store(self.path, self.save)

    def records(self, spec: GameSpec[Any], variant: str) -> Board:
        """Return the fastest openings of ``variant`` (the size, in its mode): its top 10.

        A lesson keeps none.
        """
        del spec
        if lesson_of(variant) is not None:
            return RecordBook().board(variant, RANKING)
        return self.save.records.board(board_key(variant), RANKING)

    def finished(self, spec: GameSpec[Any], game: ArcadeGame, variant: str) -> str:
        """Note a finished lock and write the save; return what to say about it.

        A lesson isn't noted (it counts for nothing), but it's been taught.
        """
        del spec
        lesson = lesson_of(variant)
        if lesson is not None:
            self.save.taught = True
            store(self.path, self.save)
            return lesson.done if game.won else ""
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

    def use_charm(self, game: ArcadeGame | None, kind: Kind) -> str:
        """Use a charm of ``kind`` in ``game``, if it's a vault in play; return what to say.

        A ward or a heart says so over the stones when it's used (nothing to say
        here); a scrying stone held up says to touch a stone.
        """
        if not isinstance(game, Vault) or not abandonable(game):
            return ""
        if kind is Kind.SCRY:
            return SCRYING if game.hold_scrying() else NOT_USED[kind]
        used = game.raise_ward() if kind is Kind.WARD else game.mend()
        return "" if used else NOT_USED[kind]

    def abandon_vault(self, game: ArcadeGame | None) -> bool:
        """Abandon ``game``, if it's a vault in play: it's no longer kept, and its file goes.

        Return whether it was one (a new game then begins a new vault).
        """
        if not isinstance(game, Vault) or not abandonable(game):
            return False
        game.forget()
        self.vaults.forget(game.mode)
        return True

    def prize_earned(self, spec: GameSpec[Any]) -> str | None:
        """Keep no prizes: on its own, the game has none (its spec earns none)."""
        del spec
        return None

    def say(self, message: str) -> None:
        """Tell the player ``message``."""
        self.tell(message)
