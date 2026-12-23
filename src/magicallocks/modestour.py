"""The tour of the modes: a spotlight on each way to play, on a sample of it (no toolkit).

An app holding the game takes it before the first lock; the game on its own asks a new
player how they'd like to begin instead (:mod:`magicallocks.title`), and takes the tour only
when asked for (:mod:`magicallocks.replay`). arcadeshell runs
it (:mod:`arcadeshell.tour`): :func:`modes_tour` gives the stops, what each says, and a lock
of its kind partly opened, so there's something to see. The samples are nobody's: none is
kept, and none pays anything.
"""

from __future__ import annotations

from arcadeshell.spec import join_variant
from arcadeshell.tour import GameStop, GameTour, Part, Stop

from magicallocks.arcanist import Arcanist
from magicallocks.hourglass import HOURGLASS
from magicallocks.lock import Cell, Lock, Size
from magicallocks.modes import Mode

LESSON_NEXT = " Next, the Tutorial lock shows you the moves."
"""Added to the last stop when the tutorial follows."""

PICKING = Stop(
    "modes",
    "Three ways to play",
    "Pick what to play from this list: The Vault, The Hourglass or Classic. Here's a look at"
    " each.",
)
CLASSIC = Stop(
    "classic",
    "Classic",
    "One lock at a time, in any of twelve sizes, from a small trinket to an archive of twelve"
    " thousand stones.",
)
VAULT = Stop(
    "vault",
    "The Vault",
    "One huge lock to come back to, kept as you play. It's walled into zones, each with its own"
    " lives. Clear a zone to uncover those beside it, and find charms and relics on the way.",
)
RUN = Stop(
    "hourglass",
    "The Hourglass",
    "A run against the clock, outward from the middle. Each sector you clear turns back some"
    " sand, and each new level offers an upgrade. It ends with your last life or the last"
    " grain.",
)
DIFFICULTY = Stop(
    "difficulty",
    "Difficulty",
    "For The Vault and Classic. Standard gives you five lives, Zen never runs out, and in"
    " Hardcore the first trap ends it.",
)


def modes_tour(*, lesson_next: bool = False, listed: bool = True) -> GameTour:
    """Return the tour; its last stop says so if the tutorial lock is next.

    Without the modes ``listed`` by the play (:mod:`magicallocks.modemenu` has them), it
    begins at the first of them.
    """
    last = DIFFICULTY
    if lesson_next:
        last = Stop(last.key, last.title, last.text + LESSON_NEXT)
    standard = Mode.STANDARD.key
    classic = join_variant(Size.TRINKET.key, standard)
    picking = (GameStop(PICKING, Part.GROUPS, classic, part_opened),) if listed else ()
    return GameTour(
        (
            *picking,
            GameStop(VAULT, Part.PLAY, join_variant(Size.ANCIENTS.key, standard), sector_opened),
            GameStop(RUN, Part.PLAY, join_variant(HOURGLASS.key, standard), sector_opened),
            GameStop(CLASSIC, Part.PLAY, classic, part_opened),
            GameStop(last, Part.MODES, classic, part_opened),
        ),
        Arcanist(),
    )


def part_opened(lock: Lock) -> None:
    """Open a patch in the middle of ``lock``, and seal the traps its numbers touch."""
    lock.dissipate(_middle(lock))
    _seal_beside(lock)


def sector_opened(lock: Lock) -> None:
    """Clear the middle sector of ``lock``, and see that one beside it is begun too."""
    middle = _middle(lock)
    lock.dissipate(middle)
    sector = lock.sectors.of(middle)
    for cell in lock.sectors.cells(sector):
        if cell not in lock.traps:
            lock.dissipate(cell)
    beside = (middle[0] + lock.sectors.side, middle[1])
    if not lock.armed_at(beside):  # (a run's: not dealt yet, so the first touch is safe)
        lock.dissipate(beside)
    _seal_beside(lock)


def _middle(lock: Lock) -> Cell:
    return lock.size.columns // 2, lock.size.rows // 2


def _seal_beside(lock: Lock) -> None:
    """Seal each trap that touches three or more open stones: those a player finds first."""
    for trap in lock.traps - lock.seals:
        if sum(1 for cell in lock.neighbours(trap) if cell in lock.dissipated) >= 3:
            lock.seal(trap)
