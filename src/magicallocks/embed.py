"""Magical Locks inside another app (Number Go Up): everything it takes, in one place (no toolkit).

The game itself, without the title menu, the settings, the standalone save or its
keeper (:mod:`magicallocks.app`): the host app keeps its own player, save and menus.

- :data:`SPEC`: the game, for arcadeshell's screens.
- :class:`Arcanist` (who plays: the locks opened, by size and mode) and
  :class:`VaultKeeping` (how the host keeps a vault, for the arcanist to hold).
- :class:`Vault`, :func:`to_form` and :func:`from_form`: a vault and its kept form,
  which the host stores and reads back (checked as hostile).
- :class:`Lock`, :class:`Closed`, :func:`make_lock`, :class:`Mode`, :func:`lesson_of`
  and :func:`picked`: a lock, why one is shut, the modes, the lesson, and whether the
  vault is the size picked.
- :func:`practice_text`: what to say of a game that's noted nowhere (a lesson, a run).
- :func:`modes_tour`: the spotlight tour of the modes, for arcadeshell to take.
- :data:`RELICS`: the relics a vault holds, by key.
- :class:`GlassKeeper` (The Hourglass's shards and crystals, over the host's own
  :class:`~magicallocks.glasskeep.GlassAccess`) and :class:`Glass` (what an arcanist has).

The buttons beside the title are each toolkit's: the vault's in
:mod:`magicallocks.desktop.vaultbar` (Qt) and :mod:`magicallocks.phone.vaultbar` (Flet), and
the jewellery box's in ``glassbar`` beside each. ``tests/test_embed.py``
checks that none of these brings in the standalone app.
"""

from __future__ import annotations

from magicallocks.arcanist import Arcanist, VaultKeeping
from magicallocks.glasskeep import GlassKeeper
from magicallocks.lessons import lesson_of
from magicallocks.levels import make_lock
from magicallocks.lock import Closed, Lock
from magicallocks.modes import Mode
from magicallocks.modestour import modes_tour
from magicallocks.practice import practice_text
from magicallocks.relics import BY_KEY as RELICS
from magicallocks.spec import SPEC
from magicallocks.unlocks import Glass
from magicallocks.vault import Vault
from magicallocks.vaultform import from_form, to_form
from magicallocks.vaultuse import picked

__all__ = [
    "RELICS",
    "SPEC",
    "Arcanist",
    "Closed",
    "Glass",
    "GlassKeeper",
    "Lock",
    "Mode",
    "Vault",
    "VaultKeeping",
    "from_form",
    "lesson_of",
    "make_lock",
    "modes_tour",
    "picked",
    "practice_text",
    "to_form",
]
