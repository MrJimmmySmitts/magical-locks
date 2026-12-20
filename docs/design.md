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

**The mistake is shown first.** When a trap goes off and the lock resets, play stops
on the lock as it stood (`Lock.mistake`, a copy taken before the reset): the trap that
went off, every other trap (in the vault, only that zone's) and the wrong seals crossed
out, as a lock left shut shows them, so the numbers can be checked against the traps.
The clock stops too (no step passes, so a replay is the same), and the banner says to
click or tap to carry on. That touch only carries on, to the lock as it was reset. The
vault is kept at once, as reset, so closing the game then can't undo the trap.

**A reset** keeps what's been solved. The solved sectors stay as they are, dissipated
and sealed. Every other stone is charged again and its seal taken off, and the traps
there are dealt afresh on the next touch: as many as the lock had, less those in the
solved sectors. Say a lock has 100 traps in four sectors, and the sector solved held
26: the other 74 are dealt again across the other three. That touch is quiet, like a
first touch, and opens a patch. The new deal needs no guess from what's known: the
solved sectors and that patch (`set_traps` with `known_open` and `known_traps`, the
reasoner starting from them). Until it's dealt, a solved stone's number that counts
some of the stones waiting isn't shown, since the traps it would count aren't there
yet, and chording waits too: such a stone has a small grey ring instead of a number,
so it isn't taken for a quiet one (an empty stone is plain). A note says how many lives
are left; the clock runs on. A lock of one sector (the eight smaller sizes)
starts again from nothing, as no sector of it is solved until the lock is open.

The records are kept for each size in each mode. Hardcore keeps the keys every lock was
counted under before there were modes (`beginner`), so records from before carry on
as Hardcore's; Standard and Zen add theirs (`beginner.standard`, `beginner.zen`). A
size opened in any mode stays open. Zen earns half the experience (at least 1).

## Twelve sizes, opened by clearing the one before

| Size | Key | Stones | Traps | Open this many to open the next |
| --- | --- | --- | --- | --- |
| Trinket | `trinket` | 6 by 6 | 4 | 3 |
| Padlock | `beginner` | 9 by 9 | 10 | 5 |
| Coffer | `coffer` | 12 by 12 | 20 | 5 |
| Chest | `intermediate` | 16 by 16 | 40 | 8 |
| Strongbox | `strongbox` | 22 by 16 | 64 | 8 |
| Door | `expert` | 30 by 16 | 99 | 10 |
| Vault | `vault` | 30 by 24 | 150 | 10 |
| Reliquary | `reliquary` | 36 by 28 | 210 | 10 |
| Sanctum | `sanctum` | 48 by 32 | 320 | 12 |
| Citadel | `citadel` | 64 by 48 | 640 | 12 |
| Labyrinth | `labyrinth` | 96 by 64 | 1,280 | 15 |
| Archive | `archive` | 128 by 96 | 2,560 | 1 |
| Vault of the Ancients | `ancients` | 576 by 576 | 66,420 | – |

Progress went too fast, above all for new players, so the ladder has small steps and
asks for practice on each: the trinket is open from the start, and each size after it
opens once the size before it has been opened that many times, in any mode (99 locks
from the trinket to the Vault of the Ancients). The trap density climbs with the size, from one stone
in nine to the door's one in five, and stays about there beyond. A size opened once
stays open, so a player who opened a size under the old rule, when levels opened
sizes, keeps it.

The padlock, the chest and the door are the original's difficulties, and keep their
keys, so records kept under them carry on; no size's key ever changes. An archive is
twelve thousand stones: an evening's play, made of 48 sectors, each a puzzle of its own.
A new arcanist starts at the trinket. The [Vault of the Ancients](#the-vault-of-the-ancients)
is open from the start too: a long game, not a harder lock.

While the game is being tried out, `levels.ALL_OPEN` opens every size to anyone.

## The tutorial

Pick a lesson from the sizes (it's first, and the first time the game opens it starts
there) and a lock of its own opens: always the same board, laid so each move comes up
in turn. Each **step** lights a few stones, dims the rest, and puts a card under the
lock saying what they show and what to do: dissipate the first stone (press and hold),
read a 1, seal the one charged stone a 1 touches (tap), then clear round a 1 whose trap
is sealed (tap the number). A step that only tells goes on at any touch; one that asks
for a move waits for that move on the lit stone and ignores every other touch, its last
line turning amber once one goes astray. Then the lock is the player's to finish; a
trap that goes off is sealed for them, and the card says so, so a lesson never ends in a
loss. It keeps no record and opens no size.

The spotlight is drawn with the lock, in its units: stones out of the light are drawn
in the palette faded toward the screen's (so they can still be read), and the lit ones
are ringed in gold, glowing in the dark theme. The card sits in room the lesson's lock
keeps under its stones, inside the rim, so it's the same on the desktop and the phone
and moves and zooms with the lock. A lesson is a `Lesson` (its board, traps and steps)
played by a `GuidedLock`; the tutorial's board was dealt by `set_traps` from its first
stone, so the rest needs no guess, and a test plays every step as it asks and checks
that reasoning alone opens what's left.

The save notes whether the tutorial has been offered (`taught`); a save from before it
counts as taught if any lock was played. Picking anything from the list marks it.

## Sectors

The sanctum and the bigger locks are split into **sectors** of 16 by 16 stones (six in
a sanctum, 48 in an archive), each a chest's size, so each is a puzzle of its own (smaller ones would make it trivial), as in the endless
versions of the game. Faint lines show where they meet. Once every stone in a sector
that isn't a trap is dissipated, the sector is **solved**: it's ringed in green (on the
map too), its traps are sealed by the lock, each with a dimmer star than the player's
own seals (so the two are told apart at a glance), and for a second and a half a note
says how many sectors are left. That tells the player nothing they
couldn't have worked out, so it saves sealing by hand without making a guess of any
lock. Solved sectors are what a reset keeps.

## The Vault of the Ancients

A long game, played over many evenings: 576 by 576 stones (331,776, twenty-seven
archives), in 9 by 9 **zones** of 64 by 64, each in sixteen sectors of 16. The trap
density is the archive's, one stone in five (820 a zone).

- **Zones are chambers.** Walls of the rim's tarnished gold stand between them; a
  stone's number counts only the traps in its zone, and a quiet patch stops at the
  walls. So each zone is dealt as a lock of its own, on the first touch in it (`set_traps`
  on 64 by 64: about 0.07 s on the computer), and needs no guess. Dealing the whole vault
  at once would take minutes, and a trap next to a wall would make the zone beside it
  part of the reasoning.
- **Zones are uncovered as they're cleared.** The middle zone is open at the start; the
  rest are covered, slabs that take no touch. Clearing every sector of a zone uncovers the
  four beside it (not the corners), so the vault opens outward from the middle.
- **Lives are a zone's**: five in Standard (three until 0.9), one in Hardcore, no end
  in Zen. A zone kept with fewer keeps them until it's lost, when it starts again with five. A trap costs
  its zone one, and the zone resets as a lock does (its solved sectors stay; its other
  traps are dealt again on the next touch there). The last life spent, the **zone is
  lost**: every sector solved in it is charged again, and it starts from nothing with its
  lives back. Nothing outside it changes, and a cleared zone stays cleared. So the vault
  never stays shut, even in Hardcore; it opens when every zone is cleared.
- The lives beside the time are the zone last touched. A note says what happened: a
  sector solved (and how many are left in the zone), a zone cleared (and how many zones
  are left), a trap (and the zone's lives left), or a zone lost.
- Opening it earns 4,800 experience (2,400 in Zen): twenty archives' worth.

**Kept between sessions.** A vault is played over many evenings, so it's kept as it's
played, one for each mode, and picking it again (or New game) carries on where it was:
the same stones, each zone's lives, the zone last played and the clock. It's handed over
at most once a second while it changes, every five seconds while it's played anyway (so
closing the game loses no more than that of its clock), and at once when a zone is
cleared or lost; once it opens, the next is a new vault. A zone's 4,096 stones are a byte
each, compressed: about a kilobyte a zone, so a vault far into its play is under a
hundred, and only the zones changed since the last time are packed again (a millisecond
each). A vault not yet open is neither read nor kept.

Where it's kept is the arcanist's (`VaultKeeping`): on its own, the game keeps each in a
file of its own beside the save (`vault-standard.json`, `vault-zen.json`,
`vault-hardcore.json`), so the save stays small and a damaged vault never costs the
records. Read back, it's hostile until checked (`vaultform`): its size and shape, each
zone's stones unpacked no further than a zone's worth, and that it adds up (each zone's
traps and traps to deal make 820, a seal only on a charged stone, a cleared zone wholly
cleared). A file that doesn't is put aside (`.damaged`), never deleted, and a new vault
begins, saying why. An app that brings its own arcanist without somewhere to keep vaults
has them last as long as they're played.

**Abandon vault**, beside Locks while a vault is played (and not yet open), gives it up
for a new one. It asks first, saying what's lost (the zones cleared, the time played)
and that it can't be undone, with No (Keep playing, on the phone) the default. Yes lets
the vault's file go, stops the vault in play being kept (so its clock can't write it
back), and begins a new game, which deals a new vault.

### Finds, charms and sealed zones

The vault's seed also lays out what's hidden in it (`finds`), the same every time, so
only what's been found is kept. Two sectors in each zone hide something, 162 in all,
found when the sector is solved (never under a trap, and found only once: a zone lost
and solved again gives nothing more):

* **Keys.** Six zones, two or more from the middle, are **sealed**: they stay covered,
  tinted violet and named "Sealed", even beside a cleared zone, until their key is
  found. Each key hides in a zone that can be reached without opening a sealed one
  (never the middle), and the zones that aren't sealed all join up with the middle, so
  no key is ever behind another's door.
* **Relics and lore pages**, twelve of each (`relics`; placeholder names and words for
  now, to be written). Found, each joins the arcanist's collection in the save
  (`relics`), kept for good, whatever becomes of the vault.
* **Charms**, the rest, in turn, each carried until the arcanist chooses to use it,
  from **Charms** beside Abandon vault (a pop-up on both desktop and phone, its buttons
  showing how many of each are carried, those with none greyed):
  * a **ward**, raised in the zone last touched (one at a time there, ringed in the
    primary colour), soaks up the next trap that goes off in it: the trap is shown,
    sealed, and no life is lost and nothing reset;
  * a **scrying stone**, held up, makes the next touch find one trap of its sector,
    at random, instead of dissipating: one not sealed yet if there is one, else one
    sealed by hand (a zone not yet dealt says to touch it first, and keeps the stone; a
    sector with no trap left to find says so, and keeps it too); held up again, it's
    put down unspent. Before 0.10 it showed every trap of the sector, far too much;
  * a **heart** gives the zone last touched a life more, even past its first five
    (Zen's zones have no lives, so it can't be used there). Read back, a zone's lives
    past its first may be no more than the hearts used gave (before 0.9 a vault with a
    heart's life was refused as damaged, and put aside);
  * a **dowsing rod** seals one trap the numbers in sight already prove, the one
    nearest the stone last touched in the zone last touched (`dowsing`). It reasons as
    the player would, from the numbers shown, not from the traps it knows: one number
    with as many unknown stones round it as the traps it needs, or two numbers sharing
    stones, where one needs as many traps beyond the other as it has stones the other
    doesn't count. A stone the lock has shown (a solved sector's) is known; the
    player's own seals aren't trusted. So it saves a step of reasoning and never tells
    what couldn't be worked out. With nothing proven yet, it says so and is kept.

  A trap a charm finds (the scrying stone's, the dowsing rod's, the one a ward soaks
  up) is **sealed for good**: drawn as a solved sector's traps are (the lock's dimmer
  star), its seal can't be taken off, and it's known from then on (the dowsing rod
  reasons from it). A life lost keeps it, and the rest of the zone's traps are dealt
  round it; losing the zone lets it go with everything else. Kept, it's a stone of its
  own kind (`LOCKED_TRAP`), and read back there may be no more of them than charms
  that find a trap were used.

Each find is said as it's found ("Sector solved · found a ward!"), and
the vault is kept at once. The vault's form (version 2) keeps the sectors found, the
charms carried and the wards raised, checked as they're read back: a find only where
one is hidden, and no more of a charm carried and raised than were found. A version 1
vault, kept before the finds, reads as one with nothing found.

**Layouts.** Where things are is the seed's, never kept, so a change to how a vault is
laid out (`finds.lay_out`) would move what's under a vault already played. So the
layout has a version of its own (`Layout.version`): 1 before 0.9, 2 since, with three
runes in the middle zone and dowsing rods among the charms (a ward, a scrying stone, a
heart, a rod, in turn). The middle's runes are placed by randomness of their own, so the
rest of a vault is laid out the same either way. A new vault is written as version 3 of
the form; a vault of layout 1 stays version 2, and reads back laid out as it was
(`tests/fixtures/vault_v2.json`, written by 0.8.1). Abandon it, or open it, and the
next is laid out anew.

### Guardians and runes

Every zone but the middle one has three special sectors, laid out by the seed with
the finds (`finds`), and outlined over the stones while they're unsolved, named at the
top while the name can be read (`drawing/marks`). The middle zone has no guardian, so
the start stays gentle, but three runes, one each of Cross, Veiled and Far-sight (never
Timed: no clock costs a life before the first zone is cleared), so a new vault shows
each way of counting from the start; with none there, a player saw no rune until a
zone was cleared:

* A **guardian** (outlined in red) is dealt 38 traps where a plain sector has about
  25 (the zone keeps its 820: the rest have fewer), and holds one of the zone's two
  finds. The relics and lore pages are held only by guardians, so the collection is
  earned against danger; the guardians past them hold charms.
* Two **runes** (outlined in violet), in equal measure across the vault (`runes`).
  A rune can be rested (`runes.RESTING`): it's still laid out, so the rest of every
  vault stays where it was, but its sectors are left plain. **Veiled is resting** (since
  December 2026, while a fault with it is found), so the middle zone has a Cross and a
  Far-sight, and a zone past it may have one rune or none:
  * **Cross**: numbers count only the four stones straight beside them.
  * **Veiled**: a third of the stones, in diagonal lines, count nothing: they show
    no number, but a violet dot, so none is taken for a quiet stone, and spread
    nothing. (A sector veiled through would need a guess: its middle would be out of
    reach of every number.)
  * **Far-sight**: numbers count the 24 stones within two steps, up to 24.
  * **Timed**: plain numbers, but once a stone in it is dissipated a clock starts
    (`vaultclocks`; in Standard and Hardcore, not Zen), shown by its name: solve the
    sector in 90 seconds for a charm (a ward, a scrying stone, a heart, a dowsing rod,
    in turn), or
    the zone loses a life as for a trap, and the sector's clock starts again when next
    touched. It runs in the game's steps, so pausing stops it.

The dealer and reasoner (`setting`, `solver`) take, for each stone, the stones its
number counts, so a zone with runes is still dealt only where reasoning opens it. A
first touch in such a zone opens its whole patch at once (every stone round it and
every stone it counts), so a first stone that shows no number still needs no guess.
Mending keeps the guardian's share: a trap moved stays in its region or out of it.
A zone with runes takes longer to deal: about 0.2 s here, at most half a second.

The vault's form keeps the charms earned (`earned`, counted with the finds when the
charms are checked) and each running clock's steps left (`clocks`), refused for a
sector that isn't timed, is solved, or has more time than a clock gives.

## The arcanist

Each lock opened earns experience by its size: 1 for a trinket or a padlock, 2 for a
coffer, 3 for a chest, 5 for a strongbox, 8 for a door, 15 for a vault, 22 for a
reliquary, 30 for a sanctum, 60 for a citadel, 120 for a labyrinth and 240 for an
archive, half that in Zen; a lock that stays shut earns nothing. Level 2 takes 3
experience and each level 3 more than the last (3, 9, 18, 30, ...), up to level 20
(570). The level is a measure of how far the arcanist has come; it opens nothing.

A lock the arcanist can't open yet is **closed**: it shows its face with what opens
it ("Open 3 more padlocks first"), and touches do nothing. Locks shows every size's
count, and what the closed ones need. The opening that opens the next size says so
("The coffer can be opened now."). In Number Go Up, the games won it keeps stand in
for the save's count.

## The title menu

On its own, the game opens on a title menu (menukit's, in the game's own look: see
"The look"), and Esc
or Menu goes back to it from a lock:

- **Carry on the vault**: the Vault of the Ancients kept in the mode last played; it
  can't be pressed while there's none (or it isn't open yet).
- **Play**: the size last picked (at first, the tutorial).
- **Tutorial**: the lesson, whatever was picked before; it isn't remembered.
- **Locks** and **Relics**: pages to read, the locks opened and the fastest times, and
  the relics and lore pages found.
- **Settings** (the computer's): the theme and full screen, kept in `settings.json`
  beside the save. A phone follows its own light or dark and fills its screen, so it
  has neither, nor **Quit**.

Inside Number Go Up the game has no title menu: the app's Side Quests card is its menu,
and it takes only `magicallocks.embed` (the game, its vault and the vault's buttons),
never the title, the settings or the save.

## The look

Shapes and colours, no art: magic, in a deep purple. The **dark theme** (the first) is
a purple-black world: the lock glows deep purple out past its gold rim, a trap that
went off glows red, and solved sectors, rune and guardian sectors and a raised ward
are ringed in glowing light. The title menu's clouds of purple light drift and
sparkles glitter over them; the title glows with a sparkle either side, and the
button picked out glows, sparkles twinkling on its corners. In play nothing moves: a
lock is drawn again only when it changes, so a big one stays quick, on the phone too.
The **light theme** is plain, with the same deep purple for its accent, and nothing
glows (`drawing/glow`, `drawing/menus`).

Stones still charged are violet; a dissipated stone is flat, its number in its own
colour (as in the original: 1 in the theme's main colour, 2 green, 3 red, ...; each
differs in both themes). A seal is an amber star (✦); a trap is a violet dot, and the
one that went off a red stone with a flare round it.

Inside another app (Number Go Up) the screens round the lock are the app's, but the
lock is drawn in the game's own colours (`drawing/dress`): the dark theme if the app's
screens are dark, else the light.

**Notes** (a sector solved, a trap, a find, a charm used) show for a second and a half,
in the banner in the middle of the screen, wherever the view is and at any zoom
(arcadeshell's `centred_notes`, with a closed lock's words: `words.says`). They were
drawn over the stone where it happened, for three seconds: lingering, and missed
whenever that stone was out of sight.

Big locks don't fit on a screen: drag to move round (on the computer, a press that
moves 12 pixels; at 6 a click that slipped moved the view), and pinch to zoom (on the phone)
or turn the wheel (on the computer). **The edge** has to be plain: on the phone, a
player only found it by finding they couldn't drag any further. So the lock is set in
a rim of tarnished gold, unlike any stone and the screen behind, and the view moves
past the edge until it's in the middle of the screen, so the stones along it can be
brought to the middle as any others can (a lock that fits the screen one way stays
in the middle that way). A lock that fits whole at a size to tap (the trinket and the
tutorial on a phone) doesn't zoom or move at all: there's nothing better to zoom to. A
closed lock says what opens it in the banner over the play (the spec's `says`), not on
the stones, so it reads the same at any zoom and on any size of lock. Only the stones in sight are drawn, and with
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

## Ideas: a roguelike mode

Not built: a design to settle first. A run against a countdown: clearing a sector
adds time and offers a choice of upgrades, each with a downside to weigh against it.

- **The clock.** A run starts with a little time (a minute?) and counts down; clearing
  a sector adds some (more for a bigger or harder one). At nothing, the run ends.
- **Upgrades, each with a catch.** At each sector cleared (or every few), pick one of
  two or three. For example:
  * a life more, but the clock runs faster;
  * more time for each sector, but more traps in the next;
  * fewer traps in the next sectors, but less time for each;
  * a charm (a ward, a dowsing rod), but the next sector is a rune's;
  * more experience for the run, but a life less.
- **What it's played on.** An endless lock of sectors dealt as they're reached (as the
  vault's zones are), or a ladder of locks, each bigger than the last?
- **Questions.** Is a run seeded, so a day's run is the same for everyone (a record
  board for it)? Do lives carry from sector to sector, or come with upgrades only? What
  does a run earn (experience by sectors cleared?), and is its record the sectors
  cleared, the time survived, or a score? Do Zen and Hardcore apply, or is it a mode of
  its own? Does it keep between sessions, as the vault does, or is a run one sitting?

## The save

`save.json`: the arcanist's experience, the size and mode last picked, and for each
size in each mode the locks played and opened and the records: its top 10 of the
fastest openings, each with its time (to the millisecond) and the day (a recordkit
`RecordBook` under `records`). An older save reads as Hardcore's, and one from before
the records, which kept only the fastest opening of each, as a board with that opening
on it (no date: "earlier"). It's checked as it's
read; a damaged one is put aside as `save.json.damaged`, never deleted. Each mode's
Vault of the Ancients is kept in a file of its own beside it, and the relics and lore
pages found in vaults are in the save itself (`relics`), each checked to be a real one (see
[The Vault of the Ancients](#the-vault-of-the-ancients)).
