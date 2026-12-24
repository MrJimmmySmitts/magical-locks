"""The compendium: what the game's words mean, a page for each way to play (no toolkit).

Opened by a button beside the title in every mode (:mod:`magicallocks.desktop.compendium`,
:mod:`magicallocks.phone.compendium`), at the page for the mode being played
(:func:`page_for`). A charm, rune, upgrade or unlock is explained here once each: their names
come from the modules that have them, and the tests check that none is missing.
"""

from __future__ import annotations

from typing import NamedTuple

from magicallocks.controls import OPEN, SEAL, TOUCH
from magicallocks.finds import CHARMS, Kind
from magicallocks.hourglass import HOURGLASS
from magicallocks.lessons import HOURGLASS_LESSON, VAULT_LESSON
from magicallocks.modes import size_key
from magicallocks.runes import DEALT, NAMES, TIMED_SECONDS, Rune
from magicallocks.unlocks import UNLOCKS
from magicallocks.upgrades import PATHS, Path
from magicallocks.vaultuse import picked
from magicallocks.zonecharms import VAULT_CHARMS

COMPENDIUM = "Compendium"
COMPENDIUM_TIP = "What the words, charms and runes mean"


class Term(NamedTuple):
    """A word and what it means (with marks: :meth:`~magicallocks.controls.Controls.put`)."""

    name: str
    text: str


class Section(NamedTuple):
    """Terms that belong together, under a heading."""

    heading: str
    terms: tuple[Term, ...]


class Page(NamedTuple):
    """A page: its name, and its sections."""

    name: str
    sections: tuple[Section, ...]


CHARM_TEXTS = {
    Kind.WARD: "Raise it in the zone you're in: it soaks up the next trap that goes off there, so"
    " no life is lost. One at a time in a zone.",
    Kind.SCRY: "Hold it up, then touch a sector: a hidden trap there, picked at random, is found"
    " and sealed for good.",
    Kind.HEART: "Gives the zone you're in a life more.",
    Kind.DOWSE: "Finds a trap your numbers already prove, near your last touch, and seals it for"
    " good. Good for when you're stuck. If nothing is proven yet, it's kept.",
}
"""What each of the vault's charms does."""
RUNE_TEXTS = {
    Rune.CROSS: "Its numbers count only the four stones straight beside them: up, down, left and"
    " right. Corners don't count.",
    Rune.VEILED: "A stone with a dot shows no number.",
    Rune.FAR: "Its numbers count every stone within two steps, 24 in all.",
    Rune.TIMED: f"Open a stone in it and a clock starts. Clear it within {TIMED_SECONDS} seconds"
    " for charms, or its zone loses a life. Zen has no clock.",
}
"""What each rune does to its sector."""
PATH_HEADINGS = {
    Path.SAND: "Upgrades: sand",
    Path.LIVES: "Upgrades: lives",
    Path.HINTS: "Upgrades: hints",
    Path.BARGAIN: "Upgrades: bargains",
}
"""The heading over each path of The Hourglass's upgrades."""

BASICS = Page("Basics", (
    Section("The lock", (
        Term("Stone", f"{OPEN} to open it. Open every stone that isn't a trap to open the lock."),
        Term("Number", "How many traps touch that stone, corners too. A stone with no number"
             " touches none, so the stones round it open too."),
        Term("Trap", "Opened, it goes off and costs a life. No lock ever needs a guess: there's"
             " always a stone the numbers prove."),
        Term("Seal", f"Your mark on a trap: {SEAL} to put one on or take it off. A sealed stone"
             " can't open or go off."),
        Term("Active", "A trap that isn't sealed yet, so it can still go off."),
        Term("Opening the rest", f"{TOUCH} a number with that many seals round it to open its"
             " other stones. A wrong seal sets off a trap."),
        Term("Sector", "In the biggest locks, a square of stones marked off by lines. Clear it"
             " and its traps are sealed for good."),
    )),
    Section("Difficulties", (
        Term("Zen", "Traps never end the lock."),
        Term("Standard", "Five lives."),
        Term("Hardcore", "One life."),
    )),
))  # fmt: skip
"""What every mode has."""

VAULT = Page("The Vault", (
    Section("The lay of it", (
        Term("Vault of the Ancients", "One enormous lock of 81 zones, kept as you play. Begin in"
             " the middle."),
        Term("Zone", "A walled square of 16 sectors with lives of its own. Clear it to uncover"
             " the zones beside it. Lose its last life and only that zone starts again."),
        Term("Sector", "A square of stones inside a zone. Each one cleared gives a charm."),
        Term("Guardian", "A sector outlined in red, with more traps than the rest. It gives three"
             " charms, and may hold a relic or a lore page."),
        Term("Sealed zone", "A zone tinted violet. It stays shut until you find its key."),
        Term("Key", "Hidden in a sector, and found by clearing it. Opens one sealed zone."),
        Term("Relics and lore pages", "Held by Guardians, twelve of each. They're yours for good,"
             " whatever becomes of the vault."),
    )),
    Section("Charms", tuple(Term(VAULT_CHARMS[kind].name, CHARM_TEXTS[kind]) for kind in CHARMS)),
    Section("Runes", (
        Term("Rune", "Changes how one sector's numbers count. The sector is outlined in violet,"
             " with the rune's name. Clear it for three charms."),
        *(Term(NAMES[rune], RUNE_TEXTS[rune]) for rune in DEALT),
    )),
))  # fmt: skip
"""The Vault's own."""

RUN = Page("The Hourglass", (
    Section("The run", (
        Term("Run", "One sitting: clear as many sectors as you can before the sand or your lives"
             " run out."),
        Term("Sand", "The time left. Each sector cleared turns some back, a little less each"
             " time."),
        Term("Lives", "Three to start with. A trap costs one, and play goes on where it was."),
        Term("Sector", "A walled square of stones. Clear it to uncover the four beside it. The"
             " further from the middle, the more traps it holds."),
        Term("Level", "Clearing sectors earns XP. Each level stops the sand while you pick an"
             " upgrade, which lasts for the run."),
    )),
    Section("Charms", (
        Term("Scry", "Finds a trap somewhere in an open sector."),
        Term("Tuning fork", "Finds the nearest trap beside a stone you've opened: the one most"
             " likely to be in your way."),
        Term("Stopwatch", "Stops the sand for 12 seconds."),
    )),
    *(Section(PATH_HEADINGS[path], tuple(Term(each.name, f"{each.text}.") for each in upgrades))
      for path, upgrades in PATHS.items()),
    Section("Between runs", (
        Term("Shard", "Every sector you clear gives one, kept when the run ends."),
        Term("Crystal", "Pour shards into one from the Shards button. A full crystal makes every"
             " later run start better."),
        *(Term(each.name, f"{each.text}, for each full crystal.") for each in UNLOCKS),
    )),
))  # fmt: skip
"""The Hourglass's own."""

PAGES = (BASICS, VAULT, RUN)
"""The pages, in the order they're shown."""


def page_for(variant: str) -> Page:
    """Return the page to open at, playing ``variant``."""
    if picked(variant):
        return VAULT
    key = size_key(variant)
    return {HOURGLASS.key: RUN, HOURGLASS_LESSON.key: RUN, VAULT_LESSON.key: VAULT}.get(
        key, BASICS
    )
