# Magical Locks

Open a lock's stones without setting off its traps. Each lock is a face of
rune stones, some hiding a trap: touch a stone to open it, and the number it
shows is how many traps are round it. Mark the stones you're sure hide traps, and open
every other stone, against the clock, to open the lock. Twelve sizes, from a
six-by-six trinket to the archive (twelve thousand stones, solved a sector at a time), all open from the start. First of all is the
**Vault of the Ancients**, a long game of 331,776 stones in 81 walled zones, uncovered from
the middle outward, each with lives of its own: too many traps in a zone and it starts
again, while the rest of the vault stays as it is. Every sector solved gives a charm, and a special one three (a ward
against a trap, a scrying stone that finds a trap in a sector, a heart for a life more, a
dowsing rod that finds a trap the numbers already prove; a trap a charm finds is sealed
for good), used in one touch from the buttons under the lock. It hides
keys to six locked zones, and relics and lore pages for your collection. Every zone past
the middle has a guardian sector (more traps, and perhaps a relic) and two sectors marked with
runes: Cross, Far-sight, or Timed (solve it within 90 seconds); the middle zone
has a Cross and a Far-sight. (Veiled is resting for now: its sectors are plain.) Play in
Standard (five lives: a trap resets what you haven't solved), Zen (no end of lives) or
Hardcore (one trap and it stays shut). When a trap goes off and the lock resets, play
stops, the clock too, on the mistake: the trap, every other trap (in a vault, the zone's)
and any wrong seal, until your next click or tap. The rules are
Minesweeper's, and no lock needs a guess: the first stone always opens a patch of them,
and the traps are dealt so that reasoning alone opens the rest.

Free, offline and private: no accounts, servers or tracking. For Windows, Linux and
Android. It's also a game in [Number Go Up](https://github.com/MrJimmmySmitts/number-go-up),
which imports it. The design: [docs/design.md](docs/design.md).

**The Hourglass** is a run against the clock instead: outward from the middle, sector by
sector, with three lives. Each sector cleared turns a little sand back and gives a charm or a bonus, and
each level is a pick of three upgrades. Each sector is also a shard, to pour into the
crystals of a jewellery box for a better start. (It's new: no records are kept yet, while its numbers
are tuned.)

## Play

- **Windows:** download `MagicalLocks-<version>-setup.exe` from the
  [releases](https://github.com/MrJimmmySmitts/magical-locks/releases) and run it. It isn't
  signed yet, so if **Windows protected your PC** appears, choose **More info**, then **Run
  anyway**. It installs for you only, with no admin password. Rather not install? Unpack the
  zip anywhere and run `MagicalLocks`.
- **Linux:** download the tar.gz, unpack it anywhere and run `MagicalLocks`.
- **Mac:** there's no Mac download on the releases, only a test build for testers with Apple
  silicon: [docs/mac.md](docs/mac.md).
- **From the source:** with Python 3.11+,
  `python -m pip install -r requirements/app.txt -e .` then `python -m magicallocks`
  (`--light` for the light theme).
- **Android:** install the APK from the releases (allow installing from your browser
  or files app when asked).

It opens on its title menu: **Carry on the vault** (the Vault of the Ancients you kept,
in the mode you last played), **Play** (The Vault, The Hourglass or Classic, each where you left
it), **Tutorials** (one for each),
**Locks** (what you've opened, and your fastest times), **Relics** (what you've found),
and on the computer **Tester form** (questions about the game, opened in your browser: save
your answers and email them) and **Quit**, with **Settings** (the controls, and on the computer the
theme and full screen). Esc or the Menu
button goes back to it from a lock.

New to it? The first time you press Play it asks: **Show me how** opens a practice lock,
**I'll work it out** The Vault. The Vault and The Hourglass each ask the same the
first time you pick them: The Vault's practice lock has two small zones, charms to try and a rune, The
Hourglass's four small sectors, falling sand and an upgrade to pick. Nobody has to take a
tutorial, and they're always there: **Tutorials** on the title menu, and first in each mode's list.

A practice lock is played freely: a card says what each move did and why, with
the stones it means ringed or glowing, and a box round all a number touches. Classic's
lights a move to try until you've sealed a trap and opened the rest round a number.
After that, **Show me a move** lights the next one the numbers prove. On the computer, rest the
pointer on a stone there or in the trinket for what it is and what a click does; in the vault,
on a marked sector or a covered zone. A practice lock counts toward nothing and never ends in a loss.

**Compendium**, beside the title in every mode, says what each word, charm, rune and upgrade means.

The controls are Minesweeper's: click a stone to open it, right-click to seal a trap (on a
phone, tap to open, press and hold to seal), and click a number to open the rest round it once
it has as many seals. The first touch always opens. **Settings** has another way, **Hold to
open**: a click or tap seals and a press and hold opens, so a slip costs nothing. On the
computer, double-click a finished lock (or press Enter) to play again; Space pauses; Esc
goes back to the title menu. Drag to move round a big lock, and pinch (or turn the wheel) to zoom; you can drag
past its edge until the edge is in the middle of the screen, and a gold rim shows where
the lock ends. A lock that fits the screen at a size to tap doesn't zoom at all. Map (or
M) shows the whole lock: tap a place to go there.

Your progress is kept in `save.json` (the settings beside it, in `settings.json`): `%APPDATA%\MagicalLocks` on Windows,
`~/.local/share/magicallocks` on Linux and Macs, the app's own storage on Android. A Vault of the
Ancients is kept beside it as you play (`vault-standard.json`, and one for each mode), and
carries on where you left it; **Abandon vault** (shown while you play one) gives it up,
after asking, and begins a new one. **Charms** (shown with it) tells what the charms do (the buttons under the lock, or the keys
1 to 4, use them),
and lists the relics and lore pages you've found, which are yours for good.

## Work on it

The tasks are in `Taskfile.yml` ([taskfile.dev](https://taskfile.dev)): `task --list`.

| When | Task |
| --- | --- |
| Once | `task setup` (the game editable, the libraries at their tag, the tools) |
| Changing a library too | `task setup:kits` (alloworld-kits beside this repository, editable) |
| While working | `task fix`, `task test -- -k name`, `task preview` (a throwaway save in `.preview/`), `task preview:charms` (the same, with one more of each charm in every mode's vault), `task phone` (the phone's screen in a window) |
| Changing code that should change nothing in play | `task record` before (every size, mode, tutorial, run, vault and menu, played from fixed seeds: `tools/scenes.py`), `task record:check` after: it says which scenes play or look different, and from what second |
| After changing the controls, or adding a charm, an upgrade or a piece | `task design` (AlloEngine renews its parts of [docs/design.md](docs/design.md); the rest is written by hand, in the same nine sections as every game's) |
| Before every commit | `task check` |
| Builds | `task build:desktop` (on Windows it needs [Inno Setup 6](https://jrsoftware.org/isdl.php) for the installer: `winget install JRSoftware.InnoSetup`), `task build:android` (on Windows, an administrator's PowerShell) |

GitHub Actions (`.github/workflows/checks.yml`) runs `task check` on Linux for a pull
request (not a draft, and not one that changes only docs), and nothing again on merge.
Windows and the known-vulnerability check run every Monday and by hand (Actions,
Checks, Run workflow): `task check` on your own computer is the real gate.

### Layout of the `magicallocks` package

| Module | What's in it |
| --- | --- |
| `lock` | A lock's rules (Minesweeper's), its twelve sizes, lives and resets (no toolkit, like everything but the apps) |
| `modes` | Standard, Zen and Hardcore: the lives each gives, and the variant keys they're joined into |
| `setting`, `solver` | Dealing the traps round the first touch (and what's known, after a reset) so no guess is needed, and the reasoner that checks it |
| `sectors` | The big locks' sectors, solved one at a time |
| `vault` | The Vault of the Ancients: zones walled apart, dealt one at a time, uncovered as they're cleared, each with its own lives |
| `guided`, `lessons` | A lesson: a small lock played freely, each move explained; the lessons listed before the sizes |
| `lessoncard` | The card under a lesson's stones: a page of two pieces, its words and its button |
| `walled`, `vaultlesson`, `runlesson`, `coachmodes` | The tutorials of The Vault and The Hourglass: a lesson walled into parts, what each mode adds to it, and what they say |
| `modemenu` | The menu of modes after Play, the tutorials' menu, and offering a mode's tutorial the first time |
| `reasoning`, `coach` | What the numbers in sight prove, a step at a time; what a lesson says of each move, and the move it shows |
| `tips` | The tooltips: what the stone, sector or zone under the pointer is |
| `arcanist`, `levels` | Who's at the lock (where their vaults are kept, the controls they use), and `make_lock()` |
| `controls` | The two ways to play, standard and hold to open, and putting them in what a lesson or tooltip says |
| `compendium` | What the game's words mean, a page for each mode (`tests/test_compendium.py` checks every charm, rune, upgrade and unlock is there) |
| `vaultmap`, `finds`, `hoard`, `relics` | The vault's zones and sectors; what the seed hides in it (keys to sealed zones, relics) and where; the charms its sectors pay, and what's found and carried; the relics and lore pages |
| `runes`, `vaultclocks` | The altered sectors' rules (what a number counts there) and the table the dealer reasons with; the timed sectors' clocks |
| `hourglass`, `upgrades`, `runcharms`, `runwords` | A run of The Hourglass: its sectors, sand, lives and experience; the upgrades each level offers; the charms it carries, each a class of its own; what it says |
| `runrules` | What an upgrade or an unlock in force can do in a run (a `Rule`, AlloEngine's role for what's told of each moment): each is a class of its own |
| `unlocks`, `glasskeep` | The shards runs earn and the crystals they fill; keeping them, here or in an app |
| `jewelbox`, `pouring`, `glasswords` | The jewellery box while it's open, how shards are seen pouring into it, and what it says |
| `handling` | What the charm buttons and the pick of three do, in a vault or a run |
| `practice` | What's played without being noted: the lessons, and for now the runs |
| `charms`, `zonecharms` | What a charm is (an `Action`, AlloEngine's role for something done), and the scrying stone; the vault's charms, each a class of its own, used alike by the vault and its tutorial |
| `vaultnews`, `vaultcharms` | What a vault says just after something happens; using the charms carried (part of the vault), and its zone as a charm sees it |
| `vaultwords` | What a vault says over its stones, its charms' buttons under the lock, and the collection |
| `vaultform`, `vaultkeep` | A vault as it's kept between sessions (compact, checked as it's read back), and the files each mode's is kept in |
| `dowsing` | The traps the numbers in sight prove, one number or two at a time: what a dowsing rod seals |
| `vaultuse` | Using a charm and abandoning a vault, the rules every Charms and Abandon vault button follows (the game's or an app's) |
| `progress` | Experience from locks opened, and the arcanist's level (a measure; it opens nothing) |
| `palette` | The light and dark themes: a purple-black dark lit by deep arcane purple, a plain light; which one a lock is drawn in inside another app |
| `drawing/` | Drawn through sketchkit's `Sketch`: `jewels` (the jewellery box, a page of pieces that draw themselves and are picked by a press), `done` (what's finished with, faded), `lock` (the stones in sight, the map screen, the counter, the lives), `zones` (the vault's walls and covered zones, and its map, drawn by sector), `marks` (its guardians and runes), `guided` (a lesson's spotlight, card and button), `glow` (the dark theme's glows and sparkles), `menus` (the title menu's look: drifting light, glitter, glowing buttons), `dress` (a lock drawn in the game's own colours, whatever the host's) |
| `save`, `ledger` | The save file (checked as it's read), and noting a finished lock in it |
| `words` | What's said: a finished lock, the arcanist, the locks opened |
| `spec`, `keeper` | The game as arcadeshell's screens show it, and the host they're given over the save and the settings |
| `app`, `title`, `settings`, `settingsmenu` | The game as an app of its own (arcadeshell's `App`), its title menu (menukit's), its settings (settingskit's) and their screen |
| `modestour`, `replay` | The tour of the modes (arcadeshell's spotlight, on sample locks), for an app that holds the game; the hidden button that shows it here, for testing |
| `testform`, `tester-form.html` | The tester form, one offline page (its questions are the `SECTIONS` list in its script), and opening it in the browser with the version and system filled in |
| `embed` | Everything another app takes to hold the game (Number Go Up): the game without the title menu, the settings or the save; `tests/test_embed.py` checks it brings none of them in |
| `desktop/` | The Qt app: `main` (arcadeshell's window, with the buttons), `vaultbar` (Charms and Abandon vault), `glassbar` (Shards, which opens `jewelbox`) and `compendium`, for any game page, `tips` (the tooltips over the stones and figures) and `smoke` (the built game's check of itself) |
| `phone/` | The Flet app: `app` (arcadeshell's phone frame, with the buttons), `vaultbar` (Charms and Abandon vault), `glassbar` (Shards, which opens `jewelbox`) and `compendium`, for any game screen |

The libraries are from [alloworld-kits](https://github.com/MrJimmmySmitts/alloworld-kits),
asked for by version range in `pyproject.toml` (any release in it will do, so an app
takes a kits fix without waiting for this game) and pinned by tag in
`requirements/libs.txt`, the one tested here: `arcadekit` (the game
core), `sketchkit` (drawing), `arcadeshell` (the game's screens on the desktop and
the phone, the app's frame, and the records popped up after a win), `menukit` (the
title menu, made of `hudkit`'s pieces), `settingskit` (the settings), `savekit` (the save: where it's
kept, written whole, checked when read) and `recordkit` (the records: a top 10 of the
fastest openings of each size in each mode).

### Releases

Bump the version in `pyproject.toml`, `mobile/pyproject.toml` and
`magicallocks.__version__` (a test checks they agree), commit, then push a tag such as
`v0.2.0`: the Release workflow builds the
downloads and makes a draft release to check and publish. The Windows build leaves out what
the game doesn't use (`packaging/magicallocks.spec`), so its installer is small enough to send
on Discord (20 MB); the built game checks itself before it's packed (`desktop.smoke`). The APK is signed with the
upload key in the repository's Actions secrets (`ANDROID_UPLOAD_KEYSTORE_BASE64`,
`ANDROID_UPLOAD_KEY_ALIAS`, `ANDROID_UPLOAD_KEYSTORE_PASSWORD`,
`ANDROID_UPLOAD_KEY_PASSWORD`); without them it's debug-signed, which phones install
all the same. The Android build reuses the downloads that the Android downloads workflow
keeps on `main`, and `tools/retry_downloads.py` waits and builds again if Maven still
refuses one ("429 Too Many Requests").

## Licence

Proprietary: © 2026 AlloWorld, all rights reserved. See [LICENSE](LICENSE) for the end-user licence.
