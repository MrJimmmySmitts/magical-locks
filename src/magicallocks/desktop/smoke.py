"""The built game's check of itself: ``MagicalLocks --smoke-test report.txt``.

The Windows build leaves out what the game doesn't use (packaging/magicallocks.spec), and a
file left out wrongly shows only once the built program runs. So tools/build_desktop.py runs
this in it before packing it: it opens the window with a throwaway save, touches
the first game (the tutorial), draws the window and reads the tester form, then writes ``ok``
or what went wrong.
"""

from __future__ import annotations

import tempfile
import traceback
from pathlib import Path
from typing import Any

from arcadeshell.app import App
from arcadeshell.qt.app import GameWindow
from PySide6.QtWidgets import QApplication

from magicallocks.save import NAME
from magicallocks.testform import form_page

OPTION = "--smoke-test"


def smoke_test(app: App[Any], report: Path) -> int:
    """Open ``app``, play a touch and draw it; write how it went to ``report``.

    Returns:
        The exit status: 0 if all went well.
    """
    try:
        with tempfile.TemporaryDirectory() as folder:
            _play(app, Path(folder) / NAME)
        form_page()  # (a file beside the code: read, so a build without it fails)
    except Exception:  # noqa: BLE001 - whatever went wrong is what the report is for
        report.write_text(traceback.format_exc(), encoding="utf-8")
        return 1
    report.write_text("ok\n", encoding="utf-8")
    return 0


def _play(app: App[Any], save: Path) -> None:
    qt = QApplication.instance() or QApplication([])
    window = GameWindow(app, save, seed=1)
    window.show()
    window.play()
    play = window.page.view.play
    if play is None:
        raise RuntimeError("no lock was dealt")
    before = play.look()
    play.game.point(play.game.width / 2, play.game.height / 2)
    qt.processEvents()
    drawn = window.grab()
    window.close()
    if drawn.isNull() or play.look() == before:
        raise RuntimeError("the window drew nothing, or the lock didn't answer a touch")
