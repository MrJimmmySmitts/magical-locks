"""The game's own place for the arcanist's Vaults of the Ancients: a file for each mode.

A vault is kept beside the save (:mod:`magicallocks.save`), in a file of its own
for each mode (``vault-standard.json``), so the save stays small and a damaged
vault never costs the arcanist their records. It's written whole each time the
vault hands itself over (:class:`~magicallocks.vault.Vault`), as
:mod:`magicallocks.vaultform` writes it, and checked when read: a file too big,
not JSON, or not a vault that adds up is put aside (``.damaged``), never deleted,
and a new vault is started, saying why (as it is when the file can't be read at
all). Once a vault opens, its file goes: the next is a new vault, as it is when the
arcanist abandons one (:meth:`VaultFiles.forget`).

A vault not yet open to the arcanist isn't read or kept.
"""

from __future__ import annotations

from collections.abc import Callable, Collection
from pathlib import Path
from typing import Any

from savekit import jsonfile

from magicallocks.lock import Closed
from magicallocks.modes import Mode
from magicallocks.vault import Vault
from magicallocks.vaultform import from_form, to_form

MOST_BYTES = 2 * 1024 * 1024  # a vault cleared to its edges is a few hundred kilobytes


class VaultFiles:
    """The vaults kept in ``folder``; what goes wrong is said to ``tell``."""

    def __init__(
        self,
        folder: Path,
        tell: Callable[[str], None],
        relics: Callable[[Collection[str]], None] = lambda _found: None,
    ) -> None:
        """Keep the vaults in ``folder`` (made when the first is written).

        ``relics`` hears the relics found in a vault each time it's kept, for the
        arcanist's collection.
        """
        self.folder = folder
        self.tell = tell
        self.relics = relics

    def path(self, mode: Mode) -> Path:
        """Return the file ``mode``'s vault is kept in."""
        return self.folder / f"vault-{mode.label.lower()}.json"

    def vault(self, seed: int, mode: Mode, closed: Closed | None) -> Vault:
        """Return the vault kept in ``mode`` (new, from ``seed``, if none), kept as it changes."""
        if closed is not None:
            return Vault(seed, closed, mode)
        path = self.path(mode)
        written: dict[str, Any] = {}  # the zones as last written (only those changed are again)

        def keep(vault: Vault) -> None:
            self._write(path, vault, written)

        def read(data: object) -> Vault:
            vault = from_form(data, mode, None, keep)
            if isinstance(data, dict):  # (it is: from_form checked it)
                written.update(data.get("zones", {}))
            return vault

        try:
            found, why = jsonfile.load(path, read, lambda: None, MOST_BYTES)
        except OSError as error:  # (such as a file where its folder should be)
            self.tell(f"The kept vault couldn't be read ({error.strerror or error}).")
            return Vault(seed, None, mode, keep)
        if why:
            self.tell(f"The kept vault was damaged ({why}), so a new one begins.")
        return found if found is not None else Vault(seed, None, mode, keep)

    def forget(self, mode: Mode) -> None:
        """Let ``mode``'s kept vault go (abandoned): the next is a new one."""
        try:
            self.path(mode).unlink(missing_ok=True)
        except OSError as error:
            self.tell(f"The vault couldn't be let go ({error.strerror or error}).")

    def _write(self, path: Path, vault: Vault, written: dict[str, Any]) -> None:
        """Keep ``vault`` at ``path``, or once it's open, let its file go."""
        self.relics(vault.hoard.relics)
        try:
            if vault.won:
                path.unlink(missing_ok=True)
            else:
                jsonfile.write(path, to_form(vault, written))
        except OSError as error:
            self.tell(f"The vault couldn't be kept ({error.strerror or error}).")
