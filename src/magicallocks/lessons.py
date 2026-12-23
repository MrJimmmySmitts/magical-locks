"""The lessons, by key: a practice lock for each way to play (no toolkit).

They come first in the list of sizes (:data:`LESSON_VARIANTS`), so a player who's
never picked one starts at the tutorial. A lesson's variant is its key joined with
a mode, as a size's is, but the mode changes nothing: a lesson never ends in a
loss, keeps no records.
"""

from __future__ import annotations

from magicallocks import coach, coachmodes
from magicallocks.controls import Controls
from magicallocks.guided import GuidedLock, Lesson
from magicallocks.modes import size_key
from magicallocks.runlesson import PracticeRun
from magicallocks.vaultlesson import PracticeVault

TUTORIAL = Lesson("tutorial", "Tutorial", columns=8, rows=8, traps=9, done=coach.DONE)
"""Classic's: a small lock that explains each move as it's made."""
VAULT_LESSON = Lesson("vault-tutorial", "Vault tutorial", columns=10, rows=10, traps=16,
                      done=coachmodes.VAULT_DONE, sector=5)  # fmt: skip
"""The Vault's: two small zones, with charms to use and a rune, Cross."""
HOURGLASS_LESSON = Lesson("hourglass-tutorial", "Hourglass tutorial", columns=10, rows=10,
                          traps=16, done=coachmodes.RUN_DONE, sector=5)  # fmt: skip
"""The Hourglass's: four small sectors against the sand."""
LESSONS: dict[str, Lesson] = {
    lesson.key: lesson for lesson in (TUTORIAL, VAULT_LESSON, HOURGLASS_LESSON)
}
"""Every lesson, by key, in the order they're listed."""
LESSON_VARIANTS = tuple((lesson.key, lesson.label) for lesson in LESSONS.values())
"""(key, name) for each lesson, listed before the sizes."""


def lesson_of(variant: str) -> Lesson | None:
    """Return the lesson ``variant`` is (``None``: it's a size)."""
    return LESSONS.get(size_key(variant))


def make_lesson(seed: int, lesson: Lesson, controls: Controls) -> GuidedLock:
    """Return ``lesson``'s practice lock, in the words of the player's ``controls``."""
    kinds = {VAULT_LESSON.key: PracticeVault, HOURGLASS_LESSON.key: PracticeRun}
    game = kinds.get(lesson.key, GuidedLock)(seed, lesson)
    game.controls = controls
    return game
