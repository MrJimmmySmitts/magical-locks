"""How a stone is opened, and how it's sealed: the :class:`Controls` (no toolkit).

There are two ways to play, picked in the settings:

* **Standard** (the default), as Minesweeper has always been: a click opens a stone and a
  right-click seals it. A phone has no second button, so there a tap opens and a press and hold
  seals.
* **Hold to open**: a click or a tap seals, and a press and hold opens, so a slip costs nothing
  and the computer and the phone play the same.

Either way the first stone of a lock is opened by any touch, and touching a number opens the rest
round it. What a lesson or a tooltip says to do has marks for them (:data:`OPEN`,
:data:`SEAL`, :data:`TOUCH`), filled in for the controls in use (:meth:`Controls.put`).
"""

from __future__ import annotations

import re
from enum import Enum

OPEN = "{open}"
SEAL = "{seal}"
TOUCH = "{touch}"
"""Where words say how to open a stone, to seal it, and to touch a number."""
_MARK = re.compile(r"(^|[.!?] |\n)?\{(open|seal|touch)\}")


class Controls(Enum):
    """The controls in use: (how to open a stone, to seal it, to touch a number)."""

    CLICK = ("click", "right-click", "click")
    TAP = ("tap", "press and hold", "tap")
    HOLD_CLICK = ("press and hold", "click", "click")
    HOLD_TAP = ("press and hold", "tap", "tap")

    def __init__(self, to_open: str, to_seal: str, to_touch: str) -> None:
        """Unpack the member's value into named attributes."""
        self.ways = {"open": to_open, "seal": to_seal, "touch": to_touch}

    @classmethod
    def used(cls, *, hold: bool, touch: bool) -> Controls:
        """Return the controls in use: hold to open or standard, on a touch screen or not."""
        if touch:
            return cls.HOLD_TAP if hold else cls.TAP
        return cls.HOLD_CLICK if hold else cls.CLICK

    def put(self, words: str) -> str:
        """Return ``words`` with its marks filled in, a capital where one starts a sentence."""

        def fill(mark: re.Match[str]) -> str:
            starts, way = mark[1], self.ways[mark[2]]
            return way if starts is None else f"{starts}{way[0].upper()}{way[1:]}"

        return _MARK.sub(fill, words)
