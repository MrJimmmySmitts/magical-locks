"""Record how the game plays and looks, to prove a change in the code changed neither.

``task record`` plays every scene in ``tools/scenes.py`` and keeps a fingerprint of each second
of it in ``.record/`` (not committed). After the change, ``task record:check`` plays them again
and says which scenes differ, from what second, and whether in the play or only in the drawing.

A scene is a function that plays, from fixed seeds, yielding once a step what's going on, as text;
or a :class:`Look`, for what's drawn. A recording is only good on the computer it was made on.
"""

from __future__ import annotations

import hashlib
import os
import sys
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path

STEPS = 120  # a second
ROOT = Path(__file__).resolve().parent.parent
HERE = repr(str(ROOT))[1:-1]  # as it's written in what's drawn (a picture's file)
MOST_AT_ONCE = 8  # processes, on a computer with more to spare


@dataclass(frozen=True)
class Look:
    """What's drawn just now."""

    drawn: str


Scene = Callable[[], Iterator[str | Look]]
"""A game played."""


def fingerprints(scene: Scene) -> str:
    """Play ``scene``; return a line: each second's play and look, each going by all before it."""
    play, look = hashlib.sha256(), hashlib.sha256()
    found: list[str] = []
    done = 0
    for now in scene():
        if isinstance(now, Look):
            look.update(now.drawn.replace(HERE, "").encode())
            continue
        play.update(now.encode())
        done += 1
        if done % STEPS == 0:
            found.append(f"{play.hexdigest()[:10]}/{look.hexdigest()[:10]}")
    return " ".join([*found, f"{play.hexdigest()[:10]}/{look.hexdigest()[:10]}"])


def _one(name: str) -> str:
    from scenes import SCENES  # (each process its own; the scenes ask for this module)

    return fingerprints(SCENES[name])


def recorded(names: list[str]) -> dict[str, str]:
    """Play each scene in ``names``, several at once; return each's line."""
    at_once = max(min((os.cpu_count() or 2) - 2, MOST_AT_ONCE), 1)
    with ProcessPoolExecutor(at_once) as pool:
        return dict(zip(names, pool.map(_one, names), strict=True))


def difference(was: str, now: str) -> str:
    """Return what first differs between two lines, in words (``""``: nothing)."""
    for second, (old, new) in enumerate(zip_longest(was.split(), now.split(), fillvalue="/")):
        if old != new:
            what = "plays" if old.split("/")[0] != new.split("/")[0] else "looks"
            return f"{what} differently in second {second + 1}"
    return ""


def compared(was: dict[str, str], now: dict[str, str]) -> list[str]:
    """Return a line for each scene that differs, is new or is gone."""
    found = [f"{name}: gone" for name in was if name not in now]
    for name, line in now.items():
        what = difference(was[name], line) if name in was else "new"
        if what:
            found.append(f"{name}: {what}")
    return found


def main(arguments: list[str], kept: Path) -> int:
    """Record every scene, or with ``check`` compare them with what's ``kept``."""
    from scenes import SCENES

    checking = arguments[:1] == ["check"]
    if checking and not kept.exists():
        print("Nothing's recorded yet: task record, before the change.")
        return 2
    began = time.perf_counter()
    now = recorded(list(SCENES))
    took = f"{time.perf_counter() - began:.0f} s"
    if not checking:
        kept.parent.mkdir(exist_ok=True)
        kept.write_text("".join(f"{name}\t{line}\n" for name, line in now.items()), "utf-8")
        print(f"Recorded {len(now)} scenes in {took}.")
        return 0
    lines = kept.read_text("utf-8").splitlines()
    differ = compared(dict(line.split("\t", 1) for line in lines), now)
    print("\n".join(differ or [f"All {len(now)} scenes play and look the same ({took})."]))
    return 1 if differ else 0


if __name__ == "__main__":
    from recording import main  # (as the scenes know it: one Look, not two)

    raise SystemExit(main(sys.argv[1:], ROOT / ".record" / "scenes.txt"))
