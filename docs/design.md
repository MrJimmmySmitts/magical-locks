# Magical Locks: the design

Minesweeper, as a magical lock. The game began as Minesweeper in
[Number Go Up](https://github.com/MrJimmmySmitts/number-go-up), and became a game of its
own on 2026-12-08; Number Go Up imports it. The rules are the original's; what changed
is the look, the words, the arcanist's levels, locks far bigger than the original's, and
modes in which a trap costs a life rather than the lock.

How it began, inside Number Go Up, is in [origins.md](origins.md).

## The lock

A lock's face is a field of rune stones, each holding arcane energy, some hiding a
trap. Touch a stone to **dissipate** it:

- A trap goes off. In Hardcore the lock stays shut: the game is over. In Standard and
  Zen the lock resets (see [Modes](#modes)).
- Otherwise the stone shows the **energy** round it: how many of its eight neighbours
  hide traps. A stone with none spreads the dissipation to its neighbours, across the
  whole quiet patch, to its numbered edge.

**Seal** a stone you're sure hides a trap (the second button; a tap on the phone): a
sealed stone can't be dissipated by mistake. The first touch of a lock always
dissipates, whichever button (or a tap): there's nothing to seal yet, and holding a
finger down to start felt clumsy. Dissipate every stone that isn't a trap to
**open** the lock, against the clock.

As in the original:

- **The first stone is always quiet.** The traps are set only after the first touch,
  none on it or round it, so it's a 0 and opens a patch; the clock starts then.
- **No lock needs a guess.** The traps are dealt only where the lock can be opened by
  reasoning alone from that first stone, as some old versions promised
  (`setting`, `solver`). A reasoner plays the deal, looking only at the numbers a
  player would see: one number at a time, two numbers sharing stones, and the traps
  left. Where it gets stuck, a trap beside the stuck border is moved out of sight
  and it tries again; a deal it can't mend is dealt afresh. After a move the reasoner
  doesn't start over: it goes back only to the first round that looked at a number the
  move changed, and it only looks again at numbers round what changed, so a deal costs
  about what it changes. On a computer it takes about 0.05 s for a sanctum and 0.3 to
  0.4 s for an archive (from 1.3 to 2.5 s before it resumed), once, on the first touch;
  a phone is several times slower. The reasoner is careful rather than clever, so it
  sometimes passes over a lock a strong player could open; it never deals one that
  needs a guess.
- **Chording.** Touching a dissipated number with at least as many seals round it
  dissipates the rest of its neighbours at once; a wrong seal sets a trap off.
- **The counter** shows the traps less the seals placed. Opening a lock seals every
  trap; a trap going off shows them all, the one that went off flaring red, and crosses
  out the wrong seals.
- **The records** are the ten fastest openings of each size, in each mode (recordkit's
  boards). Opening a lock pops them up, the new opening marked and any other size's or
  mode's a pick away.

## Modes

| Mode | Lives | A trap going off |
| --- | --- | --- |
| Standard (the first) | 5 | costs a life, and the lock resets; the last life spent ends it |
| Zen | no end | resets the lock |
| Hardcore | 1 | ends it, as in the original |

**A reset** keeps what's been solved. The solved sectors stay as they are, dissipated
and sealed. Every other stone is charged again and its seal taken off, and the traps
there are dealt afresh on the next touch: as many as the lock had, less those in the
solved sectors. Say a lock has 100 traps in four sectors, and the sector solved held
26: the other 74 are dealt again across the other three. That touch is quiet, like a
first touch, and opens a patch. The new deal needs no guess from what's known: the
solved sectors and that patch (`set_traps` with `known_open` and `known_traps`, the
reasoner starting from them). Until it's dealt, a solved stone's number that counts
some of the stones waiting isn't shown, since the traps it would count aren't there
yet, and chording waits too. A note over the stone where the trap went off says how
many lives are left; the clock runs on. A lock of one sector (the five smaller sizes)
starts again from nothing, as no sector of it is solved until the lock is open.

The records are kept for each size in each mode. Hardcore keeps the keys every lock was
counted under before there were modes (`beginner`), so records from before carry on
as Hardcore's; Standard and Zen add theirs (`beginner.standard`, `beginner.zen`). A
size opened in any mode stays open. Zen earns half the experience (at least 1).

## Eight sizes

| Size | Key | Stones | Traps | Opens at arcanist level |
| --- | --- | --- | --- | --- |
| Padlock | `beginner` | 9 by 9 | 10 | 1 |
| Chest | `intermediate` | 16 by 16 | 40 | 3 |
| Door | `expert` | 30 by 16 | 99 | 6 |
| Vault | `vault` | 30 by 24 | 150 | 8 |
| Sanctum | `sanctum` | 48 by 32 | 320 | 10 |
| Citadel | `citadel` | 64 by 48 | 640 | 12 |
| Labyrinth | `labyrinth` | 96 by 64 | 1,280 | 15 |
| Archive | `archive` | 128 by 96 | 2,560 | 20 |

The first three are the original's difficulties, and keep their keys, so records kept
under them carry on. The rest are new, about as thick with traps as the door (a
little over one stone in five). An archive is twelve thousand stones: an evening's
play, made of 48 sectors, each a puzzle of its own.

While the game is being tried out, every size is open whatever the level
(`levels.ALL_OPEN`); turning it off brings the levels back.

## Sectors

The sanctum and the bigger locks are split into **sectors** of 16 by 16 stones (six in
a sanctum, 48 in an archive), each a chest's size, so each is a puzzle of its own (smaller ones would make it trivial), as in the endless
versions of the game. Faint lines show where they meet. Once every stone in a sector
that isn't a trap is dissipated, the sector is **solved**: it's ringed in green (on the
map too), its traps are sealed by the lock, each with a dimmer star than the player's
own seals (so the two are told apart at a glance), and for three seconds a note over the stone
that solved it says how many sectors are left. That tells the player nothing they
couldn't have worked out, so it saves sealing by hand without making a guess of any
lock. Solved sectors are what a reset keeps.

## The arcanist

Each lock opened earns experience by its size: 1 for a padlock, 3 for a chest, 8 for a
door, 15 for a vault, 30 for a sanctum, 60 for a citadel, 120 for a labyrinth and 240
for an archive, half that in Zen; a lock that stays shut earns nothing. Level 2 takes
3 experience and each level 3 more than the last (3, 9, 18, 30, ...), up to level 20
(570), at which every size is open.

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

Big locks don't fit on a screen: drag to move round, and pinch to zoom (on the phone)
or turn the wheel (on the computer). **The edge** has to be plain: on the phone, a
player only found it by finding they couldn't drag any further. So the lock is set in
a rim of tarnished gold, unlike any stone and the screen behind, and the view moves
past the edge until it's in the middle of the screen, so the stones along it can be
brought to the middle as any others can (a lock that fits the screen one way stays
in the middle that way). Only the stones in sight are drawn, and with
more than a whole sanctum's worth in sight they're drawn as the map draws them: each
run of alike stones in a row as one box, the gaps as lines, the numbers and seals
only while they're big enough to read. An archive's opening view on the computer
went from 28 ms a paint to 3, and a phone pinched out to a whole archive sends a
kilobyte, not a megabyte and a half. **The map** is
a screen of its own, behind the Map button (or M): the whole lock, solved sectors
ringed in green, the part in view outlined. Tap or click a place to go there; Back
(or Esc) goes back to where you were. The clock runs on. It used to sit in a corner
of the play, but on the phone it took about two thirds of each frame's work, and
it was too small to steer by on an archive.

Lives left show beside the time: `3/5`, `∞` in Zen, `1/1` in Hardcore.

## The save

`save.json`: the arcanist's experience, the size and mode last picked, and for each
size in each mode the locks played and opened and the records: its top 10 of the
fastest openings, each with its time (to the millisecond) and the day (a recordkit
`RecordBook` under `records`). An older save reads as Hardcore's, and one from before
the records, which kept only the fastest opening of each, as a board with that opening
on it (no date: "earlier"). It's checked as it's
read; a damaged one is put aside as `save.json.damaged`, never deleted.
