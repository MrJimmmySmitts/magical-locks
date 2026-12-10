# Magical Locks: the design

Minesweeper, as a magical lock. The game began as Minesweeper in
[Number Go Up](https://github.com/MrJimmmySmitts/number-go-up), and became a game of its
own on 2026-12-08; Number Go Up imports it. The rules are the original's; what changed
is the look, the words, and the arcanist's levels.

How it began, inside Number Go Up, is in [origins.md](origins.md).

## The lock

A lock's face is a field of rune stones, each holding arcane energy, some hiding a
trap. Touch a stone to **dissipate** it:

- A trap goes off, and the lock stays shut: the game is over.
- Otherwise the stone shows the **energy** round it: how many of its eight neighbours
  hide traps. A stone with none spreads the dissipation to its neighbours, across the
  whole quiet patch, to its numbered edge.

**Seal** a stone you're sure hides a trap (the second button; a tap on the phone): a
sealed stone can't be dissipated by mistake. Dissipate every stone that isn't a trap to
**open** the lock, against the clock.

As in the original:

- **The first stone is never a trap.** The traps are set only after the first touch,
  round it, and the clock starts then (sealing doesn't start it).
- **Chording.** Touching a dissipated number with at least as many seals round it
  dissipates the rest of its neighbours at once; a wrong seal sets a trap off.
- **The counter** shows the traps less the seals placed. Opening a lock seals every
  trap; a trap going off shows them all, the one that went off flaring red, and crosses
  out the wrong seals.
- **The record** is the fastest opening of each size.

## Four sizes

| Size | Key | Stones | Traps | Opens at arcanist level |
| --- | --- | --- | --- | --- |
| Padlock | `beginner` | 9 by 9 | 10 | 1 |
| Chest | `intermediate` | 16 by 16 | 40 | 3 |
| Door | `expert` | 30 by 16 | 99 | 6 |
| Vault | `vault` | 30 by 24 | 150 | 8 |

The first three are the original's difficulties, and keep their keys, so records kept
under them carry on. The vault is new, about as thick with traps as the door.

## The arcanist

Each lock opened earns experience by its size: 1 for a padlock, 3 for a chest, 8 for a
door, 15 for a vault; a trap going off earns nothing. Level 2 takes 3 experience and each
level 3 more than the last (3, 9, 18, 30, 45, 63, 84), up to level 8, at which every
size is open.

A lock the arcanist can't open yet is **closed**: it shows its face with the level it
opens at, and touches do nothing. A size opened once stays open whatever the level, so
nothing played is taken away (in Number Go Up, where the character's level stands in
for the arcanist's, a size the player has won before stays open).

## The look

Placeholder shapes, until there's art. Stones still charged glow faintly violet; a
dissipated stone is flat, its number in its own colour (as in the original: 1 in the
theme's main colour, 2 green, 3 red, ...; each differs in both themes). A seal is an
amber star (✦); a trap is a violet dot, and the one that went off a red stone with a
flare round it. The themes are violet: light and dark, the dark first.

Big locks don't fit on a phone: drag to move round, pinch to zoom, and a map in the
corner shows the whole lock, the part in view outlined (arcadeshell's zooming board).

## The save

`save.json`: the arcanist's experience, the size last picked, and for each size the
locks played and opened and the fastest opening (in milliseconds). It's checked as it's
read; a damaged one is put aside as `save.json.damaged`, never deleted.
