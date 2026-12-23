"""What the practice lock says: what a move did and why, and a move to try (no toolkit).

Two rules keep it plain. A trap is *active* until it's *sealed*. And a stone is named by how
it's shown: "the stone you touched" is ringed in the words' own colour, "the ringed 2" is a
number that proves something (a box round it shows the stones it touches), and "the glowing
stones" are the ones it's about (:mod:`magicallocks.drawing.guided`).

:func:`reason` puts a :class:`~magicallocks.reasoning.Proof` into words, and :func:`advise`
finds the next move the numbers prove. They have marks for how to open and
seal a stone, filled in for the controls in use (:mod:`magicallocks.controls`).
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass

from magicallocks.controls import OPEN, SEAL, TOUCH
from magicallocks.lock import Cell, Lock
from magicallocks.reasoning import Proof, proofs

WELCOME = (
    "Some of these stones hide active traps. Seal the traps so they can't go off, and open every"
    " safe stone to win."
)
BEGIN = f"{OPEN} any stone to open it. The first is always safe."
FIRST_OPENED = (
    "No traps touch the stone you opened, so those round it opened too. Each number counts the"
    " traps touching it."
)
BLANK = "Safe. No traps touch the stone you opened, so the stones round it opened too."
CROSS_BLANK = (
    "Safe. No traps are straight beside the stone you opened, so the stones there opened too."
)
TRAP = (
    "That trap was active, so it went off! In a real lock that costs a life. It's sealed for"
    " you now."
)
UNPROVEN_SEAL = (
    "Sealed, but that's a guess: no number shows yet that the stone you touched is a trap."
)
SEALED = "Sealed: the trap you touched can't go off now."
IT_WAS = ", so the stone you touched was a trap. It can't go off now."
"""How a right seal's explanation ends."""
NEEDS_NO_SEAL = "The stone you touched is safe, so it needs no seal."
UNSEALED = "You took the seal off. If that stone hides a trap, it's active again."
SEALED_HELD = (
    f"The stone you touched is sealed, so it can't open or go off. {SEAL} it to take the seal off."
)
SHOWN = "The trap you touched is sealed for good, so it can't go off."
WRONG_SEAL = f"The glowing seal is on a safe stone. {SEAL} it to take the seal off."
WRONG_CLEAR = (
    "The trap ringed here was still active, and it went off: a seal round that number was on the"
    " wrong stone."
)
NEW_PART = f"Nothing's left to work out here. {OPEN} a glowing stone to begin another part."
ALL_DONE = "Every stone round the number you touched is already open or sealed."
ON_YOUR_OWN = "You know every move now. Carry on, or ask to be shown one."
DONE = "The lock is open, and you know the moves. The Vault is next, or pick a size from the list."


@dataclass(frozen=True)
class Advice:
    """A move to try: the ``words``, the stones to ``light``, and the ``numbers`` that prove it."""

    words: str
    light: frozenset[Cell]
    numbers: frozenset[Cell] = frozenset()


def reason(game: Lock, proof: Proof) -> str:
    """Return why ``proof`` holds, as the start of a sentence: what follows is the caller's."""
    count = game.energy(proof.number)
    if proof.other is not None:
        if not proof.trap:
            return (
                "The two ringed numbers have as many traps left to find as each other, all among"
                " the stones they share"
            )
        more, other = len(proof.cells), game.energy(proof.other)
        one = f"One ringed {count}" if count == other else f"The ringed {count}"
        than = "the other" if count == other else f"the ringed {other}"
        return (
            f"{one} has {more} more trap{'' if more == 1 else 's'} left to find than {than}, and"
            f" only {_stones(more)} can hide {'it' if more == 1 else 'them'}"
        )
    cross = straight(game, proof.number)
    if count == 0:
        return f"No traps {'are straight beside' if cross else 'touch'} the ringed stone"
    touches = f"The ringed {count} {_touches(cross)} {_traps(count)}"
    beside = "straight beside" if cross else "round"
    around = list(game.counted(proof.number))
    if not proof.trap:
        sealed = sum(1 for cell in around if cell in game.seals and cell in game.traps)
        state = "sealed" if sealed == count else "found"
        them = {1: "it's", 2: "both are"}.get(count, "all are")
        return f"{touches}, and {them} already {state}"
    unopened = sum(1 for cell in around if cell not in game.dissipated)
    if unopened > count:  # (some of them known to be safe)
        return (
            f"{touches}, and other numbers show all but {count} of the stones {beside} it are safe"
        )
    return f"{touches}, and only {_stones(count)} {beside} it {_is(count)} unopened"


def advise(game: Lock, near: Cell, shown: Collection[Cell]) -> Advice | None:
    """Return the next move the numbers prove, nearest ``near`` (``None``: there's none)."""
    for proof in proofs(game, near, shown):
        why = reason(game, proof)
        if proof.trap:
            left = proof.cells - game.seals
            if left:
                return Advice(f"{why}{_still_active(game, proof, left)}", left, proof.numbers)
            continue
        wrong = proof.cells & game.seals
        if wrong:
            return unseal(game, proof, wrong)
        count = game.energy(proof.number)
        one = len(proof.cells) == 1
        if proof.other is None and count:
            how = f"{TOUCH} the ringed {count} to open the glowing stone{'' if one else 's'}."
        else:
            how = f"{OPEN} {'it' if one else 'each one'} to open it."
        return Advice(f"{why}, so {_glowing(proof.cells)} safe. {how}", proof.cells, proof.numbers)
    return None


def unseal(game: Lock, proof: Proof, wrong: frozenset[Cell]) -> Advice:
    """Return the move that takes the seals off ``wrong``, stones ``proof`` shows are safe."""
    words = f"{reason(game, proof)}, so {_glowing(wrong)} safe. {SEAL} to take the seal off."
    return Advice(words, wrong, proof.numbers)


def _still_active(game: Lock, proof: Proof, left: frozenset[Cell]) -> str:
    """Return the end of the sentence: which traps are still active, and to seal them."""
    all_of_them = len(proof.cells) if proof.other is not None else game.energy(proof.number)
    sealed = all_of_them - len(left)
    active = "an active trap" if len(left) == 1 else "active traps"
    how = f"{SEAL} {'it' if len(left) == 1 else 'each one'} to seal it."
    if sealed:
        glowing = _glowing(left)
        return f". {glowing[0].upper()}{glowing[1:]} still {active}. {how}"
    return f", so {_glowing(left)} {active}. {how}"


def opened_text(game: Lock, cell: Cell, proof: Proof | None) -> str:
    """Return what's said of ``cell``, opened safely (``proof``: what had proved it)."""
    count = game.energy(cell)
    if count == 0:
        return CROSS_BLANK if straight(game, cell) else BLANK
    luck = "" if proof is not None else " That was luck, though: no number had shown it was safe."
    touches = _touches(straight(game, cell))
    return f"Safe. The {count} you opened {touches} {tally(game, cell)}.{luck}"


def cleared_text(count: int, opened: int) -> str:
    """Return what's said when touching the number ``count`` opened ``opened`` stones."""
    sealed = {1: "The 1 trap", 2: "Both traps"}.get(count, f"All {count} traps")
    return (
        f"{sealed} round the {count} you touched {_is(count)} sealed, so the rest round it"
        f" {'was' if opened == 1 else 'were'} safe: {_stones(opened)} opened at once."
    )


def too_few_text(game: Lock, cell: Cell) -> str:
    """Return what's said when the number on ``cell`` still has active traps round it."""
    count = game.energy(cell)
    return (
        f"The {count} you touched {_touches(straight(game, cell))} {tally(game, cell)}. Seal"
        f" {'it' if count == 1 else 'them all'}, then touch the {count} to open the rest."
    )


def tally(game: Lock, cell: Cell) -> str:
    """Return the traps the number on ``cell`` counts: how many are sealed, and still active."""
    count = game.energy(cell)
    sealed = min(sum(1 for near in game.counted(cell) if near in game.seals), count)
    if not sealed:
        return _active(count)
    if sealed == count:
        return f"{count} sealed trap{'' if count == 1 else 's'}"
    return f"{count} traps: {sealed} sealed, {count - sealed} still active"


def straight(game: Lock, cell: Cell) -> bool:
    """Return whether ``cell``'s number counts only the stones straight beside it (a Cross's)."""
    return set(game.counted(cell)) < set(game.neighbours(cell))


def _touches(cross: bool) -> str:
    return "counts" if cross else "touches"


def _glowing(cells: Collection[Cell]) -> str:
    """Return the lit ``cells`` as the start of what's said of them."""
    if len(cells) == 1:
        return "the glowing stone is"
    return "both glowing stones are" if len(cells) == 2 else "the glowing stones are"


def _active(count: int) -> str:
    return f"{count} active trap{'' if count == 1 else 's'}"


def _traps(count: int) -> str:
    return "1 trap" if count == 1 else f"{count} traps"


def _stones(count: int) -> str:
    return "1 stone" if count == 1 else f"{count} stones"


def _is(count: int) -> str:
    return "is" if count == 1 else "are"
