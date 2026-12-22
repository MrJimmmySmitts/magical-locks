"""Tests for the keeper: a finished lock noted, the words, and what the screens are given."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from arcadekit.core import STEP as TICK
from arcadeshell.records import record_text
from records_help import book, times

from magicallocks.keeper import Keeper
from magicallocks.ledger import note
from magicallocks.levels import make_lock
from magicallocks.lock import Lock, Size
from magicallocks.modes import Mode
from magicallocks.palette import DARK
from magicallocks.progress import STEP, TOP, XP, Progress, xp_for
from magicallocks.save import NAME, Save, read
from magicallocks.spec import SPEC
from magicallocks.tutorial import TUTORIAL
from magicallocks.words import arcanist_text, finished_text, record_lines

PADLOCK, CHEST = Size.PADLOCK.key, Size.CHEST.key  # (Hardcore: as before modes)
PADLOCK_ZEN, PADLOCK_STANDARD = f"{PADLOCK}.zen", f"{PADLOCK}.standard"


def finished(
    seconds: float, *, won: bool = True, size: Size = Size.PADLOCK, mode: Mode = Mode.HARDCORE
) -> Lock:
    """Return a lock of ``size`` played for ``seconds``, opened (or sprung)."""
    game = Lock(1, size, mode=mode)
    game.start()
    game.ticks = round(seconds / TICK)
    game.won = won
    game.end()
    return game


class LedgerTests(unittest.TestCase):
    def test_an_opened_lock_notes_its_time_and_experience(self) -> None:
        save = Save()
        done = note(save, PADLOCK, finished(41.25))
        self.assertTrue(done.new_best, "a first opening")
        self.assertEqual((done.xp, save.xp), (XP[Size.PADLOCK], XP[Size.PADLOCK]))
        self.assertEqual(times(save), {PADLOCK: 41_250})
        self.assertEqual((save.played, save.opened), ({PADLOCK: 1}, {PADLOCK: 1}))
        slower = note(save, PADLOCK, finished(50))
        self.assertFalse(slower.new_best)
        self.assertEqual(slower.fastest_before, 41.25)
        self.assertEqual(times(save), {PADLOCK: 41_250}, "the fastest is kept")
        faster = note(save, PADLOCK, finished(30))
        self.assertTrue(faster.new_best)
        self.assertEqual(times(save), {PADLOCK: 30_000})

    def test_a_sprung_trap_teaches_nothing(self) -> None:
        save = Save()
        done = note(save, CHEST, finished(5, won=False, size=Size.CHEST))
        self.assertEqual((done.opened, done.xp, done.new_best, save.xp), (False, 0, False, 0))
        self.assertEqual((save.played, save.opened, times(save)), ({CHEST: 1}, {}, {}))

    def test_each_mode_keeps_its_own_fastest_and_zen_teaches_half(self) -> None:
        save = Save(records=book({PADLOCK: 20_000}))
        zen = note(save, PADLOCK_ZEN, finished(30, mode=Mode.ZEN))
        self.assertTrue(zen.new_best, "Hardcore's time is Hardcore's")
        self.assertEqual(zen.xp, 1, "half the padlock's, at least 1")
        door = note(save, "expert.zen", finished(30, size=Size.DOOR, mode=Mode.ZEN))
        self.assertEqual(door.xp, XP[Size.DOOR] // 2)
        standard = note(save, PADLOCK_STANDARD, finished(25, mode=Mode.STANDARD))
        self.assertEqual(standard.xp, XP[Size.PADLOCK])
        expected = {PADLOCK: 20_000, PADLOCK_ZEN: 30_000, "expert.zen": 30_000}
        self.assertEqual(times(save), {**expected, PADLOCK_STANDARD: 25_000})
        odd = note(save, "beginner.nightmare", finished(10, mode=Mode.STANDARD))
        self.assertEqual(odd.mode, Mode.STANDARD, "an unknown mode is counted as Standard")
        self.assertNotIn("beginner.nightmare", save.played)


class WordsTests(unittest.TestCase):
    def test_what_a_finished_lock_says(self) -> None:
        save = Save(xp=STEP - 1)
        first = finished_text(note(save, PADLOCK, finished(65)))
        opened = "The padlock opens in 1:05, your fastest in Hardcore yet! +1 XP."
        self.assertEqual(first, f"{opened} The arcanist reached level 2!")
        later = finished_text(note(save, PADLOCK, finished(70)))
        self.assertEqual(
            later, "The padlock opens in 1:10. Your fastest in Hardcore is 1:05. +1 XP."
        )
        sprung = finished_text(note(save, PADLOCK, finished(3, won=False)))
        self.assertEqual(sprung, "A trap went off: the lock stays shut.")
        spent = finished_text(note(save, PADLOCK_STANDARD,
                                   finished(3, won=False, mode=Mode.STANDARD)))  # fmt: skip
        self.assertEqual(spent, "A trap took the last life: the lock stays shut.")

    def test_the_clear_that_opens_the_next_size_says_so(self) -> None:
        save = Save(opened={PADLOCK: 8, PADLOCK_ZEN: 1})
        said = finished_text(note(save, PADLOCK, finished(20)))
        self.assertTrue(said.endswith(" The coffer can be opened now."), said)
        again = finished_text(note(save, PADLOCK, finished(20)))
        self.assertNotIn("can be opened now", again, "only the once")
        save = Save(xp=xp_for(3) - 1)
        said = finished_text(note(save, PADLOCK, finished(20)))
        self.assertTrue(said.endswith("The arcanist reached level 3!"), "a level opens nothing")

    def test_the_arcanist_and_the_records(self) -> None:
        self.assertEqual(arcanist_text(Progress(STEP + 1)), f"Arcanist 2 · 1/{2 * STEP} XP")
        self.assertIn("every lock", arcanist_text(Progress(xp_for(TOP))))
        save = Save(records=book({PADLOCK: 61_000, PADLOCK_ZEN: 50_000}),
                    opened={PADLOCK: 9, PADLOCK_ZEN: 1})  # fmt: skip
        lines = record_lines(save)
        self.assertEqual(lines[0], "Trinket: none opened yet")
        self.assertEqual(lines[1], "Padlock: 10 opened, fastest: Zen 0:50, Hardcore 1:01")
        self.assertEqual(lines[2], "Coffer: none opened yet")
        self.assertEqual(lines[3], "Chest: opens after 8 more coffers")
        self.assertEqual(lines[4], "Strongbox: opens after 6 more chests")
        self.assertEqual(lines[-1], "Locks opened in all: 10")


class KeeperTests(unittest.TestCase):
    def setUp(self) -> None:
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.path = Path(self._dir.name) / NAME
        self.told: list[str] = []
        self.changes = 0

        def changed() -> None:
            self.changes += 1

        self.keeper = Keeper(self.path, DARK, self.told.append, changed)

    def test_it_gives_the_screens_the_arcanist_the_size_and_the_fastest(self) -> None:
        self.assertEqual(self.keeper.player(SPEC).clears, {})
        self.assertEqual(self.keeper.variant(SPEC), "tutorial.standard", "the first time")
        records = self.keeper.records(SPEC, PADLOCK)
        self.assertIsNone(records.best)
        self.assertEqual(record_text(records, 0), "–")
        self.assertIs(self.keeper.colours, DARK)
        self.assertIsNone(self.keeper.prize_earned(SPEC), "no prizes on its own")

    def test_a_size_picked_is_remembered_and_a_strange_one_is_not(self) -> None:
        self.keeper.remember_variant(SPEC, f"{CHEST}.zen")
        self.assertEqual(read(self.path).size, f"{CHEST}.zen")
        self.keeper.remember_variant(SPEC, CHEST)  # Hardcore
        self.assertEqual(read(self.path).size, CHEST)
        for strange in ("tetris", "beginner.nightmare", "tetris.zen"):
            self.keeper.remember_variant(SPEC, strange)
            self.assertEqual(read(self.path).size, CHEST, strange)

    def test_a_finished_lock_is_written_at_once_and_said(self) -> None:
        self.keeper.save.xp = STEP - 1
        said = self.keeper.finished(SPEC, finished(12), PADLOCK)
        self.assertIn("your fastest in Hardcore yet!", said)
        self.assertIn("level 2", said)
        self.assertEqual(self.changes, 1)
        self.assertEqual(times(read(self.path)), {PADLOCK: 12_000})
        self.assertEqual(self.keeper.player(SPEC).clears, {PADLOCK: 1})
        best = self.keeper.records(SPEC, PADLOCK).best
        self.assertEqual(best.seconds if best is not None else None, 12.0)
        self.assertEqual(note(self.keeper.save, PADLOCK, finished(20)).place, 2, "its 2nd fastest")
        self.keeper.say("hello")
        self.assertEqual(self.told, ["hello"])

    def test_the_tutorial_is_offered_until_anything_is_picked(self) -> None:
        self.assertEqual(self.keeper.variant(SPEC), "tutorial.standard")
        self.keeper.remember_variant(SPEC, "tutorial.standard")
        kept = read(self.path)
        self.assertTrue(kept.taught)
        self.assertEqual(kept.size, "trinket.standard", "a lesson isn't kept as the size")
        self.assertEqual(self.keeper.variant(SPEC), "trinket.standard", "offered once")

    def test_a_run_is_remembered_but_not_noted_yet(self) -> None:
        self.keeper.remember_variant(SPEC, "hourglass.standard")
        run = make_lock(1, "hourglass.standard")
        run.point(105.5, 105.5)
        run.end()
        self.assertEqual(self.keeper.finished(SPEC, run, "hourglass.standard"),
                         "Out of sand · 0 sectors · level 1.")  # fmt: skip
        self.assertEqual(self.keeper.records(SPEC, "hourglass.standard").entries, ())
        kept = read(self.path)
        self.assertEqual((kept.size, kept.played), ("hourglass.standard", {}))
        self.assertEqual(
            Keeper(self.path, DARK, self.told.append).variant(SPEC),
            "hourglass.standard",
            "opened there again",
        )

    def test_a_lesson_counts_for_nothing_but_says_its_done(self) -> None:
        game = make_lock(1, "tutorial.standard")
        game.won = True
        said = self.keeper.finished(SPEC, game, "tutorial.standard")
        self.assertEqual(said, TUTORIAL.done)
        kept = read(self.path)
        self.assertEqual((kept.played, kept.opened, kept.xp), ({}, {}, 0))
        self.assertTrue(kept.taught)
        self.assertIsNone(self.keeper.records(SPEC, "tutorial.standard").best)
        self.assertEqual(self.keeper.finished(SPEC, make_lock(1, "tutorial"), "tutorial"), "")

    def test_a_damaged_save_is_said_and_set_aside(self) -> None:
        self.path.write_text("{oops", encoding="utf-8")
        Keeper(self.path, DARK, self.told.append)
        self.assertIn("damaged", self.told[-1])


if __name__ == "__main__":
    unittest.main()
