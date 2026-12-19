"""What a Vault of the Ancients says over its stones, and of its charms (no toolkit)."""

from __future__ import annotations

from collections.abc import Collection

from magicallocks.finds import Kind
from magicallocks.relics import BY_KEY, RELICS
from magicallocks.vault import Vault
from magicallocks.vaultnews import Event, ZoneNews

EVENTS = {
    Event.SOAKED: "The ward soaked up a trap",
    Event.SCRIED: "Scried · a trap is found and sealed for good",
    Event.NONE_SCRIED: "No hidden trap in this sector · the scrying stone is kept",
    Event.UNDEALT: "Touch this zone once before scrying it",
    Event.WARDED: "A ward is raised in this zone",
    Event.MENDED: "A heart gives this zone a life",
    Event.DOWSED: "The dowsing rod found a trap · it's sealed for good",
}
"""What's said when a charm does something."""
CHARM_NAMES = {
    Kind.WARD: "Ward",
    Kind.SCRY: "Scrying stone",
    Kind.HEART: "Heart",
    Kind.DOWSE: "Dowsing rod",
}
"""Each charm's name, on its button."""


def zone_news_text(news: ZoneNews) -> str:
    """Return what's said in a vault's zone: a sector or the zone cleared, a find, a trap."""
    if news.event is Event.BEAT and news.found is not None:
        return f"Beat the clock · found {news.found.name}!"
    if news.event is Event.TIMED_OUT:
        lives = "" if news.lives is None else f" · {news.lives} left in this zone"
        return ("The clock ran out · the zone's last life is gone" if news.lost
                else f"The clock ran out · a life lost{lives}")  # fmt: skip
    if news.event is not None:
        return EVENTS[news.event]
    if news.lost:
        return "The zone's last life is gone · it starts again"
    if news.trap:
        if news.lives is None:
            return "A trap went off · the zone resets"
        lives = "1 life" if news.lives == 1 else f"{news.lives} lives"
        return f"A trap went off · {lives} left in this zone"
    found = f"found {news.found.name}" if news.found is not None else ""
    if news.zones_left is not None:
        return " · ".join(
            part for part in (f"Zone cleared · {news.zones_left} left", found) if part
        )
    if found:
        return f"Sector solved · {found}!"
    return f"Sector solved · {news.sectors_left} left in this zone"


def charm_label(vault: Vault, kind: Kind) -> str:
    """Return a charm's button, with how many are carried: ``Ward (2)``."""
    held = " · held up" if kind is Kind.SCRY and vault.hoard.scrying else ""
    return f"{CHARM_NAMES[kind]} ({vault.hoard.charms[kind]}){held}"


def charms_text(vault: Vault) -> str:
    """Return what the charms do and what's carried, for the charms' pop-up."""
    hoard = vault.hoard
    warded = "A ward is raised in this zone." if vault.here in hoard.warded else ""
    lines = [
        "Ward: raise it in the zone you're in; it soaks up the next trap there.",
        "Scrying stone: hold it up, then touch a stone; a trap in its sector is found.",
        "Heart: a life more for the zone you're in.",
        (
            "Dowsing rod: finds a trap the numbers already prove, near where you are."
            if Kind.DOWSE in hoard.layout.charms
            else ""
        ),  # (none in a vault laid out before)
        f"Keys found: {len(hoard.keys)} of {len(hoard.layout.sealed)}.",
        warded,
    ]
    return "\n".join(line for line in lines if line)


def relic_lines(found: Collection[str]) -> tuple[str, ...]:
    """Return the collection: how many found, then each relic and lore page, a line each.

    One not found yet is a question mark: what's hidden stays hidden.
    """
    lines = [f"Relics and lore pages found: {len(set(found) & set(BY_KEY))} of {len(RELICS)}"]
    for relic in RELICS:
        lines.append(f"{relic.name}: {relic.words}" if relic.key in found else "? Still hidden")
    return tuple(lines)


CHARMS = "Charms"
"""The button that opens the charms."""
RELICS_BUTTON = "Relics"
"""The button that shows the collection."""
NOT_USED = {
    Kind.WARD: "No ward to raise, or one is raised in this zone already.",
    Kind.SCRY: "The scrying stone is put down.",
    Kind.HEART: "No heart to give, or this zone has no lives to mend.",
    Kind.DOWSE: "The numbers in sight prove no trap yet: the dowsing rod is kept.",
}
"""What's said when a charm isn't used (or a scrying stone is put down)."""
SCRYING = "Touch a stone: a trap in its sector will be found."
"""What's said as a scrying stone is held up."""
