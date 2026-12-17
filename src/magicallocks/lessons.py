"""The lessons, by key: the guided tutorial (and the basics to come) (no toolkit).

They come first in the list of sizes (:data:`LESSON_VARIANTS`), so a player who's
never picked one starts at the tutorial. A lesson's variant is its key joined with
a mode, as a size's is, but the mode changes nothing: a lesson never ends in a
loss, keeps no records and opens no size.
"""

from __future__ import annotations

from magicallocks.guided import Lesson
from magicallocks.modes import size_key
from magicallocks.tutorial import TUTORIAL

LESSONS: dict[str, Lesson] = {lesson.key: lesson for lesson in (TUTORIAL,)}
"""Every lesson, by key, in the order they're listed."""
LESSON_VARIANTS = tuple((lesson.key, lesson.label) for lesson in LESSONS.values())
"""(key, name) for each lesson, listed before the sizes."""


def lesson_of(variant: str) -> Lesson | None:
    """Return the lesson ``variant`` is (``None``: it's a size)."""
    return LESSONS.get(size_key(variant))
