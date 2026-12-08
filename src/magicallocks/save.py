"""The game's save: the arcanist's experience, the locks opened, the fastest times (no toolkit).

It's a small JSON file on the device, kept with savekit: written whole each
time, and checked before it's used. A file too big, not JSON, of another shape
or with a number out of range is refused, put aside as ``save.json.damaged``
(so nothing is lost), and the arcanist starts afresh. Where it's kept:
:func:`save_dir`.
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from savekit import check, jsonfile, place
from savekit.check import DamagedError

from magicallocks.lock import SIZES, Size

VERSION = 1
NAME = "save.json"
MOST_BYTES = 64 * 1024  # a save is a few hundred bytes
MOST_NUMBER = 10**12  # far beyond any count, time or experience
LONGEST = 16  # rows in any of its tables
SIZE_KEYS = tuple(key for key, _name in SIZES)


@dataclass
class Save:
    """Everything the game keeps between locks; times are in milliseconds, by size."""

    xp: int = 0
    size: str = Size.PADLOCK.key  # the size last picked
    fastest: dict[str, int] = field(default_factory=dict)  # the fastest opening
    played: dict[str, int] = field(default_factory=dict)
    opened: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return the save as JSON can hold it."""
        return {
            "version": VERSION,
            "xp": self.xp,
            "size": self.size,
            "fastest": dict(self.fastest),
            "played": dict(self.played),
            "opened": dict(self.opened),
        }

    @classmethod
    def from_dict(cls, data: object) -> Save:
        """Return the save ``data`` holds, checked.

        Raises:
            DamagedError: if it isn't a save of this version, with numbers in range.
        """
        if not isinstance(data, dict):
            raise DamagedError("not a save")
        if data.get("version") != VERSION:
            raise DamagedError(f"version {data.get('version')!r}, not {VERSION}")
        return cls(
            xp=check.whole(data.get("xp", 0), "xp", MOST_NUMBER),
            size=check.choice(data.get("size", Size.PADLOCK.key), "size", SIZE_KEYS),
            fastest=_by_size(data, "fastest"),
            played=_by_size(data, "played"),
            opened=_by_size(data, "opened"),
        )


def _by_size(data: Mapping[str, Any], name: str) -> dict[str, int]:
    counts = check.counts(data, name, LONGEST, MOST_NUMBER)
    for key in counts:
        check.choice(key, "size", SIZE_KEYS)
    return counts


def read(path: Path) -> Save:
    """Return the save at ``path`` (a new one if there's none).

    Raises:
        DamagedError: if it's there but can't be read as a save.
    """
    data = jsonfile.read(path, MOST_BYTES)
    return Save() if data is None else Save.from_dict(data)


def load(path: Path) -> tuple[Save, str]:
    """Return the save at ``path``, and ``""``; or, if it's damaged, a new one and why.

    A damaged save is moved aside (``save.json.damaged``), never deleted.
    """
    save, why = jsonfile.load(path, Save.from_dict, Save, MOST_BYTES)
    if why:
        return save, f"The save was damaged ({why}), so the arcanist starts afresh."
    return save, ""


def store(path: Path, save: Save) -> None:
    """Write ``save`` to ``path`` whole (making its folder if needed)."""
    jsonfile.write(path, save.to_dict())


def save_dir(environ: Mapping[str, str] | None = None, platform: str = sys.platform) -> Path:
    """Return the folder the save is kept in on this device.

    ``MAGICALLOCKS_HOME`` wins (for trying the game out with a throwaway save);
    then the phone's app storage; then ``%APPDATA%/MagicalLocks`` on Windows, or
    ``$XDG_DATA_HOME/magicallocks`` (by default ``~/.local/share/magicallocks``)
    elsewhere (:func:`savekit.place.save_dir`).
    """
    return place.save_dir("MAGICALLOCKS_HOME", "MagicalLocks", "magicallocks", environ, platform)
