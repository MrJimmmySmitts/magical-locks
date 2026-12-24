"""The play recorder (tools/recording.py): what it says differs, and what it leaves out."""

from __future__ import annotations

import sys
import unittest
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import recording  # noqa: E402 - from tools/, found just above


def line(*, play: str = "walks", look: str = "blue") -> str:
    """Two seconds of the same thing, but for its last step."""

    def scene() -> Iterator[str | recording.Look]:
        for step in range(recording.STEPS * 2):
            last = step == recording.STEPS * 2 - 1
            yield recording.Look(look if last else "blue")
            yield play if last else "walks"

    return recording.fingerprints(scene)


class RecordingTests(unittest.TestCase):
    def test_the_same_play_is_the_same(self) -> None:
        self.assertEqual(recording.difference(line(), line()), "")

    def test_it_says_what_differs_and_from_when(self) -> None:
        self.assertEqual(
            recording.difference(line(), line(play="runs")), "plays differently in second 2"
        )
        self.assertEqual(
            recording.difference(line(), line(look="red")), "looks differently in second 2"
        )

    def test_a_scene_new_or_gone_is_told_of(self) -> None:
        found = recording.compared(
            {"old": line(), "kept": line()}, {"kept": line(), "new": line()}
        )
        self.assertEqual(found, ["old: gone", "new: new"])

    def test_where_the_game_is_kept_makes_no_difference(self) -> None:
        here = repr(str(ROOT / "art.png"))
        self.assertEqual(line(look=here), line(look=here.replace(recording.HERE, "")))


if __name__ == "__main__":
    unittest.main()
