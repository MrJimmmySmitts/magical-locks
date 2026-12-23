"""The tester form: a page of questions, opened in the player's browser (no toolkit).

``tester-form.html`` is the whole form in one file: how the game looks and plays, its balance
and whether it's worth coming back to. It loads nothing and sends nothing; the tester saves
their answers as a file and emails it. :func:`open_form` puts a copy beside the save, with the
game's version and the computer's system filled in, and opens that: the copy has one place
whatever version is installed, so the browser finds the answers begun before.
"""

from __future__ import annotations

import sys
import webbrowser
from importlib import resources
from pathlib import Path

from magicallocks import __version__

NAME = "tester-form.html"
BLANKS = '<body data-version="" data-system="">'
"""What the page has for the game to fill in."""
SYSTEMS = {"win32": "Windows", "linux": "Linux", "darwin": "Mac"}
"""The form's names for the systems it asks about, by Python's."""


def form_page(system: str = sys.platform) -> str:
    """Return the form's HTML, with the version and ``system`` (as Python names it) filled in."""
    page = resources.files("magicallocks").joinpath(NAME).read_text(encoding="utf-8")
    known = SYSTEMS.get(system, "")
    return page.replace(BLANKS, f'<body data-version="{__version__}" data-system="{known}">')


def open_form(folder: Path) -> tuple[str, ...]:
    """Put the form in ``folder`` and open it in the browser; return what to tell the player.

    The words say where the file is either way: a browser can fail to open and not say so.
    """
    path = folder.resolve() / NAME
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(form_page(), encoding="utf-8")
    except OSError as problem:
        return ("The form couldn't be written:", str(problem))
    try:
        opened = webbrowser.open(path.as_uri())
    except (OSError, webbrowser.Error):
        opened = False
    first = "The form is open in your browser." if opened else "No browser would open the form."
    return (
        first,
        "Answer what you like, save your answers,",
        "and email the file to hello@alloworld.com.au.",
        "",
        "If you can't see it, open this file yourself:",
        str(path),
    )
