"""What the jewellery box of The Hourglass says, on either screen (no toolkit)."""

from __future__ import annotations

from magicallocks.jewelbox import JewelBox
from magicallocks.unlocks import Glass

BOX_TITLE = "Jewellery box"
BOX_TIP = "Fill crystals with the shards from your runs, for a better start"
FROM_NEXT = "Each sector you clear is a shard. A full crystal counts from your next run."
ADD_ONE = "Add 1"


def shards_text(count: int) -> str:
    """Return ``count`` shards, in words."""
    return f"{count} {'shard' if count == 1 else 'shards'}"


def button_text(glass: Glass) -> str:
    """Return the words of the button that opens the box: the shards there are to pour."""
    return f"Shards · {glass.shards}"


def picked_title(box: JewelBox) -> str:
    """Return the picked unlock's name, and how many of its crystals are full."""
    unlock = box.picked
    return f"{unlock.name} · {box.glass.times(unlock.key)} of {unlock.most}"


def crystal_text(box: JewelBox) -> str:
    """Return how full the picked unlock's next crystal is."""
    crystal = box.glass.filling(box.picked.key)
    if crystal is None:
        return "Every crystal is full"
    return f"{crystal.shards} of {shards_text(crystal.holds)} in this crystal"


def fill_text(box: JewelBox) -> str:
    """Return the words of the button that pours in all that fits.

    Short, so on a phone the buttons stay side by side and never move under a finger.
    """
    crystal = box.glass.filling(box.picked.key)
    if crystal is None or not box.fits:
        return "Fill it"
    fills = crystal.shards + box.fits == crystal.holds
    return f"{'Fill it' if fills else 'Add all'} · {box.fits}"
