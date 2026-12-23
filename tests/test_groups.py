"""What there is to play, picked first (The Vault, first), and the difficulties' list."""

from __future__ import annotations

import unittest

from arcadeshell.groups import GroupPicks

from magicallocks.app import APP
from magicallocks.lock import SIZES, Size
from magicallocks.modes import MODES
from magicallocks.spec import SPEC


class GroupTests(unittest.TestCase):
    def test_every_variant_is_in_one_group_and_the_vault_has_its_own(self) -> None:
        self.assertEqual([group.key for group in SPEC.groups], ["vault", "hourglass", "classic"])
        vault, hourglass, classic = SPEC.groups
        self.assertEqual((classic.name, vault.name), ("Classic", "The Vault"))
        self.assertEqual(vault.variants, ("vault-tutorial", Size.ANCIENTS.key))
        self.assertEqual(hourglass.variants, ("hourglass-tutorial", "hourglass"))
        listed = [key for key, _name in SPEC.variants]
        self.assertEqual(
            sorted(classic.variants + vault.variants + hourglass.variants), sorted(listed)
        )
        self.assertEqual(classic.variants[1:], tuple(key for key, _name in SIZES)[:-1])

    def test_classic_opens_at_the_trinket_and_a_new_player_at_the_lesson(self) -> None:
        self.assertEqual(GroupPicks(SPEC.groups).variant_in("classic"), Size.TRINKET.key)
        self.assertEqual(SPEC.first_variant(), "tutorial.standard")

    def test_the_vault_and_the_hourglass_open_at_the_real_thing_not_their_tutorial(self) -> None:
        picks = GroupPicks(SPEC.groups)
        self.assertEqual(picks.variant_in("vault"), Size.ANCIENTS.key)
        self.assertEqual(picks.variant_in("hourglass"), "hourglass")

    def test_the_game_alone_has_no_list_of_modes_and_an_app_holding_it_does(self) -> None:
        self.assertFalse(APP.spec.lists_groups, "the title menu has them")
        self.assertTrue(SPEC.lists_groups)

    def test_the_modes_are_a_list_of_difficulties_standard_first(self) -> None:
        self.assertEqual(SPEC.mode_label, "Difficulty")
        self.assertEqual([name for _key, name in MODES], ["Standard", "Zen", "Hardcore"])


if __name__ == "__main__":
    unittest.main()
