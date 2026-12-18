"""The relics and lore pages hidden in the Vault of the Ancients (no toolkit).

Each is found once in a vault, and kept in the arcanist's collection for good
(:mod:`magicallocks.save`), whatever becomes of the vault. Their names and words
are placeholders, waiting to be written: change them here, never their ``key``,
which the save keeps.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Relic:
    """A relic or a lore page: kept under ``key``, shown as ``name`` with its ``words``."""

    key: str
    name: str
    words: str


PLACEHOLDER = "Still to be written."
RELICS = (
    *(Relic(f"relic-{n:02}", f"Relic {n}", PLACEHOLDER) for n in range(1, 13)),
    *(Relic(f"lore-{n:02}", f"Lore page {n}", PLACEHOLDER) for n in range(1, 13)),
)
"""Every relic and lore page, in the order the collection lists them."""
BY_KEY = {relic.key: relic for relic in RELICS}
"""Each relic, by its key."""
