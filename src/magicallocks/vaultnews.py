"""What a Vault of the Ancients says over its stones, just after something happens (no toolkit).

:class:`ZoneNews` is the vault's own :class:`~magicallocks.lock.News`: a sector or
a zone cleared, a trap gone off, a find, or something a charm or a clock did
(:class:`Event`). :mod:`magicallocks.vaultwords` puts it into words.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from magicallocks.finds import Find, Kind
from magicallocks.lock import News


class Event(Enum):
    """Something a charm or a clock did, said for a moment."""

    SOAKED = "soaked"  # a ward soaked up a trap
    TIMED_OUT = "timed out"  # a timed sector's clock ran out
    BEAT = "beat"  # a timed sector solved in time
    SCRIED = "scried"  # a scrying stone found a trap
    NONE_SCRIED = "none scried"  # a scrying stone found no trap left to find
    UNDEALT = "undealt"  # a scrying stone touched a zone not dealt yet
    WARDED = "warded"  # a ward was raised
    MENDED = "mended"  # a heart gave a life
    DOWSED = "dowsed"  # a dowsing rod sealed a trap the numbers prove


@dataclass(frozen=True)
class ZoneNews(News):
    """What just happened in a zone: a sector or the zone cleared, or a trap.

    ``sectors_left`` counts the zone's sectors; ``zones_left`` is set when the
    zone is cleared, ``lost`` when a trap took its last life, ``found`` when a
    sector solved held a key or a relic, ``charms`` to those it paid, and ``event`` when
    a charm did something.
    """

    zones_left: int | None = None
    lost: bool = False
    found: Find | None = None
    charms: tuple[Kind, ...] = ()
    event: Event | None = None
