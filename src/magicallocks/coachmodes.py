"""What the tutorials of The Vault and The Hourglass say of what's particular to each.

What a touch did is the practice lock's to say (:mod:`magicallocks.coach`); these are for what
only that mode has, said as it first happens. (No toolkit.)
"""

from __future__ import annotations

from magicallocks.controls import OPEN

VAULT_WELCOME = (
    "The Vault is one huge lock, walled into zones. This small one has two, and the lower stays"
    " covered until you clear the upper."
)
VAULT_BEGIN = f"{OPEN} any stone in the upper zone."
VAULT_FIRST = (
    "A zone is split into sectors, two here. Seal the active traps and open"
    " every safe stone in one to clear it."
    " The lives above are this zone's: each has its own."
)
VAULT_DONE = (
    "That's a vault cleared! The real one has 81 zones, kept as you play. It has more runes,"
    " and Guardians, keys and relics: the Compendium button tells of each. Pick Vault of the"
    " Ancients from the list to begin."
)
ROD = (
    "Sector cleared, so its traps are sealed for you. Every sector gives a charm: this one is a"
    " dowsing rod."
)
ROD_NEXT = (
    "It finds a trap your numbers already prove. Open some of the next sector, then press Dowse,"
    " under the lock."
)
ROD_USED = "The rod sealed the ringed trap: one the numbers had already proved."
ROD_KEPT = (
    "The numbers don't prove another active trap here yet, so you keep the rod. Open more first."
)
WARD = "Zone cleared! That uncovers the zones beside it. It gave you another charm: a ward."
WARD_NEXT = (
    "A ward soaks up the next trap in its zone. Open a stone in the lower zone, then press Ward."
)
WARD_USED = "The ward is up: the next active trap to go off in this zone costs no life."
WARD_KEPT = "This zone needs no ward now, so you keep it."
WARDED = (
    "The ringed trap was active, but the ward soaked it up: no life lost. The ward is used up."
)
HEART = (
    "Sector cleared, and it gave you a heart. In the real vault, the outlined sectors give three."
)
HEART_NEXT = "Press Heart whenever you'd like another life here, then finish the last sector."
HEART_USED = "The heart gave this zone another life."
CROSS = (
    "This sector is marked with a rune: Cross. Its numbers count only the four stones straight"
    " beside them. Corners don't count."
)
CROSS_NEXT = "Show me a move draws boxes round the stones a number counts."
COVERED = "That part is still covered. Clear the one beside it first."

RUN_WELCOME = (
    "The Hourglass is a run against the clock. You start in one sector, and clearing it uncovers"
    " those beside it."
)
RUN_BEGIN = f"{OPEN} any stone in the open sector to start the sand."
RUN_FIRST = (
    "The sand is falling: the time above is all you have left. Clear this sector to turn some"
    " back. In here, the sand waits while you read."
)
CHOICE = "More traps turn back more sand. Pick either one, and open any stone in it."
PICKED = "Upgrade taken: it lasts until the run ends, and each new level offers another."
RUN_DONE = (
    "That's how a run goes! A real one has no last sector. Each you clear is a shard: the Shards"
    " button pours them into crystals, for a better start. Pick The Hourglass from the list to"
    " begin."
)
SAND_OUT = "The sand ran out. In a real run it would end here; in here, you get more."
FOUND = "The charm found the ringed trap and sealed it for you."
NOTHING = "There's no active trap for it to find yet, so you keep it. Open some stones first."
STOPPED = "The stopwatch stopped the sand for a while: a good time to think."


def vault_trap_text(lives: int) -> str:
    """Return what's said as a trap takes a life from a zone with ``lives`` left (0: refilled)."""
    if lives == 0:
        return (
            "The ringed trap was active, and took this zone's last life. In the real"
            " vault the whole zone would start again; in here, its lives are refilled."
        )
    return (
        f"The ringed trap was active, and cost this zone a life: {_lives(lives)} left. In the"
        " real vault, its uncleared sectors would start again too."
    )


def run_trap_text(lives: int) -> str:
    """Return what's said as a trap takes a life from a run with ``lives`` left (0: refilled)."""
    if lives == 0:
        return (
            "The ringed trap was active, and took your last life. In a real run it would end"
            " here; in here, your lives are refilled."
        )
    return (
        f"The ringed trap was active, and cost a life: {_lives(lives)} left. It's sealed now,"
        " and the run goes on."
    )


def cleared_text(seconds: int, charm: str) -> str:
    """Return what's said as a run's sector turns back ``seconds`` and gives ``charm``."""
    return f"Sector cleared: {seconds} seconds of sand turned back, and a charm, {charm}."


def charm_text(name: str, tip: str) -> str:
    """Return how to use the charm whose button says ``name`` and does ``tip``."""
    return f"{name}, under the lock: {tip[0].lower()}{tip[1:]}."


def _lives(count: int) -> str:
    return "1 life" if count == 1 else f"{count} lives"
