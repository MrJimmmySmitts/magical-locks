"""The vault's buttons on a game page (Qt): **Charms** and **Abandon vault**.

They go beside the title of arcadeshell's :class:`~arcadeshell.qt.page.GamePage`
(its ``extras``) and show only while a Vault of the Ancients is played. Charms
pops up the charms carried, to use one (:func:`magicallocks.vaultuse.use_charm`),
and the relics found; Abandon vault asks first, then lets the vault go
(:func:`magicallocks.vaultuse.abandon`) and begins a new one. They need only the
page, where the vaults are kept, the relics found and somewhere to say things, so
an app showing the game on its own page can have them too.
"""

from __future__ import annotations

from collections.abc import Callable, Collection
from typing import TYPE_CHECKING

from arcadeshell.qt.style import set_kind
from PySide6.QtWidgets import QMessageBox, QPushButton

from magicallocks.finds import CHARMS as CHARM_KINDS
from magicallocks.vault import Vault
from magicallocks.vaultuse import abandon, in_play, use_charm
from magicallocks.vaultwords import CHARMS, RELICS_BUTTON, charm_label, charms_text, relic_lines
from magicallocks.words import ABANDON, ABANDONED, abandon_question

if TYPE_CHECKING:
    from arcadeshell.qt.page import GamePage

    from magicallocks.arcanist import VaultKeeping


class VaultButtons:
    """Charms and Abandon vault, on ``page``: the vaults kept in ``vaults``."""

    def __init__(
        self,
        page: GamePage,
        vaults: VaultKeeping | None,
        relics: Callable[[], Collection[str]],
        say: Callable[[str], None],
    ) -> None:
        """Put the buttons beside ``page``'s title; ``relics`` gives those found, ``say`` hears."""
        self.page = page
        self.vaults = vaults
        self.relics = relics
        self.say = say
        self.charms = QPushButton(CHARMS)
        set_kind(self.charms, kind="secondary", size="small")
        self.charms.setToolTip("Use a ward, a scrying stone or a heart; see the relics found")
        self.charms.clicked.connect(lambda _checked=False: self.show_charms())
        self.abandon = QPushButton(ABANDON)
        set_kind(self.abandon, kind="secondary", size="small")
        self.abandon.setToolTip("Give up this vault and begin a new one")
        self.abandon.clicked.connect(lambda _checked=False: self.abandon_vault())
        page.extras.addWidget(self.charms)
        page.extras.addWidget(self.abandon)
        page.view.changed.connect(self.show)
        self.show()

    def show(self) -> None:
        """Show the buttons only while a vault is played."""
        shown = in_play(self.page.view.game)
        self.charms.setVisible(shown)
        self.abandon.setVisible(shown)

    def abandon_vault(self) -> bool:
        """Ask, then abandon the vault in play and begin a new one; return whether it was."""
        game = self.page.view.game
        if not isinstance(game, Vault) or not in_play(game):
            return False
        sure = QMessageBox.question(
            self.page, ABANDON, abandon_question(game),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )  # fmt: skip
        if sure != QMessageBox.StandardButton.Yes or not abandon(game, self.vaults):
            return False
        self.page.new_game()
        self.say(ABANDONED)
        return True

    def show_charms(self) -> QMessageBox | None:
        """Pop up the charms carried: use one, or see the relics; return the pop-up."""
        game = self.page.view.game
        if not isinstance(game, Vault) or not in_play(game):
            return None
        box = QMessageBox(self.page)
        box.setWindowTitle(CHARMS)
        box.setText(charms_text(game))
        uses = {}
        for kind in CHARM_KINDS:
            button = box.addButton(charm_label(game, kind), QMessageBox.ButtonRole.ActionRole)
            button.setEnabled(game.hoard.ready(kind))
            uses[button] = kind
        relics = box.addButton(RELICS_BUTTON, QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        chosen = box.clickedButton()
        if chosen is relics:
            self.show_relics()
        elif chosen in uses:
            said = use_charm(game, uses[chosen])
            if said:
                self.say(said)
        return box

    def show_relics(self) -> QMessageBox:
        """Show the relics and lore pages found, until OK; return the box."""
        box = QMessageBox(self.page)
        box.setWindowTitle(RELICS_BUTTON)
        box.setText("\n".join(relic_lines(self.relics())))
        box.exec()
        return box
