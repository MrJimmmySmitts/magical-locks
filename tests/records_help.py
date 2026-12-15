"""The fastest openings in a save, as the tests write and read them: milliseconds by variant."""

from __future__ import annotations

from recordkit.book import RecordBook
from recordkit.entry import Entry
from recordkit.ranking import Ranking

from magicallocks.save import Save


def book(times: dict[str, int]) -> RecordBook:
    """Return records with one opening at each variant, ``times`` in milliseconds."""
    records = RecordBook()
    for key, ms in times.items():
        records.note(key, Entry(0, ms / 1000, won=True), Ranking.FASTEST)
    return records


def times(save: Save) -> dict[str, int]:
    """Return the fastest opening at each variant in ``save``, in milliseconds."""
    return {
        key: round(board.best.seconds * 1000)
        for key, board in save.records.boards.items()
        if board.best is not None
    }
