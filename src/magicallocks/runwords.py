"""What a run of The Hourglass says: over its stones, at a level, on its charms (no toolkit)."""

from __future__ import annotations

from arcadekit.core import Phase
from arcadeshell.offer import Offer
from arcadeshell.tools import Tool

from magicallocks.hourglass import Run
from magicallocks.runcharms import CHARMS, GLASS_SECONDS, Charm, Moment, RunNews

NAMES = {
    Charm.WARD: ("Ward", "a ward"),
    Charm.SCRY: ("Scry", "a scrying stone"),
    Charm.DOWSE: ("Dowse", "a dowsing rod"),
    Charm.GLASS: ("Glass", "an hourglass"),
}
"""Each charm's name on its button (four share a phone's width), and as it's given."""
TIPS = {
    Charm.WARD: "Raise it, and it soaks up the next trap",
    Charm.SCRY: "Hold it up, then touch a stone: a trap in its sector is found",
    Charm.DOWSE: "Seals a trap the numbers prove",
    Charm.GLASS: f"{GLASS_SECONDS} seconds more",
}
"""What each charm does."""


def run_news_text(news: RunNews) -> str:
    """Return what's said of ``news``, short enough to read against the clock."""
    if news.moment is Moment.CLEARED:
        given = "" if news.charm is None else f" · {NAMES[news.charm][1]}"
        return f"Sector cleared · +{news.seconds} s{given}"
    return {
        Moment.TRAP: f"A trap went off · {_count(news.lives or 0, 'life', 'lives')} left",
        Moment.TOLL: f"A trap went off · {news.seconds} s lost",
        Moment.LOW: "The sand is running low",
        Moment.LAST: f"The last grains · +{news.seconds} s",
        Moment.SOAKED: "The ward took the trap",
        Moment.FOUND: "A trap found",
        Moment.NOTHING: "Nothing to find here yet · kept",
        Moment.POURED: f"+{news.seconds} s",
    }[news.moment]


def run_over_text(game: Run) -> str:
    """Return how ``game``, a run that's over, ended and how far it came."""
    how = "Out of lives" if game.lives == 0 else "Out of sand"
    return f"{how} · {_count(len(game.solved), 'sector', 'sectors')} · level {game.level}"


def upgrades_offered(game: Run) -> Offer | None:
    """Return the upgrades ``game`` offers now, to pick one (``None``: it offers none)."""
    if not game.offered:
        return None
    level = game.level - game.level_ups + 1
    return Offer(f"Level {level} · pick one", game.offered)


def run_tools(game: Run) -> tuple[Tool, ...]:
    """Return the charms ``game`` carries, a button each: how many, and which can be used."""
    pouch, playing = game.pouch, game.phase is Phase.PLAYING
    up = {Charm.WARD: pouch.warded, Charm.SCRY: pouch.scrying}
    return tuple(
        Tool(charm.value, NAMES[charm][0], pouch.held[charm], ready=playing and pouch.ready(charm),
             held=up.get(charm, False), tip=TIPS[charm])
        for charm in CHARMS
    )  # fmt: skip


def _count(count: int, one: str, more: str) -> str:
    return f"{count} {one if count == 1 else more}"
