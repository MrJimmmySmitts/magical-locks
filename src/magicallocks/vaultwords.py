"""What a Vault of the Ancients says over its stones, and of its charms (no toolkit)."""

from __future__ import annotations

from collections.abc import Collection

from arcadeshell.tools import Tool

from magicallocks.finds import CHARMS as CHARM_KINDS
from magicallocks.finds import Kind
from magicallocks.relics import BY_KEY, RELICS
from magicallocks.vault import Vault
from magicallocks.vaultlesson import PracticeVault
from magicallocks.vaultnews import Event, ZoneNews

EVENTS = {
    Event.SOAKED: "The ward soaked up a trap",
    Event.SCRIED: "A trap is found · it's sealed for good",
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
"""Each charm's name."""
SHORT_NAMES = {Kind.WARD: "Ward", Kind.SCRY: "Scry", Kind.HEART: "Heart", Kind.DOWSE: "Dowse"}
"""Each charm's name on its button: four share a phone's width."""
TIPS = {
    Kind.WARD: "raise it in the zone you're in; it soaks up the next trap there.",
    Kind.SCRY: "hold it up, then touch a stone; a trap in its sector is found.",
    Kind.HEART: "a life more for the zone you're in.",
    Kind.DOWSE: "finds a trap the numbers already prove, near where you are.",
}
"""What each charm does."""


def found_text(news: ZoneNews) -> str:
    """Return what a sector solved gave, such as ``+Ward +Scry`` (``""``: nothing).

    With a key or a relic its charms are only counted, so it all fits in the banner.
    """
    if news.found is None:
        return " ".join(f"+{SHORT_NAMES[kind]}" for kind in news.charms)
    count = len(news.charms)
    charms = "" if not count else ", +1 charm" if count == 1 else f", +{count} charms"
    return f"found {news.found.name}{charms}"


def zone_news_text(news: ZoneNews) -> str:
    """Return what's said in a vault's zone: a sector or the zone cleared, a find, a trap."""
    if news.event is Event.TIMED_OUT:
        lives = "" if news.lives is None else f" · {news.lives} left in this zone"
        return ("The clock ran out · the zone's last life is gone" if news.lost
                else f"The clock ran out · a life lost{lives}")  # fmt: skip
    if news.event is not None and news.event is not Event.BEAT:
        return EVENTS[news.event]
    if news.lost:
        return "The zone's last life is gone · it starts again"
    if news.trap:
        if news.lives is None:
            return "A trap went off · the zone resets"
        lives = "1 life" if news.lives == 1 else f"{news.lives} lives"
        return f"A trap went off · {lives} left in this zone"
    if news.zones_left is not None:
        done, left = "Zone cleared", news.zones_left
    else:
        done = "Beat the clock" if news.event is Event.BEAT else "Sector cleared"
        left = news.sectors_left
    return " · ".join(part for part in (done, found_text(news), f"{left} left") if part)


def charm_tools(vault: Vault) -> tuple[Tool, ...]:
    """Return the charms as the buttons under the play: how many of each, and which can be used.

    Hearts show only where they can be: carried, or paid by this vault's sectors.
    """
    hoard = vault.hoard
    return tuple(
        Tool(
            kind.value,
            SHORT_NAMES[kind],
            hoard.charms[kind],
            ready=hoard.ready(kind),
            held=kind is Kind.SCRY and hoard.scrying,
            tip=TIPS[kind],
        )
        for kind in CHARM_KINDS
        if kind in hoard.turns or hoard.charms[kind]
    )


def practice_tools(game: PracticeVault) -> tuple[Tool, ...]:
    """Return the charms the vault's tutorial has given, as :func:`charm_tools` does a vault's."""
    if game.over:
        return ()
    return tuple(
        Tool(kind.value, SHORT_NAMES[kind], count, ready=count > 0, tip=TIPS[kind])
        for kind, count in game.charms.items()
    )


def charms_text(vault: Vault) -> str:
    """Return what the charms do, and how the vault stands, for the charms' pop-up."""
    hoard = vault.hoard
    lines = [f"{CHARM_NAMES[kind]}: {TIPS[kind]}" for kind in CHARM_KINDS]
    lines.append("Every sector cleared gives a charm; a Guardian's or a rune's gives three.")
    lines.append(f"Keys found: {len(hoard.keys)} of {len(hoard.layout.sealed)}.")
    if vault.here in hoard.warded:
        lines.append("A ward is raised in this zone.")
    return "\n".join(lines)


def relic_lines(found: Collection[str]) -> tuple[str, ...]:
    """Return the collection: how many found, then each relic and lore page, a line each.

    One not found yet is a question mark: what's hidden stays hidden.
    """
    lines = [f"Relics and lore pages found: {len(set(found) & set(BY_KEY))} of {len(RELICS)}"]
    for relic in RELICS:
        lines.append(f"{relic.name}: {relic.words}" if relic.key in found else "? Still hidden")
    return tuple(lines)


CHARMS = "Charms"
"""The button that tells what the charms do, and shows the relics."""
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
