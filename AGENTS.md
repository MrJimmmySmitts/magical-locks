# Working on Magical Locks

For anyone, person or coding agent, changing this repository. README.md describes the
game and its layout; docs/design.md, its design (`task design` renews the parts AlloEngine writes). The tasks are in `Taskfile.yml`.

## The project

A standalone game (the desktop with Qt, Android with Flet) that Number Go Up also
imports. It must never import Number Go Up: what the app brings (the character's level,
the sizes won before, synced records) comes in through `Arcanist` and its own
arcadeshell host. Free and offline-only: no accounts, servers or tracking.

- `src/magicallocks/`: the game. Everything but `desktop/` (Qt) and `phone/` (Flet) is
  toolkit-free; `tests/test_layout.py` checks it.
- The libraries are alloworld-kits' (`arcadekit`, `sketchkit`, `arcadeshell`,
  `savekit`), pinned by tag in `requirements/libs.txt` and asked for by version range in
  `pyproject.toml` (the next minor version is out: a breaking change).
  Code general enough for another game goes there, not here.
- `mobile/`: the Android project. `mobile/src/magicallocks` and the libraries there are
  copies made by the build: never edit them.
- The sizes' keys (`beginner`, `intermediate`, `expert`) are the original's
  difficulties: Number Go Up keeps its records under them, so never change them.

## Standards (as alloworld-kits and Number Go Up)

- **One module per concern**, under about 400 lines.
- **Style**: PEP 8 at 99 columns, Google-style docstrings on every public module, class
  and function. Run `task fix`, then `task check` before every commit: lint, types (the
  tests too), dead code (vulture, with a checked allow-list), dependencies, bandit, and
  the tests with coverage (at least 90%).
- **Suppressions say why**: `# noqa: N802 - Qt's name`.
- **Data from outside is hostile until checked**: the save file is read through
  `Save.from_dict`, which refuses anything of another shape or size; test it with
  something hostile.
- **No secrets in the repository**: signing keys and passwords stay in Actions secrets.
- **Tests** for every change, at the level where it can break: the rules, the levels,
  the save, the keeper, the drawing, the desktop window (Qt offscreen) and the phone
  screen (a stand-in page).
- **Versions** have three parts, [Full Release].[Major Update].[Minor Update] (`0.12.3`),
  and never a fourth. Full Release stays 0 until the game is finished: 1.0.0 is the
  final version. A feature release (something new to play) bumps the Major Update and
  resets the Minor (`0.12.3` to `0.13.0`); fixes, tuning and small changes bump the Minor
  Update (`0.12.3` to `0.12.4`). Each part goes up to 99. A release bumps `pyproject.toml`,
  `mobile/pyproject.toml` and `magicallocks.__version__` together; push the tag only when asked.

## Commits

One sensible commit per piece of work: a short summary line, then what changed and why.
Write the message to a file and use `git commit -F <file>` (on Windows, never a
PowerShell here-string or a pipe). Asking for a commit includes pushing it.
