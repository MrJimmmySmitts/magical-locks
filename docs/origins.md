# Magical Locks: how it began

Before Magical Locks was a game of its own, it was designed and built inside
[Number Go Up](https://github.com/MrJimmmySmitts/number-go-up), in that app's `docs/tavern-games.md`. These
are its sections from there, moved here unchanged on 2026-12-10 as the game's history.
Names and paths in them are the app's at the time. What the game is now is
[design.md](design.md).

## Minesweeper (built)

Now **Magical Locks**, a game of its own in
[magical-locks](https://github.com/MrJimmmySmitts/magical-locks): the same rules as a
magical lock (rune stones to dissipate, seals, traps), a fourth size (the vault) and
arcanist levels that open the bigger sizes; the app imports it, with the character's level
as the arcanist's ([town-square.md](town-square.md), phase 5c). What follows is how it was
built here.

Three difficulties, as in the original: Beginner (9 by 9, 10 mines), Intermediate (16 by
16, 40) and Expert (30 by 16, 99), picked above the field; the last one picked is
remembered. Click a square to uncover it, right-click to flag it. A number says how many of
the eight squares around it are mines, and a square with none opens its neighbours too,
spreading across the empty patch. Uncover every square that isn't a mine to win.

- **The first click is never a mine:** the mines are laid only then, and the clock starts
  then too (flagging first doesn't start it).
- **Chording:** clicking an uncovered number with at least as many flags around it as its
  number (either button) uncovers the rest of its neighbours; a wrong flag sets a mine off.
- **The counter** shows the mines less the flags placed. Winning flags every mine; losing
  shows them all, the one that went off on red, and marks wrong flags with a cross. No
  banner covers the field when it's over (the result is on the status line).
- **The record is the best time** at each difficulty, from wins only; a loss is still
  counted as played. Cabinets that work this way are `timed`; their cards say how many
  games were won.
- **A pause hides the field** (for any timed game), so stopping the clock doesn't buy
  thinking time.
