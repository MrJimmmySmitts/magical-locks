"""What the game says: a finished lock, the arcanist's level, the locks opened (no toolkit)."""

from __future__ import annotations

from arcadeshell.records import clock_text

from magicallocks.ledger import Finished, fastest
from magicallocks.levels import OPENS
from magicallocks.lock import Size
from magicallocks.progress import Progress
from magicallocks.save import Save


def finished_text(done: Finished) -> str:
    """Return what's said when a lock is opened, or a trap goes off."""
    if not done.opened:
        return "A trap went off: the lock stays shut."
    name = done.size.label.lower()
    said = f"The {name} opens in {clock_text(done.seconds)}"
    if done.new_best:
        said += ", your fastest yet!"
    elif done.fastest_before is not None:
        said += f". Your fastest is {clock_text(done.fastest_before)}."
    said += f" +{done.xp} XP."
    if done.levelled:
        said += f" The arcanist reached level {done.level_after}!"
        newly = [size.label.lower() for size in Size if OPENS[size] == done.level_after]
        if newly:
            said += f" The {newly[0]} can be opened now."
    return said


def arcanist_text(progress: Progress) -> str:
    """Return the arcanist's level and how far into the next, such as ``Arcanist 3 · 4/9 XP``."""
    if progress.top:
        return f"Arcanist {progress.level} · every lock open to you"
    into, needed = progress.into
    return f"Arcanist {progress.level} · {into}/{needed} XP"


def record_lines(save: Save, level: int) -> tuple[str, ...]:
    """Return each size's locks opened and fastest time (or the level it opens at), a line each."""
    lines = []
    for size in Size:
        opened = save.opened.get(size.key, 0)
        best = fastest(save, size.key)
        if best is not None:
            lines.append(f"{size.label}: {opened:,} opened, fastest {clock_text(best)}")
        elif level >= OPENS[size]:
            lines.append(f"{size.label}: none opened yet")
        else:
            lines.append(f"{size.label}: opens at arcanist level {OPENS[size]}")
    lines.append(f"Locks opened in all: {sum(save.opened.values()):,}")
    return tuple(lines)
