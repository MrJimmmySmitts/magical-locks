"""What the game says: a finished lock, the arcanist's level, the locks opened (no toolkit)."""

from __future__ import annotations

from arcadeshell.records import clock_text
from arcadeshell.spec import join_variant

from magicallocks.arcanist import Arcanist
from magicallocks.hourglass import Run
from magicallocks.ledger import Finished, fastest
from magicallocks.levels import closed
from magicallocks.lock import Closed, Lock, News, Size
from magicallocks.modes import Mode
from magicallocks.progress import Progress
from magicallocks.runcharms import RunNews
from magicallocks.runwords import run_news_text, run_over_text
from magicallocks.save import Save
from magicallocks.vault import Vault
from magicallocks.vaultnews import ZoneNews
from magicallocks.vaultwords import zone_news_text


def finished_text(done: Finished) -> str:
    """Return what's said when a lock is opened, or stays shut."""
    if not done.opened:
        if done.mode is Mode.HARDCORE:
            return "A trap went off: the lock stays shut."
        return "A trap took the last life: the lock stays shut."
    name = done.size.label.lower()
    said = f"The {name} opens in {clock_text(done.seconds)}"
    if done.new_best:
        said += f", your fastest in {done.mode.label} yet!"
    elif done.fastest_before is not None:
        said += f". Your fastest in {done.mode.label} is {clock_text(done.fastest_before)}."
    said += f" +{done.xp} XP."
    if done.levelled:
        said += f" The arcanist reached level {done.level_after}!"
    if done.opens is not None:
        said += f" The {done.opens.label.lower()} can be opened now."
    return said


ABANDON = "Abandon vault"
"""The button that abandons the vault in play."""


def abandon_question(vault: Vault) -> str:
    """Return what's asked before a vault is abandoned: what's lost, and that it's for good."""
    cleared = sum(1 for state in vault.zones.values() if state.cleared)
    zones = "1 cleared zone" if cleared == 1 else f"{cleared} cleared zones"
    return (
        f"Abandon this {vault.mode.label} vault? Its {zones} and {clock_text(vault.seconds)}"
        " of play are lost, and a new vault begins. This can't be undone."
    )


ABANDONED = "The vault is abandoned. A new one begins."
"""What's said once it is."""


def closed_text(shut: Closed) -> str:
    """Return what opens a closed size, such as ``opens after 3 more padlocks``."""
    return f"opens after {shut.more} more {shut.before.named(shut.more)}"


CARRY_ON = "click or tap to carry on"
"""What's said after a trap's news while the mistake is showing."""


def says(game: Lock) -> str:
    """Return the banner's words over the play: a closed lock's, or what just happened.

    It's arcadeshell's ``says``, shown in the middle of the screen (the spec's
    ``centred_notes``), so a sector solved or a trap is seen wherever the player is
    looking and at any zoom, for a moment (:data:`~magicallocks.lock.NEWS_STEPS`).
    """
    if isinstance(game, Run) and game.over:
        return run_over_text(game)
    news = game.news
    said = closed_note(game) or ("" if news is None else news_text(news))
    if game.mistake is None:
        return said
    return f"{said} · {CARRY_ON}" if said else CARRY_ON.capitalize()


def news_text(news: News) -> str:
    """Return what's said as a sector is solved, or a trap resets the lock (or a vault's zone)."""
    if isinstance(news, ZoneNews):
        return zone_news_text(news)
    if isinstance(news, RunNews):
        return run_news_text(news)
    if not news.trap:
        return f"Sector cleared · {news.sectors_left} left"
    if news.lives is None:
        return "A trap went off · the lock resets"
    lives = "1 life" if news.lives == 1 else f"{news.lives} lives"
    return f"A trap went off · {lives} left"


def closed_note(game: Lock) -> str:
    """Return what a closed lock says over the play, such as ``The coffer won't open yet...``.

    It's the banner's (arcadeshell's ``says``), not drawn on the stones, so it's the
    same size on screen however far the lock is zoomed and however big it is. An
    open lock says nothing.
    """
    shut = game.closed
    if shut is None:
        return ""
    more = f"{shut.more} more {shut.before.named(shut.more)}"
    return f"The {game.size.label.lower()} won't open yet. Open {more} first."


def is_closed(game: Lock) -> bool:
    """Return whether ``game`` won't open yet (the size list puts a lock by its name)."""
    return game.closed is not None


def arcanist_text(progress: Progress) -> str:
    """Return the arcanist's level and how far into the next, such as ``Arcanist 3 · 4/9 XP``."""
    if progress.top:
        return f"Arcanist {progress.level} · every lock open to you"
    into, needed = progress.into
    return f"Arcanist {progress.level} · {into}/{needed} XP"


def record_lines(save: Save) -> tuple[str, ...]:
    """Return each size's locks opened and fastest time in each mode, a line each.

    A size not opened yet says so, or how many of the size before it open it.
    """
    arcanist = Arcanist(save.opened)
    lines = []
    for size in Size:
        variants = [(mode, join_variant(size.key, mode.key)) for mode in Mode]
        opened = sum(save.opened.get(variant, 0) for _mode, variant in variants)
        bests = [
            f"{mode.label} {clock_text(best)}"
            for mode, variant in variants
            if (best := fastest(save, variant)) is not None
        ]
        if bests:
            lines.append(f"{size.label}: {opened:,} opened, fastest: {', '.join(bests)}")
        elif (shut := closed(size, arcanist)) is None:
            lines.append(f"{size.label}: none opened yet")
        else:
            lines.append(f"{size.label}: {closed_text(shut)}")
    lines.append(f"Locks opened in all: {sum(save.opened.values()):,}")
    return tuple(lines)
