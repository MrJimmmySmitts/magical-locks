"""What the pointer is told as it rests on something in the lock: the tooltips (no toolkit).

Only what's in sight is told, never whether a stone is safe. The stones say what they are and
what a click does where a player begins (a lesson, and the smallest lock); on bigger ones that
would only be in the way. A vault's marked sectors and covered zones say what they are on any.
"""

from __future__ import annotations

from magicallocks.guided import GuidedLock
from magicallocks.lock import Cell, Lock, Size
from magicallocks.runes import TELLS
from magicallocks.vault import Vault
from magicallocks.walled import WalledLesson

TRAPS_TIP = "The active traps here: all of them, less the stones you've sealed"
LIVES_TIP = "How many more traps you can set off. ∞: as many as you like"
FIRST = "Click any stone to open it\nThe first is always safe"
UNOPENED = "Not open yet\nClick to seal it if it's a trap, or hold the click to open it"
SEALED = "Sealed: it can't go off\nClick to take the seal off"
BLANK = "No traps touch this stone"
COVERED = "Clear a zone beside this one to reach it"
COVERED_PART = "Clear the part beside this one to reach it"
LOCKED = "Locked: its key is hidden somewhere in the vault"
GUARDIAN = "Guardian · more traps than most, but clearing it gives three charms"


def stone_tip(game: Lock, x: float, y: float) -> str:
    """Return what to tell of the stone at (``x``, ``y``) in ``game`` (``""``: nothing)."""
    cell = (int(x), int(y))
    size = game.size
    if not (0 <= x < size.columns and 0 <= y < size.rows) or game.over or game.closed is not None:
        return ""
    if isinstance(game, Vault):
        return _vault_tip(game, cell)
    if isinstance(game, WalledLesson) and game.part_of(cell) not in game.uncovered:
        return COVERED_PART
    if isinstance(game, GuidedLock) or size is Size.TRINKET:
        return _plain_tip(game, cell)
    return ""


def _plain_tip(game: Lock, cell: Cell) -> str:
    if game.mistake is not None:
        return ""
    if not game.armed_at(cell):
        return FIRST
    if cell in game.seals:
        return SEALED
    if cell not in game.dissipated:
        return UNOPENED
    count = game.energy(cell)
    if count == 0:
        return BLANK
    if count == 1:
        return "1 trap touches this stone, corners too\nSeal it, then click here to open the rest"
    return (
        f"{count} traps touch this stone, corners too\nSeal them, then click here to open the rest"
    )


def _vault_tip(vault: Vault, cell: Cell) -> str:
    zone = vault.zone_of(cell)
    if vault.is_covered(zone):
        return LOCKED if vault.hoard.sealed(zone) else COVERED
    sector = vault.sectors.of(cell)
    if sector in vault.solved:
        return ""
    if sector in vault.hoard.layout.guardians:
        return GUARDIAN
    rule = vault.rule_at(cell)
    return "" if rule is None else TELLS[rule]
