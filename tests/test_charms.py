"""The charms themselves: actions, the same ones for a tutorial as for what it teaches."""

from __future__ import annotations

import unittest
from unittest import mock

from arcadekit.actions import Action
from test_finds import touched

from magicallocks import zonecharms
from magicallocks.charms import Scry
from magicallocks.finds import CHARMS as KINDS
from magicallocks.finds import Kind
from magicallocks.lessons import VAULT_LESSON
from magicallocks.runcharms import CHARMS, RUN_CHARMS, Charm
from magicallocks.vaultlesson import GIVEN, KEPT, USED, PracticeVault
from magicallocks.vaultnews import Event, ZoneNews
from magicallocks.zonecharms import VAULT_CHARMS


class CharmTests(unittest.TestCase):
    def test_every_charm_is_an_action_with_its_words_in_the_order_of_its_button(self) -> None:
        self.assertEqual((tuple(RUN_CHARMS), tuple(VAULT_CHARMS)), (CHARMS, KINDS))
        for kind, charm in (*RUN_CHARMS.items(), *VAULT_CHARMS.items()):
            with self.subTest(charm=charm.name):
                self.assertIsInstance(charm, Action)
                self.assertEqual(charm.key, kind.value)
                self.assertTrue(charm.name and charm.tip and charm.button)
        self.assertTrue(all(charm.kept for charm in VAULT_CHARMS.values()))

    def test_a_run_and_a_vault_have_the_same_scrying_stone(self) -> None:
        self.assertIs(type(RUN_CHARMS[Charm.SCRY]), Scry)
        self.assertIs(type(VAULT_CHARMS[Kind.SCRY]), Scry)

    def test_the_tutorial_says_something_of_each_charm_it_gives(self) -> None:
        kinds = {kind for kind, _said, _next in GIVEN}
        self.assertEqual(set(USED), kinds)
        self.assertEqual(set(KEPT), kinds - {Kind.HEART}, "a heart always has a use there")

    def test_a_rod_looks_for_its_trap_only_once(self) -> None:
        # (It reads every number of the zone: twice would be felt on a phone.)
        vault = touched()
        vault.hoard.charms[Kind.DOWSE] = 1
        lesson = PracticeVault(2, VAULT_LESSON)
        lesson.point(2.5, 2.5, alt=False)
        lesson.charms[Kind.DOWSE] = 1
        for game in (vault, lesson):
            look = mock.Mock(side_effect=zonecharms.nearest_trap)
            with mock.patch.object(zonecharms, "nearest_trap", look):
                game.use(Kind.DOWSE)
            self.assertEqual(look.call_count, 1)

    def test_a_charm_used_is_kept_with_the_vault_at_the_next_step(self) -> None:
        for kind in (Kind.WARD, Kind.HEART, Kind.DOWSE):
            with self.subTest(kind=kind):
                vault = touched()
                vault.kept()
                vault.hoard.charms[kind] = 1
                self.assertTrue(vault.use(kind))
                self.assertEqual(vault.altered, {vault.here})
                vault.step()
                self.assertEqual(vault.altered, set(), "kept")

    def test_scrying_a_zone_not_dealt_or_with_nothing_left_changes_nothing_kept(self) -> None:
        vault = touched()
        vault.hoard.charms[Kind.SCRY] = 1
        for trap in list(vault.traps):
            vault.lock_trap(trap)
        vault.kept()
        vault.use(Kind.SCRY)
        vault.point(vault.touched[0] + 0.5, vault.touched[1] + 0.5, alt=False)
        news = vault.news
        assert isinstance(news, ZoneNews)
        self.assertEqual((news.event, vault.altered), (Event.NONE_SCRIED, set()))


if __name__ == "__main__":
    unittest.main()
