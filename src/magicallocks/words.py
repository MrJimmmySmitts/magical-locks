"""What the game says: a finished lock, the arcanist's level, the locks opened (no toolkit)."""

from __future__ import annotations

from arcadeshell.records import clock_text
from arcadeshell.spec import join_variant

from magicallocks.hourglass import Run
from magicallocks.ledger import Finished, fastest
from magicallocks.lock import Lock, News, Size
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


CARRY_ON = "click or tap to carry on"
"""What's said after a trap's news while the mistake is showing."""


def says(game: Lock) -> str:
    """Return the banner's words over the play: what just happened.

    It's arcadeshell's ``says``, shown in the middle of the screen (the spec's
    ``centred_notes``), so a sector solved or a trap is seen wherever the player is
    looking and at any zoom, for a moment (:data:`~magicallocks.lock.NEWS_STEPS`).
    """
    if isinstance(game, Run) and game.over:
        return run_over_text(game)
    news = game.news
    said = "" if news is None else news_text(news)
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


def arcanist_text(progress: Progress) -> str:
    """Return the arcanist's level and how far into the next, such as ``Arcanist 3 · 4/9 XP``."""
    if progress.top:
        return f"Arcanist {progress.level} · as far as it goes"
    into, needed = progress.into
    return f"Arcanist {progress.level} · {into}/{needed} XP"


def record_lines(save: Save) -> tuple[str, ...]:
    """Return each size's locks opened and fastest time in each mode, a line each."""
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
        else:
            lines.append(f"{size.label}: none opened yet")
    lines.append(f"Locks opened in all: {sum(save.opened.values()):,}")
    return tuple(lines)
