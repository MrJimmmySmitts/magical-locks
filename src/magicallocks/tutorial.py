"""The guided tutorial: one set lock, taught a step at a time, then finished alone (no toolkit).

An 8 by 8 lock of nine traps, laid so each of the game's moves comes up in turn
from the first stone: dissipating a quiet stone opens a patch; a 1 beside it
touches a single charged stone, which must be its trap, to seal; and another 1 by
that trap then has the rest of its stones safe, to clear round it with a tap. The
board was dealt by :func:`~magicallocks.setting.set_traps` from that first stone,
so the rest opens by reasoning alone, as every lock does.
"""

from __future__ import annotations

from magicallocks.guided import Act, Lesson, Step

FIRST = (1, 6)  # the quiet stone the patch opens from
ONE = (1, 5)  # a 1 with a single charged stone round it
TRAP = (2, 4)  # that stone, its trap
CLEAR = (1, 3)  # a 1 by the same trap, with two more charged stones round it

TRAPS = frozenset({(0, 1), (2, 4), (3, 5), (5, 4), (6, 3), (6, 4), (6, 7), (7, 1), (7, 2)})
"""Where the nine traps are."""

TUTORIAL = Lesson(
    key="tutorial",
    label="Tutorial",
    columns=8,
    rows=8,
    trap_cells=TRAPS,
    steps=(
        Step(
            "Every stone of a lock holds arcane energy, and some hide traps."
            " Dissipate every stone that isn't a trap, and the lock opens."
        ),
        Step(
            "Your first stone is always safe, and opens a quiet patch. Press and hold"
            " this one to dissipate it.",
            frozenset({FIRST}),
            Act.DISSIPATE,
            FIRST,
        ),
        Step(
            "A number is how many traps touch that stone, counting all eight round it."
            " This 1 touches exactly one trap.",
            frozenset({ONE}),
        ),
        Step(
            "Only one charged stone touches this 1, so that stone must be the trap."
            " Tap it to seal it.",
            frozenset({ONE, TRAP}),
            Act.SEAL,
            TRAP,
        ),
        Step(
            "This 1 touches that sealed trap too, so its other stones are safe. Tap the 1"
            " to clear round it.",
            frozenset({CLEAR, TRAP, (2, 2), (2, 3)}),
            Act.CHORD,
            CLEAR,
        ),
        Step(
            "That's every move. A wrong seal comes off with another tap. Now open the"
            " rest of the lock yourself."
        ),
    ),
    finish="Hold to dissipate, tap to seal, and tap a number to clear round it.",
    done="The lock is open: you're ready for the trinket. Pick it from the sizes.",
)
"""The tutorial lesson."""
