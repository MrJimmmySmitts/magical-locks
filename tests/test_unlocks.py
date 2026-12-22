"""The shards and unlocks between runs of The Hourglass: the rules, and keeping them."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from arcadekit.core import STEPS_A_SECOND
from arcadeshell.play import Play
from savekit.check import DamagedError
from test_hourglass import RIGHT, clear, touch

from magicallocks import unlocks as un
from magicallocks.glasskeep import GlassKeeper, SavedGlass
from magicallocks.hourglass import LIVES, START_SECONDS, Run
from magicallocks.jewelbox import JewelBox
from magicallocks.keeper import Keeper
from magicallocks.palette import DARK
from magicallocks.runcharms import CHARMS
from magicallocks.save import NAME, Save, read
from magicallocks.spec import SPEC
from magicallocks.unlocks import COSTS, HOLDS, UNLOCKS, Glass


class GlassTests(unittest.TestCase):
    def test_the_costs_are_pinned_and_come_to_335(self) -> None:
        self.assertEqual(COSTS, {"longer": (5, 20, 45), "sight": (5, 15, 30),
                                 "pocket": (15, 30), "heart": (30, 80),
                                 "card": (60,)})  # fmt: skip
        self.assertEqual(sum(sum(costs) for costs in COSTS.values()), 335)
        self.assertEqual({unlock.key: unlock.most for unlock in UNLOCKS},
                         {key: len(costs) for key, costs in COSTS.items()})  # fmt: skip

    def test_shards_fill_one_crystal_after_another(self) -> None:
        glass = Glass(earned=20)
        self.assertEqual(glass.filling(un.LONGER), (0, 5))
        self.assertEqual([glass.fill(un.LONGER, 3), glass.times(un.LONGER)], [3, 0])
        self.assertEqual([glass.fill(un.LONGER, 4), glass.times(un.LONGER)], [4, 1])
        self.assertEqual(glass.crystals(un.LONGER), ((5, 5), (2, 20), (0, 45)))
        self.assertEqual((glass.fill(un.LONGER, 99), glass.shards), (13, 0), "all there are")

    def test_no_more_goes_in_than_there_is_room_for_and_nothing_comes_out(self) -> None:
        glass = Glass(100)
        self.assertEqual((glass.fill(un.CARD, 99), glass.times(un.CARD)), (60, 1))
        self.assertIsNone(glass.filling(un.CARD))
        self.assertEqual((glass.fill(un.CARD, 1), glass.fill(un.SIGHT, -5)), (0, 0))
        self.assertEqual((glass.fill("nonsense", 5), glass.shards), (0, 40))

    def test_what_is_kept_is_taken_within_what_they_hold_and_never_owes(self) -> None:
        glass = Glass(3, {un.CARD: 999, "gone": 2, un.HEART: -1})
        self.assertEqual((glass.shards, glass.filled), (0, {un.CARD: 60}))


class StartTests(unittest.TestCase):
    def test_nothing_unlocked_is_a_run_as_it_was(self) -> None:
        plain, none = Run(7), Run(7, Glass())
        self.assertEqual((plain.sand, plain.lives, plain.cards), (none.sand, none.lives, 3))
        self.assertEqual(sum(plain.pouch.held.values()), 0)

    def test_each_unlock_starts_a_run_better(self) -> None:
        run = Run(7, Glass(0, HOLDS))
        self.assertEqual(run.seconds_left, START_SECONDS + 30)
        self.assertEqual((run.lives, run.most_lives), (LIVES + 2, LIVES + 2))
        self.assertEqual([run.pouch.held[charm] for charm in CHARMS], [1, 1, 0])
        touch(run)
        self.assertEqual(len(run.locked), 3, "three traps found")
        clear(run)
        found = len(run.locked)
        clear(run, RIGHT)
        self.assertEqual(len(run.locked), found, "in the first sector only")
        self.assertEqual(len(run.offered), 4)
        self.assertEqual(run.sand % STEPS_A_SECOND, 0)


class KeeperTests(unittest.TestCase):
    def setUp(self) -> None:
        self.save = Save()
        self.writes = 0
        self.glass = GlassKeeper(SavedGlass(self.save, self.written))

    def written(self) -> None:
        self.writes += 1

    def test_a_run_pays_as_it_is_settled_and_never_twice(self) -> None:
        run = self.glass.run(7)
        clear(run)
        self.assertEqual(self.save.shards, 0)
        self.glass.settle()
        self.glass.settle()
        self.assertEqual((self.save.shards, self.writes), (1, 1))
        clear(run, RIGHT)
        self.glass.run(8)
        self.assertEqual(self.save.shards, 2, "a run left for another still pays")

    def test_a_run_made_only_to_look_at_takes_nothing_from_the_one_in_play(self) -> None:
        run = self.glass.run(7)
        self.glass.run(0)
        clear(run)
        self.glass.settle()
        self.assertEqual(self.save.shards, 1)

    def test_shards_not_kept_are_tried_again(self) -> None:
        class Refuses(SavedGlass):
            refuse = True

            def earn(self, shards: int) -> bool:
                return not self.refuse and super().earn(shards)

        access = Refuses(self.save, self.written)
        keeper = GlassKeeper(access)
        clear(keeper.run(7))
        keeper.settle()
        self.assertEqual((self.save.shards, keeper.changes), (0, 0))
        access.refuse = False
        keeper.settle()
        self.assertEqual((self.save.shards, keeper.changes), (1, 1))

    def test_what_is_poured_is_kept_once_as_the_box_closes(self) -> None:
        self.save.shards = 5
        clear(self.glass.run(7))
        box = JewelBox(self.glass)
        self.assertEqual((box.picked.key, box.glass.shards), (un.LONGER, 6), "this run's too")
        for _ in range(3):
            box.pour(1)
        self.assertEqual((box.fits, self.save.crystals), (2, {}))
        box.pour(99)
        self.assertEqual(box.glass.times(un.LONGER), 1, "no further than the crystal")
        box.pick(un.SIGHT)
        self.assertEqual(box.fits, 1)
        box.pour(1)
        writes = self.writes
        self.assertTrue(box.close(), "one was filled")
        self.assertFalse(box.close(), "and it's kept once")
        self.assertEqual(self.save.crystals, {un.LONGER: 5, un.SIGHT: 1})
        self.assertEqual(self.writes, writes + 2)
        self.assertEqual(self.glass.run(8).seconds_left, START_SECONDS + 10)

    def test_a_crystal_only_part_filled_unlocks_nothing_yet(self) -> None:
        self.save.shards = 4
        box = JewelBox(self.glass)
        box.pour(4)
        self.assertFalse(box.close())
        self.assertEqual(self.save.crystals, {un.LONGER: 4})
        self.assertEqual(self.glass.run(8).seconds_left, START_SECONDS)


class SaveTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / NAME

    def test_the_game_keeps_each_shard_at_once_and_plays_with_what_is_bought(self) -> None:
        keeper = Keeper(self.path, DARK, lambda _said: None)
        play = Play(SPEC, 7, "hourglass.standard", keeper.player(SPEC))
        assert isinstance(play.game, Run)
        clear(play.game)
        self.assertEqual(read(self.path).shards, 1, "saved with the sector")
        keeper.save.shards = 30
        self.assertTrue(keeper.glass.fill(un.HEART, 30))
        again = Keeper(self.path, DARK, lambda _said: None)
        play = Play(SPEC, 7, "hourglass.standard", again.player(SPEC))
        assert isinstance(play.game, Run)
        self.assertEqual(play.game.lives, LIVES + 1)

    def test_a_run_ends_saying_its_shards(self) -> None:
        keeper = Keeper(self.path, DARK, lambda _said: None)
        play = Play(SPEC, 7, "hourglass.standard", keeper.player(SPEC))
        assert isinstance(play.game, Run)
        clear(play.game)
        play.game.end()
        said = keeper.finished(SPEC, play.game, play.variant)
        self.assertEqual(said, "Out of sand · 1 sector · level 1. 1 shard earned.")
        self.assertEqual(keeper.save.shards, 1, "once")

    def test_a_save_from_before_has_none_and_one_of_another_shape_is_refused(self) -> None:
        old = Save().to_dict()
        for key in ("shards", "crystals"):
            del old[key]
        self.assertEqual((Save.from_dict(old).shards, Save.from_dict(old).crystals), (0, {}))
        kept = Save(shards=9, crystals={un.SIGHT: 7})
        self.assertEqual(Save.from_dict(json.loads(json.dumps(kept.to_dict()))), kept)
        wrongs: tuple[dict[str, object], ...] = (
            {"shards": -1},
            {"shards": "9"},
            {"shards": 10**13},
            {"crystals": []},
            {"crystals": {"x'; DROP TABLE": 1}},
            {"crystals": {un.CARD: -1}},
            {"crystals": {un.CARD: 1.5}},
        )
        for wrong in wrongs:
            with self.subTest(wrong=wrong), self.assertRaises(DamagedError):
                Save.from_dict({**Save().to_dict(), **wrong})


if __name__ == "__main__":
    unittest.main()
