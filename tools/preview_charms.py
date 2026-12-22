"""Give the preview's vaults one of each charm, to try them at once: ``task preview:charms``.

Only ever in a throwaway folder: it refuses unless ``MAGICALLOCKS_HOME`` names a folder
called ``.preview`` (the one ``task preview`` plays in), so a real save is never touched.
The charms are given as if beaten clocks had earned them (one of each kind, in turn), so
the vault still reads back as sound: it says no more were carried than were found.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from pathlib import Path

from magicallocks.modes import Mode
from magicallocks.vaultkeep import VaultFiles

PREVIEW = ".preview"


def give_charms(folder: Path, seed: int = 1) -> list[str]:
    """Give each mode's vault kept in ``folder`` (new, from ``seed``, if none) a charm of each kind.

    Returns what was given, a line for each vault.
    """
    said: list[str] = []
    files = VaultFiles(folder, said.append)
    for mode in Mode:
        vault = files.vault(seed, mode, None)
        kinds = vault.hoard.layout.charms
        vault.hoard.earned += len(kinds)
        for kind in kinds:
            vault.hoard.charms[kind] += 1
        vault.kept()
        names = ", ".join(kind.value for kind in kinds)
        said.append(f"{mode.label}: one more of each charm ({names})")
    return said


def main(environ: Mapping[str, str] | None = None) -> int:
    """Give the charms in the preview's folder; return the exit status."""
    home = (os.environ if environ is None else environ).get("MAGICALLOCKS_HOME", "")
    folder = Path(home)
    if not home or folder.name != PREVIEW:
        print(f"Refused: MAGICALLOCKS_HOME must be a folder called {PREVIEW}.", file=sys.stderr)
        return 1
    folder.mkdir(parents=True, exist_ok=True)
    for line in give_charms(folder):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
