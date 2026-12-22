"""What the practice lock says: what a move did and why, and a move to try (no toolkit).

Every word comes from the lock in front of the player: :func:`because` puts a
:class:`~magicallocks.reasoning.Proof` into words, and :func:`advise` finds the next move the
numbers prove. The words here are the only ones a lesson's card shows.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass

from magicallocks.lock import Cell, Lock
from magicallocks.reasoning import Proof, proofs

WELCOME = "Some of these stones hide traps. Open every stone that isn't a trap to win."
BEGIN = "Press and hold any stone to open it. The first is always safe."
FIRST_OPENED = (
    "No traps touch the stone you opened, so the ones round it opened too. A number is how"
    " many traps touch that stone, corners too."
)
BLANK = "Safe, and no traps touch it, so the stones round it opened too."
TRAP = "That was a trap! In a real lock it costs a life. Here it's marked for you."
UNPROVEN_MARK = "You marked it as a trap. No number proves that yet, so it's a guess."
MARK_OFF = "The mark is off, so you can open that stone again."
MARKED_HELD = "A marked stone won't open, so it can't go off by accident. Tap it to unmark it."
SHOWN = "That one is known to be a trap, so its mark stays on."
WRONG_MARK = "The lit mark is on a safe stone. Click or tap it to take it off."
WRONG_CLEAR = "A trap went off, as a mark round that number was wrong."
NEW_PART = "Nothing's left to work out here. Press and hold a lit stone to begin another part."
ALL_DONE = "There's nothing left to open round that number."
ON_YOUR_OWN = "You know every move now. Carry on, or ask to be shown one."
DONE = "The lock is open: you're ready for the trinket. Pick it from the sizes."


@dataclass(frozen=True)
class Advice:
    """A move to try: the ``words``, the stones to ``light``, and the ``numbers`` that prove it."""

    words: str
    light: frozenset[Cell]
    numbers: frozenset[Cell] = frozenset()


def because(game: Lock, proof: Proof) -> str:
    """Return why ``proof`` holds, as a sentence about the lit numbers."""
    one = len(proof.cells) == 1
    if proof.other is not None:
        if proof.trap:
            ending = "so its own stone is a trap" if one else "so its own stones are traps"
            return f"One lit number needs more traps than the two share, {ending}."
        return "The lit numbers share all their traps, so what only one of them touches is safe."
    count = game.energy(proof.number)
    if not proof.trap:
        if count == 0:
            return "The lit stone has no number, so no traps touch it."
        found = {1: "The trap", 2: "Both traps"}.get(count, f"All {count} traps")
        verb = "is" if count == 1 else "are"
        return f"{found} round this {count} {verb} found, so its other stones are safe."
    charged = sum(1 for cell in game.counted(proof.number) if cell not in game.dissipated)
    if charged > count:  # (some of them known to be safe)
        sure = {1: "can be a trap, so it is", 2: "can be traps, so both are"}
        ending = sure.get(count, "can be traps, so all are")
        return f"Only {_stones(count)} round this {count} {ending}."
    ending = {1: "so it's a trap", 2: "so both are traps"}.get(count, "so they're all traps")
    unopened = f"{count} unopened stone{'' if count == 1 else 's'}"
    return f"This {count} touches only {unopened}, {ending}."


def advise(game: Lock, near: Cell, shown: Collection[Cell]) -> Advice | None:
    """Return the next move the numbers prove, nearest ``near`` (``None``: there's none)."""
    for proof in proofs(game, near, shown):
        if proof.trap:
            left = proof.cells - game.seals
            if left:
                what = "it" if len(left) == 1 else "each"
                words = f"{because(game, proof)} Click or tap {what} to mark it."
                return Advice(words, left, proof.numbers)
            continue
        wrong = proof.cells & game.seals
        if wrong:
            return Advice(f"{because(game, proof)} Tap the lit mark to take it off.", wrong,
                          proof.numbers)  # fmt: skip
        if proof.other is None and game.energy(proof.number):
            how = f"Click or tap the {game.energy(proof.number)} to open the rest."
        else:
            how = "Press and hold to open " + ("it." if len(proof.cells) == 1 else "each.")
        return Advice(f"{because(game, proof)} {how}", proof.cells, proof.numbers)
    return None


def opened_text(count: int, proof: Proof | None) -> str:
    """Return what's said of a stone opened that shows ``count`` (``proof``: what proved it)."""
    if count == 0:
        return BLANK
    touching = "1 trap touches" if count == 1 else f"{count} traps touch"
    luck = "" if proof is not None else " Lucky, though: no number had proved it."
    return f"Safe: {touching} it.{luck}"


def cleared_text(count: int, opened: int) -> str:
    """Return what's said when touching the number ``count`` opened ``opened`` stones."""
    marked = "Its trap was" if count == 1 else f"Its {count} traps were"
    return f"{marked} marked, so touching the {count} opened the rest: {_stones(opened)} at once."


def too_few_text(count: int, marked: int) -> str:
    """Return what's said when the number ``count`` has only ``marked`` stones round it."""
    first = "its trap" if count == 1 else f"its {count} traps"
    return f"Mark {first} first: then that {count} opens the rest. {marked} marked so far."


def _stones(count: int) -> str:
    return "1 stone" if count == 1 else f"{count} stones"
