"""Magical Locks on the desktop: double-click to play (or ``python MagicalLocks.pyw``).

It plays in the game's own environment (``.venv``, made by ``task setup``) when
there is one, whatever Python opened it.
"""

import os
import subprocess
import sys
from pathlib import Path

OWN = Path(__file__).resolve().parent / ".venv"
OWN_PYTHON = OWN / ("Scripts/pythonw.exe" if os.name == "nt" else "bin/python")

if OWN_PYTHON.exists() and Path(sys.prefix).resolve() != OWN.resolve():
    command = [str(OWN_PYTHON), __file__, *sys.argv[1:]]
    raise SystemExit(subprocess.call(command))  # noqa: S603 - the game's own Python, on this file

from magicallocks.desktop.main import main  # noqa: E402 - once in the game's own Python

raise SystemExit(main())
