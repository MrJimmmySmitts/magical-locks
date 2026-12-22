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
- :data:`RELICS`: the relics a vault holds, by key.

The vault's buttons beside the title are each toolkit's:
:class:`magicallocks.desktop.vaultbar.VaultButtons` (Qt) and
:class:`magicallocks.phone.vaultbar.VaultButtons` (Flet). ``tests/test_embed.py``
checks that none of these brings in the standalone app.
"""

from __future__ import annotations

from magicallocks.arcanist import Arcanist, VaultKeeping
from magicallocks.lessons import lesson_of
from magicallocks.levels import make_lock
from magicallocks.lock import Closed, Lock
from magicallocks.modes import Mode
from magicallocks.practice import practice_text
from magicallocks.relics import BY_KEY as RELICS
from magicallocks.spec import SPEC
from magicallocks.vault import Vault
from magicallocks.vaultform import from_form, to_form
from magicallocks.vaultuse import picked

__all__ = [
    "RELICS",
    "SPEC",
    "Arcanist",
    "Closed",
    "Lock",
    "Mode",
    "Vault",
    "VaultKeeping",
    "from_form",
    "lesson_of",
    "make_lock",
    "picked",
    "practice_text",
    "to_form",
]
