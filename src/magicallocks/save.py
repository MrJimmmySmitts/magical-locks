"""The game's save: the arcanist's experience, the locks opened, the records (no toolkit).

The locks are counted by variant: a size and its mode (``"vault.zen"``), Hardcore's
the size's key alone (``"vault"``), as every lock was counted before there were
modes (:mod:`magicallocks.modes`), so an old save reads as Hardcore's records.
The records are a top 10 of the fastest openings at each variant (a recordkit
``RecordBook``); a save from before them, with only the fastest time of each,
reads as a board with that one opening on it.

The relics and lore pages found in vaults are kept here too (``relics``), so
they're the arcanist's for good, whatever becomes of the vault they were found in; so are
the shards earned in The Hourglass and the crystals filled with them
(:mod:`magicallocks.unlocks`).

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

from arcadeshell.spec import join_variant
from recordkit.book import RecordBook
from recordkit.entry import Entry
from recordkit.ranking import Ranking
from savekit import check, jsonfile, place
from savekit.check import DamagedError

from magicallocks.hourglass import HOURGLASS
from magicallocks.lock import SIZES, Size
from magicallocks.modes import MODES, Mode, size_key
from magicallocks.relics import BY_KEY
from magicallocks.unlocks import HOLDS

VERSION = 1
NAME = "save.json"
MOST_BYTES = 64 * 1024  # a save is a few hundred bytes
MOST_NUMBER = 10**12  # far beyond any count, time or experience
VARIANTS = tuple(join_variant(size, mode) for size, _name in SIZES for mode, _label in MODES)
"""Every size in every mode: the keys the save counts locks by."""
PICKED = (*VARIANTS, *(join_variant(HOURGLASS.key, mode) for mode, _label in MODES))
"""What the arcanist may have picked last: a size, or The Hourglass, in any mode."""
CLASSIC = tuple(
    variant for variant in VARIANTS if size_key(variant) != Size.ANCIENTS.key
)  # fmt: skip
"""Every size of Classic, in every mode (all but the vault)."""
WAYS = ("classic", "vault", "hourglass")
"""The ways to play: the keys of the spec's groups."""
LONGEST = len(VARIANTS)  # rows in any of its tables
FIRST = join_variant(Size.TRINKET.key, Mode.STANDARD.key)
"""The variant Classic starts at: the trinket, in Standard."""
VAULT = join_variant(Size.ANCIENTS.key, Mode.STANDARD.key)
"""The variant a new arcanist starts at: the Vault of the Ancients, in Standard."""


MS = 1000  # milliseconds in a second, as the fastest times were kept before the records


@dataclass
class Save:
    """Everything the game keeps between locks: counts and records by variant."""

    xp: int = 0
    size: str = VAULT  # the variant last picked: a size and its mode
    records: RecordBook = field(default_factory=RecordBook)  # the fastest openings
    played: dict[str, int] = field(default_factory=dict)
    opened: dict[str, int] = field(default_factory=dict)
    taught: bool = False  # the tutorial's been shown (offered once, the first time)
    toured: bool = False  # they've said how to begin, or seen the tour of the modes
    classic: str = FIRST  # the one last picked in Classic
    offered: list[str] = field(default_factory=list)  # the ways whose tutorial's been offered
    relics: list[str] = field(default_factory=list)  # found in vaults, kept for good
    shards: int = 0  # earned in runs of The Hourglass, all told
    crystals: dict[str, int] = field(default_factory=dict)  # those poured, by unlock

    def to_dict(self) -> dict[str, Any]:
        """Return the save as JSON can hold it."""
        return {
            "version": VERSION,
            "xp": self.xp,
            "size": self.size,
            "classic": self.classic,
            "records": self.records.to_dict(),
            "played": dict(self.played),
            "opened": dict(self.opened),
            "taught": self.taught,
            "toured": self.toured,
            "offered": list(self.offered),
            "relics": list(self.relics),
            "shards": self.shards,
            "crystals": dict(self.crystals),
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
        taught = _flag(data, "taught", bool(data.get("played")))
        toured = _flag(data, "toured", taught)
        size = check.choice(data.get("size", VAULT), "size", PICKED)
        return cls(
            xp=check.whole(data.get("xp", 0), "xp", MOST_NUMBER),
            size=size,
            classic=check.choice(
                data.get("classic", size if size in CLASSIC else FIRST), "classic", CLASSIC
            ),
            records=_records(data),
            played=_by_size(data, "played"),
            opened=_by_size(data, "opened"),
            taught=taught,
            toured=toured,
            offered=_offered(data, WAYS[:1] if toured else ()),
            relics=[
                check.choice(key, "relic", BY_KEY)
                for key in check.items(data, "relics", len(BY_KEY))
            ],
            shards=check.whole(data.get("shards", 0), "shards", MOST_NUMBER),
            crystals=_crystals(data),
        )


def _flag(data: Mapping[str, Any], name: str, before: bool) -> bool:
    """Return whether ``name`` has been shown (``before``: what a save from before it means).

    A save from before the tutorial has had it if any lock was played; one from before the
    tour of the modes, if it's had the tutorial.
    """
    shown = data.get(name, before)
    if not isinstance(shown, bool):
        raise DamagedError(f"{name} isn't true or false")
    return shown


def _offered(data: Mapping[str, Any], before: tuple[str, ...]) -> list[str]:
    """Return the ways whose tutorial's been offered (``before``: from before they were kept)."""
    if "offered" not in data:
        return list(before)
    return [check.choice(key, "offered", WAYS) for key in check.items(data, "offered", len(WAYS))]


def _crystals(data: Mapping[str, Any]) -> dict[str, int]:
    counts = check.counts(data, "crystals", len(HOLDS), MOST_NUMBER)
    for key in counts:
        check.choice(key, "crystals", HOLDS)
    return counts


def _records(data: Mapping[str, Any]) -> RecordBook:
    """Return the records ``data`` holds, or the fastest times an older save kept instead."""
    if "records" in data:
        book = RecordBook.from_dict(data["records"])
        for key in book.boards:
            check.choice(key, "size", VARIANTS)
        return book
    book = RecordBook()
    for key, ms in _by_size(data, "fastest").items():
        book.note(key, Entry(0, ms / MS, won=True), Ranking.FASTEST)
    return book


def _by_size(data: Mapping[str, Any], name: str) -> dict[str, int]:
    counts = check.counts(data, name, LONGEST, MOST_NUMBER)
    for key in counts:
        check.choice(key, "size", VARIANTS)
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
