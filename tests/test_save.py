"""Tests for the save: what's kept, where, and refusing a damaged or hostile one."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from recordkit.ranking import Ranking
from records_help import book
from savekit.check import DamagedError

from magicallocks.arcanist import Arcanist
from magicallocks.levels import closed
from magicallocks.lock import Size
from magicallocks.save import (
    MOST_BYTES,
    MOST_NUMBER,
    NAME,
    VERSION,
    Save,
    load,
    read,
    save_dir,
    store,
)


class SaveTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.path = Path(self._dir.name) / "locks" / NAME

    def write(self, data: object) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data), encoding="utf-8")


class SaveTests(SaveTestCase):
    def test_no_save_is_a_new_one(self) -> None:
        self.assertEqual(read(self.path), Save())
        self.assertEqual(load(self.path), (Save(), ""))

    def test_a_save_comes_back_as_it_was_kept(self) -> None:
        save = Save(42, "expert", book({"beginner": 41_250}), {"beginner": 5}, {"beginner": 3})
        store(self.path, save)
        self.assertEqual(read(self.path), save)
        self.assertFalse(self.path.with_name(NAME + ".partial").exists(), "written whole")
        kept = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(kept["version"], VERSION)
        self.assertEqual(
            kept["records"],
            {
                "beginner": {
                    "ranking": "fastest",
                    "entries": [{"score": 0, "seconds": 41.25, "won": True}],
                }
            },
        )
        self.assertNotIn("fastest", kept)

    def test_a_save_from_before_the_records_keeps_its_fastest_times(self) -> None:
        self.write({"version": VERSION, "fastest": {"beginner": 41_250, "vault.zen": 600_000}})
        records = read(self.path).records
        board = records.board("vault.zen", Ranking.FASTEST)
        self.assertEqual([(e.seconds, e.won, e.at) for e in board.entries], [(600.0, True, None)])
        self.assertEqual(set(records.boards), {"beginner", "vault.zen"})

    def test_each_size_in_each_mode_is_kept(self) -> None:
        save = Save(size="archive.zen", records=book({"archive.zen": 5, "beginner": 6}),
                    opened={"citadel.standard": 2})  # fmt: skip
        store(self.path, save)
        self.assertEqual(read(self.path), save)

    def test_a_save_from_before_the_trinket_keeps_every_size_it_had(self) -> None:
        # (as Magical Locks 0.5 wrote it, when levels opened sizes)
        self.write({
            "version": VERSION, "xp": 40, "size": "intermediate.zen",
            "records": {"intermediate.zen": {"ranking": "fastest", "entries": [
                {"score": 0, "seconds": 300.0, "won": True}]}},
            "played": {"beginner": 9, "intermediate.zen": 2},
            "opened": {"beginner": 6, "intermediate.zen": 1},
        })  # fmt: skip
        save = read(self.path)
        self.assertEqual(save.size, "intermediate.zen", "still where it was")
        arcanist = Arcanist(save.opened)
        opens = [size for size in Size if closed(size, arcanist) is None]
        why = "the padlock and chest were opened before; six padlocks don't open the coffer"
        self.assertEqual(opens, [Size.TRINKET, Size.PADLOCK, Size.CHEST, Size.ANCIENTS],
                         why)  # fmt: skip

    def test_the_new_sizes_are_kept_in_each_mode(self) -> None:
        save = Save(size="reliquary.zen", opened={"trinket": 1, "coffer.standard": 2,
                                                   "strongbox.zen": 3})  # fmt: skip
        store(self.path, save)
        self.assertEqual(read(self.path), save)
        self.assertEqual(Save().size, "trinket.standard", "a new arcanist starts small")

    def test_whether_the_tutorial_was_shown_is_kept(self) -> None:
        store(self.path, Save(taught=True))
        self.assertTrue(read(self.path).taught)
        self.write({"version": VERSION, "played": {"beginner": 2}})
        self.assertTrue(read(self.path).taught, "a player from before it isn't offered it")
        self.write({"version": VERSION, "played": {}})
        self.assertFalse(read(self.path).taught)

    def test_an_older_save_without_some_tables_still_reads(self) -> None:
        self.write({"version": VERSION, "xp": 5})
        self.assertEqual(read(self.path), Save(xp=5))


class HostileSaveTests(SaveTestCase):
    def test_damaged_or_hostile_saves_are_refused(self) -> None:
        good = {"version": VERSION, "xp": 1, "size": "beginner", "fastest": {}, "opened": {}}
        hostile: dict[str, object] = {
            "not a table": [1, 2, 3],
            "another version": {**good, "version": 99},
            "taught as words": {**good, "taught": "yes"},
            "no such size": {**good, "size": "vault'; DROP TABLE x;--"},
            "negative": {**good, "xp": -1},
            "huge": {**good, "xp": MOST_NUMBER + 1},
            "a fraction": {**good, "xp": 1.5},
            "a flag": {**good, "xp": True},
            "a string": {**good, "xp": "100"},
            "unknown size's time": {**good, "fastest": {"tetris": 1}},
            "a negative time": {**good, "fastest": {"beginner": -1}},
            "fastest not a table": {**good, "fastest": [1]},
            "records not a table": {**good, "records": [1]},
            "records of no such size": {**good, "records": {"tetris": {"ranking": "fastest"}}},
            "a record's time a word": {
                **good,
                "records": {"beginner": {"ranking": "fastest", "entries": [{"seconds": "x"}]}},
            },
            "too many records": {
                **good,
                "records": {"beginner": {"ranking": "fastest", "entries": [{}] * 11}},
            },
            "a long table": {**good, "played": {str(n): 1 for n in range(100)}},
            "no such mode": {**good, "size": "beginner.nightmare"},
            "a mode alone": {**good, "fastest": {".zen": 1}},
            "two modes": {**good, "opened": {"vault.zen.zen": 1}},
            "Hardcore spelt out": {**good, "played": {"vault.": 1}},
        }
        for what, data in hostile.items():
            with self.subTest(what):
                self.write(data)
                with self.assertRaises(DamagedError):
                    read(self.path)

    def test_not_json_too_big_or_not_text_is_refused(self) -> None:
        self.path.parent.mkdir(parents=True)
        for what, content in {
            "not JSON": b"{not json",
            "too big": b" " * (MOST_BYTES + 1),
            "not text": b"\xff\xfe\x00",
        }.items():
            with self.subTest(what):
                self.path.write_bytes(content)
                with self.assertRaises(DamagedError):
                    read(self.path)

    def test_a_damaged_save_is_put_aside_and_the_arcanist_starts_afresh(self) -> None:
        self.write({"version": VERSION, "xp": -5})
        save, problem = load(self.path)
        self.assertEqual(save, Save())
        self.assertIn("damaged", problem)
        aside = self.path.with_name(NAME + ".damaged")
        self.assertTrue(aside.exists(), "kept, not deleted")
        self.assertFalse(self.path.exists())


class SaveDirTests(unittest.TestCase):
    def test_where_it_is_kept(self) -> None:
        self.assertEqual(
            save_dir({"MAGICALLOCKS_HOME": "here", "APPDATA": "x"}, "win32"), Path("here")
        )
        self.assertEqual(
            save_dir({"FLET_APP_STORAGE_DATA": "/data/app"}, "linux"), Path("/data/app")
        )
        self.assertEqual(
            save_dir({"APPDATA": "C:/Users/a/AppData"}, "win32"),
            Path("C:/Users/a/AppData/MagicalLocks"),
        )
        self.assertEqual(
            save_dir({"XDG_DATA_HOME": "/home/a/data"}, "linux"),
            Path("/home/a/data/magicallocks"),
        )
        self.assertEqual(save_dir({}, "linux"), Path.home() / ".local" / "share" / "magicallocks")


if __name__ == "__main__":
    unittest.main()


class RelicSaveTests(unittest.TestCase):
    def test_the_relics_found_are_kept_and_an_older_save_has_none(self) -> None:
        save = Save(relics=["relic-02", "lore-11"])
        self.assertEqual(Save.from_dict(json.loads(json.dumps(save.to_dict()))).relics,
                         ["relic-02", "lore-11"])  # fmt: skip
        older = save.to_dict()
        del older["relics"]
        self.assertEqual(Save.from_dict(older).relics, [])

    def test_the_ways_offered_and_classics_size_are_kept_and_read_from_an_older_save(self) -> None:
        save = Save(size="hourglass.zen", classic="vault.zen", toured=True, offered=["vault"])
        back = Save.from_dict(save.to_dict())
        self.assertEqual((back.classic, back.offered), ("vault.zen", ["vault"]))
        older = {"version": 1, "size": "vault.zen", "toured": True}
        self.assertEqual(Save.from_dict(older).classic, "vault.zen")
        self.assertEqual(Save.from_dict(older).offered, ["classic"], "they've had that one")
        self.assertEqual(Save.from_dict(older | {"size": "hourglass"}).classic, "trinket.standard")
        for wrong in ({"offered": ["snake"]}, {"offered": ["vault"] * 9}, {"offered": "vault"},
                      {"classic": "ancients.zen"}, {"classic": "'; DROP TABLE"}):  # fmt: skip
            with self.subTest(wrong), self.assertRaises(DamagedError):
                Save.from_dict(older | wrong)

    def test_relics_that_arent_real_are_refused(self) -> None:
        for relics in (["relic-99"], ["'; DROP TABLE relics; --"], "relic-01", [1],
                       ["relic-01"] * 100):  # fmt: skip
            with self.subTest(relics=relics), self.assertRaises(DamagedError):
                Save.from_dict({**Save().to_dict(), "relics": relics})
