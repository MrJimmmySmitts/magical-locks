"""What a run of The Hourglass says: over its stones, at a level, on its charms (no toolkit)."""

from __future__ import annotations

from arcadekit.core import Phase
from arcadeshell.offer import Offer
from arcadeshell.tools import Tool

from magicallocks.hourglass import Run
from magicallocks.runcharms import (
    BONUS_SECONDS,
    BONUS_XP,
    CHARMS,
    WATCH_SECONDS,
    Bonus,
    Charm,
    Gift,
    Moment,
    RunCharms,
    RunNews,
)

NAMES = {Charm.SCRY: "Scry", Charm.FORK: "Tuning fork", Charm.WATCH: "Stopwatch"}
"""Each charm's name on its button."""
GIVEN: dict[Gift, str] = {
    Charm.SCRY: "a scrying stone",
    Charm.FORK: "a tuning fork",
    Charm.WATCH: "a stopwatch",
    Bonus.SAND: f"+{BONUS_SECONDS} s more",
    Bonus.LIFE: "+1 ❤️",
    Bonus.XP: f"+{BONUS_XP} XP",
}
"""What's said as each is given."""
TIPS = {
    Charm.SCRY: "Finds a trap in an open sector",
    Charm.FORK: "Finds a trap along an open edge",
    Charm.WATCH: f"Stops the sand for {WATCH_SECONDS} seconds",
}
"""What each charm does."""


def run_news_text(news: RunNews) -> str:
    """Return what's said of ``news``, short enough to read against the clock."""
    if news.moment is Moment.CLEARED:
        given = "" if news.gift is None else f" · {GIVEN[news.gift]}"
        return f"Sector cleared · +{news.seconds} s{given}"
    return {
        Moment.TRAP: f"−1 ❤️ · {news.lives} left",
        Moment.SPARED: "A charmed life · ❤️ kept",
        Moment.LOW: "The sand is running low",
        Moment.LAST: f"The last grains · +{news.seconds} s",
        Moment.FOUND: "A trap found",
        Moment.NOTHING: "Nothing to find here yet · kept",
        Moment.STOPPED: f"The sand stands still · {news.seconds} s",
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


def run_tools(game: RunCharms) -> tuple[Tool, ...]:
    """Return the charms ``game`` carries, a button each: how many, and which can be used."""
    held, playing = game.pouch.held, game.phase is Phase.PLAYING
    return tuple(
        Tool(charm.value, NAMES[charm], held[charm], ready=playing and held[charm] > 0,
             held=charm is Charm.WATCH and game.still > 0, tip=TIPS[charm])
        for charm in CHARMS
    )  # fmt: skip


def _count(count: int, one: str, more: str) -> str:
    return f"{count} {one if count == 1 else more}"
