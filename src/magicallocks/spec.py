"""The locks as arcadeshell's screens show them: :data:`SPEC` (no toolkit).

One :class:`~arcadeshell.spec.GameSpec` for the desktop and the phone: the tutorial,
the twelve sizes, the Vault of the Ancients and The Hourglass (each in its group), the
three difficulties, the lives left, the charms to use, the drawing and its map (a
screen of its own, behind the Map button), clicks and taps, and how to play. An app that
brings the game into its own (with its own key, name or arcanist) makes a copy
with :func:`dataclasses.replace`. It's played with the standard controls;
:func:`with_controls` gives it with either (:mod:`magicallocks.controls`).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from arcadeshell.groups import VariantGroup
from arcadeshell.spec import GameSpec

from magicallocks.controls import OPEN, SEAL, TOUCH, Controls
from magicallocks.drawing.dress import dressed
from magicallocks.drawing.guided import distant, draw
from magicallocks.drawing.lock import RIM, lives_text, traps_left
from magicallocks.drawing.zones import overview
from magicallocks.handling import choose, offer, tools, use_tool
from magicallocks.hourglass import HOURGLASS, Run
from magicallocks.lessons import HOURGLASS_LESSON, LESSON_VARIANTS, TUTORIAL, VAULT_LESSON
from magicallocks.levels import make_lock
from magicallocks.lock import SIZES, Lock, Size
from magicallocks.modes import DIFFICULTY, MODES
from magicallocks.runes import DEALT, TELLS
from magicallocks.runlesson import PracticeRun
from magicallocks.words import says

CONTROLS = (
    f"{OPEN} to open a stone  ·  {SEAL} to seal a trap  ·  {TOUCH} a number to open the rest"
    " round it  ·  drag to move, scroll to zoom  ·  M: the map"
)
"""How to play, on the desktop (marks and all: :meth:`~magicallocks.controls.Controls.put`)."""
TOUCH_HELP = (
    "New to it? The Vault, The Hourglass and Classic each have a tutorial, first in their list:"
    " a practice lock that explains each move you make.",
    "Some of the lock's stones hide traps. Open every stone that isn't a trap, and the lock"
    " is open.",
    "A number is how many traps are round that stone.",
    "Your first tap is always safe, and opens a patch of stones; no lock needs a guess.",
    f"After that, {OPEN} a stone to open it.",
    f"A trap is active until you seal it: {SEAL} a stone to seal it, and again to take the seal"
    " off. A sealed trap can't go off.",
    f"{TOUCH} a number to open the other stones round it, once at least that many are sealed.",
    "Drag to move round the lock, and pinch to zoom. Map shows the whole lock: tap a place"
    " to go there.",
    "Stones can be tapped once they're big enough: zoom in if it says so.",
    "The sanctum and bigger are in sectors: clear one and its traps are shown and sealed.",
    "The Vault of the Ancients is a long game in walled zones: clear a zone to uncover the"
    " zones beside it. Each zone has its own lives; lose them and only that zone starts again.",
    "Every sector cleared in the vault gives a charm. The buttons under the lock show how many"
    " you carry: tap one to use it.",
    "In the vault, a sector outlined in red is a Guardian: more traps, but three charms, and"
    " perhaps a relic. One outlined in violet has a rune, and gives three charms too:",
    *(TELLS[rule] for rule in DEALT),
    "The Hourglass is a run against the clock, outward from the middle. Clear a sector to turn"
    " sand back and uncover the four beside it. Further out they hold more traps, and turn"
    " back more. A trap costs a life. The run ends with the last life or the last grain.",
    "In a run, every sector cleared gives a charm to use from the buttons under the lock, and"
    " each level a pick of three upgrades: the sand stands still while you choose.",
    "Standard: five lives. A trap costs one and resets the lock: cleared sectors stay, the"
    " rest are dealt afresh, and your next tap opens a patch again.",
    "When a trap goes off, play stops (the clock too) to show the mistake: the trap, every"
    " other trap, and any wrong seal crossed out. Tap to carry on.",
    "Zen: the same, with no end of lives. Hardcore: one trap and the lock stays shut.",
)
"""How to play, on the phone (marks and all)."""

VARIANTS = (*LESSON_VARIANTS, *SIZES, (HOURGLASS.key, HOURGLASS.label))
GROUPS = (
    VariantGroup(
        "vault", "The Vault", (VAULT_LESSON.key, Size.ANCIENTS.key), first=Size.ANCIENTS.key
    ),
    VariantGroup(
        "hourglass",
        HOURGLASS.label,
        (HOURGLASS_LESSON.key, HOURGLASS.key),
        first=HOURGLASS.key,
        modes=False,
    ),
    VariantGroup(
        "classic",
        "Classic",
        (TUTORIAL.key, *(key for key, _name in SIZES if key != Size.ANCIENTS.key)),
        first=Size.TRINKET.key,
    ),
)
"""What there is to play, picked first: the Vault of the Ancients, a run of The Hourglass (which
has no difficulties), or a lock of a size."""


def time_shown(game: Lock) -> float:
    """Return the seconds the time figure shows: a run's sand left, any other lock's time."""
    return game.seconds_left if isinstance(game, (Run, PracticeRun)) else game.seconds


_SPEC = GameSpec(
    key="locks",
    name="Magical Locks",
    make=make_lock,
    draw=dressed(draw),  # (in the game's own colours, even in another app)
    distant=dressed(distant),  # (zoomed out too far to touch: no numbers)
    icon="🔐",
    timed=True,
    ready="",
    variants=VARIANTS,
    groups=GROUPS,
    modes=MODES,
    mode_label=DIFFICULTY,
    tools=tools,
    use_tool=use_tool,
    offer=offer,
    choose=choose,
    clock=time_shown,
    counter="TRAPS LEFT",
    shown=traps_left,
    status_caption="LIVES",
    status=lives_text,
    over_banner=False,
    taps=True,
    zooms=True,
    edge=RIM,  # (the rim, kept on screen when the lock fits)
    says=says,  # (what just happened: readable at any zoom)
    centred_notes=True,  # (in the middle of the screen, wherever the lock's moved to)
    overview=dressed(overview),
    look=lambda game: game.look(),  # (its own: a lesson's step shows too)
)
"""The game, but for its controls."""


def with_controls(spec: GameSpec[Any], *, hold: bool) -> GameSpec[Any]:
    """Return ``spec`` played with the hold-to-open controls, or the standard ones."""
    click, tap = (Controls.used(hold=hold, touch=touch) for touch in (False, True))
    return replace(
        spec,
        tap_flags=hold,
        hold_flags=not hold,
        controls=click.put(CONTROLS),
        touch_help=tuple(tap.put(line) for line in TOUCH_HELP),
    )


SPEC = with_controls(_SPEC, hold=False)
"""The lessons, then the locks smallest first, in Standard first, with the standard controls."""
