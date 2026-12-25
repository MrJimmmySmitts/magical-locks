# Magical Locks

Minesweeper, as a magical lock, and no lock needs a guess.

## What it is

Minesweeper, as a magical lock. The game began as Minesweeper in
[Number Go Up](https://github.com/MrJimmmySmitts/number-go-up), and became a game of its
own on 2026-12-08; Number Go Up imports it. The rules are the original's; what changed
is the look, the words, the arcanist's levels, locks far bigger than the original's, and
modes in which a trap costs a life rather than the lock.

How it began, inside Number Go Up, is in [origins.md](origins.md).

It's free and offline: no accounts, servers or tracking. It runs on Windows, Linux and
Android, with a test build for Macs.

## The world

You're an arcanist, and each lock is a face of rune stones holding arcane energy, some hiding a
trap. There's no story yet: the world is in the words, and in the Vault of the Ancients, whose
relics and lore pages are still to be written.

### The words

The game shouldn't need a glossary to be played: **what a player does is in plain words**: *open*
a stone, *seal* a trap, *touch* a number to open the rest round it. The theme keeps the names of
places, things and people (the vault, the charms, the arcanist), each of which says what it does
where it's met. Until 0.15 a stone was *charged*, was *dissipated* and opened a *quiet* patch.
The code keeps those names, and so does the rest of this document: they're what its rules are
written in. A trap is **active** until it's **sealed** (0.15.0 said *marked*, which left what a
mark did unsaid).

**The compendium** (since 0.16) is there for the names all the same: what a dowsing rod, a Cross
or a shard is, looked up when it's wanted rather than remembered from a tutorial. A **Compendium**
button is beside the title in every mode; it pauses the play and opens at the page of the mode
being played (Basics, The Vault or The Hourglass). It's what everything *is*; the Charms button
stays, for what's carried in this vault and the relics found.

## How it plays

Pick a mode, touch a stone, read the numbers, seal the traps and open the rest. Three modes share
those rules: The Vault, played over many evenings; The Hourglass, a run against the clock; and
Classic, one lock at a time. What's in each is under [What's in it](#whats-in-it).

### The lock

A lock's face is a field of rune stones, each holding arcane energy, some hiding a
trap. Touch a stone to **dissipate** it:

- A trap goes off. In Hardcore the lock stays shut: the game is over. In Standard and
  Zen the lock resets (see [Modes and difficulties](#modes-and-difficulties)).
- Otherwise the stone shows the **energy** round it: how many of its eight neighbours
  hide traps. A stone with none spreads the dissipation to its neighbours, across the
  whole quiet patch, to its numbered edge.

**Seal** a stone you're sure hides a trap (see [The controls](#the-controls)): a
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

### Modes and difficulties

What to play is picked first: **The Vault** (the Vault of the Ancients), [The
Hourglass](#the-hourglass-a-run-against-the-clock), which has no difficulties, or **Classic**
(the twelve sizes, picked from a list only Classic shows). The Vault is first and what a new
player opens at (since 0.16): it's the game's heart, and Classic the original beside it. On its own, the game
picks it on a menu after Play, a line under each saying what it is (`modemenu`; from 0.15); an app
that holds the game has a list by the play instead. Each mode's list begins with its tutorial.
Going to another mode and back finds the size left there; before one's been played,
Classic opens at the trinket. How a lock forgives is its **Difficulty**, a list too, Standard
unless another's picked (`Mode` in the code, from before the lists):

| Difficulty | Lives | A trap going off |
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
as Hardcore's; Standard and Zen add theirs (`beginner.standard`, `beginner.zen`). Zen earns half the experience (at least 1).

### Sectors

The sanctum and the bigger locks are split into **sectors** of 16 by 16 stones (six in
a sanctum, 48 in an archive), each a chest's size, so each is a puzzle of its own (smaller ones would make it trivial), as in the endless
versions of the game. Faint lines show where they meet. Once every stone in a sector
that isn't a trap is dissipated, the sector is **solved**: it's ringed in green (on the
map too), its traps are sealed by the lock, each with a dimmer star than the player's
own seals (so the two are told apart at a glance), and for a second and a half a note
says how many sectors are left. That tells the player nothing they
couldn't have worked out, so it saves sealing by hand without making a guess of any
lock. Solved sectors are what a reset keeps.

### The arcanist

Each lock opened earns experience by its size: 1 for a trinket or a padlock, 2 for a
coffer, 3 for a chest, 5 for a strongbox, 8 for a door, 15 for a vault, 22 for a
reliquary, 30 for a sanctum, 60 for a citadel, 120 for a labyrinth and 240 for an
archive, half that in Zen; a lock that stays shut earns nothing. Level 2 takes 3
experience and each level 3 more than the last (3, 9, 18, 30, ...), up to level 20
(570). The level is a measure of how far the arcanist has come; it opens nothing.

Locks shows every size's count and fastest times.

### The controls

Two ways to play (`controls`), picked in the settings since 0.16:

| | Computer | Phone |
| --- | --- | --- |
| **Standard** (the default) | click opens, right-click seals | tap opens, press and hold seals |
| **Hold to open** | click seals (either button), hold the click to open | tap seals, press and hold opens |

Standard is Minesweeper's own, so anyone who knows it can play at once. Hold to open was the
only way until 0.16: a slip costs a seal, not a life, and both screens play alike. Either way the
first touch opens and touching a number opens the rest round it. A big lock is dragged with the
same button that opens, so a click opens only as it's let go, and not if it moved.

What a lesson, a tooltip or the compendium says to do has a mark in it for each move
(`{open}`, `{seal}`, `{touch}`), filled in for the controls and the screen in use, so the words
always match what the player's hand does. A test looks for any that name a way themselves.

### The tutorial

The first tester (December 2026) found the guided steps hard to follow, worked the words out
from context, and asked to play while small pop-ups said what each choice did. So the
tutorial is a **practice lock**, one for each mode, played freely from the first touch.
Classic's is 8 by 8 with nine traps.

- **Each move is explained** on a card under the stones: what it did, and why. A seal is
  proved (by this number), a guess, or on a safe stone; a touch that does nothing says why.
- **A card names stones only by how they're shown** (0.15.1): *the stone you touched* and *the
  ringed trap* are ringed in the words' own colour, *the ringed 2* is the number that proves
  something, with a box round all the stones it touches, and *the glowing stones* are what it
  proves. Never "it" or "that one" for a stone. One reason at a time.
- **A move to try** is lit until the player has sealed a proven trap and opened the rest
  round a number, once each. They may do anything else instead. After that, **Show me a move** lights
  one when asked. The stones to touch glow gold, and the numbers that prove it are ringed.
- **Tooltips** (`tips`): on the computer, the stones of the practice lock and
  the trinket say what they are and what a click does; a vault's marked sectors and covered
  zones do on any vault, and so do the figures over the play. They tell only what's in sight.
  Bigger locks' plain stones have none (they'd cover the stones being read), nor has a run.
- **It can't be lost.** A trap that goes off is sealed, and the number that showed it is lit.
  It keeps no record.

What's said comes from the lock itself (`reasoning`: one number, then two at a time), never from
the traps the player can't see, except that a wrong seal which has just set off a trap is
lit. Its traps are dealt on the first touch, again and again until those proofs alone open the
lock and the first teach sealing, then opening round a number: so there's always a move to show, which the tests
check over many deals and random play. The words are all in `coach`.

**It's optional.** A new player's first Play asks: Show me how (Classic's, which
teaches the moves), or I'll work it out (straight into The Vault). The answer is kept (`toured` and `taught` in the save) and never asked again.
The Vault's and The Hourglass's are offered the same way, the first time each is picked (`offered`
in the save).

**The Vault's and The Hourglass's** (`walled`, `vaultlesson`, `runlesson`) are 10 by 10 in four
sectors of 5 by 5, so a phone shows every stone big enough to touch. They explain each touch as
Classic's does, but light a move only when asked, and say what's particular to the mode as it
first happens (`coachmodes`):

- **The Vault**: two zones, the lower covered until the upper is clear, each with three lives of its
  own. The first sector gives a dowsing rod, the second a ward, the third a heart: in that order, so
  each can be tried at once, and each is explained as it's given. The last sector is a **Cross**,
  outlined and named as in the vault and explained at the first touch in it, since a new vault
  begins with one and a number that ignores its corners is the easiest rune to be caught by.
- **The Hourglass**: four sectors from a corner, each saying how many traps it holds. Clearing
  one turns back sand and gives a charm, and the second offers an upgrade (more sand, a life, or a
  trap found). The sand waits ten seconds whenever there's something new to read.

Neither ends in a loss: the last life, or the last of the sand, is given back, and the card says
what it would have meant. They're small versions of the modes' rules, not the modes themselves:
a trap in The Vault's costs a life but doesn't deal the zone again, which the card says.

### The tour of the modes

A spotlight on the mode list, The Vault, The Hourglass, Classic and the difficulty list in
turn, with a card beside each. It opened the first Play until 0.15; now it's for an app that
holds the game (Number Go Up). What's on the page is a sample,
partly solved and standing still: it's never kept or recorded, and when the tour ends (or is
skipped) the tutorial takes its place. The tour is
arcadeshell's; its words and samples are `modestour`'s. On a phone, which can't say where a
part is on the screen, everything but the lit part fades instead.

To see it in the game itself, press T in the settings (on a phone, tap the title five times)
and **Replay modes tour** shows.

### The title menu

On its own, the game opens on a title menu (menukit's, in the game's own look: see
"The look"), and Esc
or Menu goes back to it from a lock:

- **Carry on the vault**: the Vault of the Ancients kept in the mode last played; it
  can't be pressed while there's none.
- **Play**: the menu of modes; each opens where it was left (at first, it asks whether to be
  shown how instead).
- **Tutorials**: a practice lock for each mode (they aren't remembered as the size picked).
- **Locks** and **Relics**: pages to read, the locks opened and the fastest times, and
  the relics and lore pages found.
- **Tester form** (the computer's): opens the testers' questions (how it looks and plays,
  balance, replayability, open comments) in the browser. It's one offline page, copied beside
  the save with the version and system filled in; nothing in it has to be answered, and
  nothing is sent: the tester saves their answers as a file and emails it.
- **Settings**: the controls, saying what those picked do, and on the computer the theme and full
  screen, kept in `settings.json` beside the save. A phone follows its own light or dark and
  fills its screen, so it has neither of those, nor the form or **Quit**.

**On a phone held upright** every menu is laid out for it (menukit's upright stage): a narrow,
tall page the shape of the screen, its buttons most of the way across and words too long for a
line going on to another. **Locks** and **Relics** have a **Next page** button when there's more
than fits. Before 0.16.1 a phone drew the computer's wide page, shrunk to its width, and
everything on it was too small.

Inside Number Go Up the game has no title menu: the app's Side Quests card is its menu,
and it takes only `magicallocks.embed` (the game, its vault and the vault's buttons),
never the title, the settings or the save.

### The save

`save.json`: the arcanist's experience, the size and mode last picked, the one last picked in
Classic (`classic`), and for each
size in each mode the locks played and opened and the records: its top 10 of the
fastest openings, each with its time (to the millisecond) and the day (a recordkit
`RecordBook` under `records`). An older save reads as Hardcore's, and one from before
the records, which kept only the fastest opening of each, as a board with that opening
on it (no date: "earlier"). It's checked as it's
read; a damaged one is put aside as `save.json.damaged`, never deleted. Each mode's
Vault of the Ancients is kept in a file of its own beside it, and the relics and lore
pages found in vaults are in the save itself (`relics`), each checked to be a real one, as are the shards earned and
poured into each crystal (`shards`, `crystals`) (see
[The Vault of the Ancients](#the-vault-of-the-ancients)).

<!-- engine: controls -->
### Controls

- Click to open a stone
- Right-click to seal a trap
- Click a number to open the rest round it
- Drag to move, scroll to zoom
- M: the map

| Control | Keys |
| --- | --- |
| Left | Left, A |
| Right | Right, D |
| Up | Up, W |
| Down | Down, S |
| Action | Enter |
| Alt | X |
| Pause | Space |

Variants: Tutorial, Vault tutorial, Hourglass tutorial, Trinket, Padlock, Coffer, Chest, Strongbox, Door, Vault, Reliquary, Sanctum, Citadel, Labyrinth, Archive, Vault of the Ancients, The Hourglass.

Modes: Standard, Zen, Hardcore.
<!-- engine: end -->

## What's in it

### Twelve sizes, all open

| Size | Key | Stones | Traps |
| --- | --- | --- | --- |
| Trinket | `trinket` | 6 by 6 | 4 |
| Padlock | `beginner` | 9 by 9 | 10 |
| Coffer | `coffer` | 12 by 12 | 18 |
| Chest | `intermediate` | 16 by 16 | 35 |
| Strongbox | `strongbox` | 22 by 16 | 56 |
| Door | `expert` | 30 by 16 | 85 |
| Vault | `vault` | 30 by 24 | 130 |
| Reliquary | `reliquary` | 36 by 28 | 182 |
| Sanctum | `sanctum` | 48 by 32 | 275 |
| Citadel | `citadel` | 64 by 48 | 550 |
| Labyrinth | `labyrinth` | 96 by 64 | 1,100 |
| Archive | `archive` | 128 by 96 | 2,200 |
| Vault of the Ancients | `ancients` | 576 by 576 | 59,940 |

Every size is open from the start. Until 0.16 each opened once the one before it had been opened
enough times (51 locks from the trinket to the archive), but Classic is now the side dish, to
dip into at any size, so there's nothing to earn first. The trap density climbs with the size,
from one stone in nine to the door's 18 in a hundred, and stays about there beyond. Until 0.13 it
climbed to one in five; that was a little too hard, so every size from the coffer up has about a
tenth fewer traps (the trinket and the padlock, already the gentlest, are as they were).
The records made before are kept beside the new ones.

The padlock, the chest and the door are the original's difficulties, and keep their
keys, so records kept under them carry on; no size's key ever changes. An archive is
twelve thousand stones: an evening's play, made of 48 sectors, each a puzzle of its own.
Classic opens at the trinket until another size is picked.

### The Vault of the Ancients

A long game, played over many evenings: 576 by 576 stones (331,776, twenty-seven
archives), in 9 by 9 **zones** of 64 by 64, each in sixteen sectors of 16. The trap
density is the archive's, 18 stones in a hundred (740 a zone; 820 until 0.13, and a zone
dealt before then keeps its 820).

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
traps and traps to deal make as many as it holds, a seal only on a charged stone, a cleared zone wholly
cleared). A file that doesn't is put aside (`.damaged`), never deleted, and a new vault
begins, saying why. An app that brings its own arcanist without somewhere to keep vaults
has them last as long as they're played.

**Abandon vault**, beside Locks while a vault is played (and not yet open), gives it up
for a new one. It asks first, saying what's lost (the zones cleared, the time played)
and that it can't be undone, with No (Keep playing, on the phone) the default. Yes lets
the vault's file go, stops the vault in play being kept (so its clock can't write it
back), and begins a new game, which deals a new vault.

#### Finds, charms and sealed zones

The vault's seed also lays out what's hidden in it (`finds`), the same every time, so
only what's been found is kept. Six sectors hide a key and 24 a relic or a lore page,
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
* **Charms**. Every sector solved pays one, and a guardian or a sector with a rune three:
  about 1,700 in a vault, some 21 a zone, where until 0.13 they were hidden in 132 sectors.
  They come in turn (a ward, a scrying stone, a heart, a dowsing rod), and each sector pays
  once, even if its zone is lost and it's solved again. Hearts are paid only in Standard:
  Hardcore is one life, and Zen has none to add to. A vault begun before 0.13 pays from
  then on; the sectors it had solved give nothing more. Each is carried until the arcanist
  uses it, in one touch, from **the row of buttons under the lock** (arcadeshell's
  `tools`): each shows how many are carried, one that can't be used is faint, and a
  scrying stone held up is lit. On the desktop the keys 1 to 4 press them too. The
  **Charms** button beside Abandon vault tells what each does, and shows the relics:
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

What a sector gave is said as it's solved ("Sector solved · +Ward +Scry +Heart · 12 left"), and
the vault is kept at once. The vault's form (version 4) keeps the sectors found, those that
have paid their charms and how many they paid, the
charms carried and the wards raised, checked as they're read back: a find only where
one is hidden, and no more of a charm carried and raised than were found. A version 1
vault, kept before the finds, reads as one with nothing found.

**Layouts.** Where things are is the seed's, never kept, so a change to how a vault is
laid out (`finds.lay_out`) would move what's under a vault already played. So the
layout has a version of its own (`Layout.version`): 1 before 0.9, 2 since, with three
runes in the middle zone and dowsing rods among the charms (a ward, a scrying stone, a
heart, a rod, in turn). The middle's runes are placed by randomness of their own, so the
rest of a vault is laid out the same either way. From version 4 of the form, a vault says
which layout it has; versions 1 and 2 had layout 1, and 3 layout 2, and each reads back
laid out as it was
(`tests/fixtures/vault_v2.json`, written by 0.8.1, and `vault_v3.json`, by 0.12.0). Abandon it, or open it, and the
next is laid out anew.

#### Guardians and runes

Every zone but the middle one has three special sectors, laid out by the seed with
the finds (`finds`), and outlined over the stones while they're unsolved, named at the
top while the name can be read (`drawing/marks`). The middle zone has no guardian, so
the start stays gentle, but three runes, one each of Cross, Veiled and Far-sight (never
Timed: no clock costs a life before the first zone is cleared), so a new vault shows
each way of counting from the start; with none there, a player saw no rune until a
zone was cleared:

* A **guardian** (outlined in red) is dealt 58 traps where a plain sector has about
  45 (the zone keeps its 740: the rest have fewer), and pays three charms. The relics and
  lore pages are held only by guardians, so the collection is earned against danger. Until
  0.13 a guardian had 38, when a plain sector had about 52: it was the easy one, by mistake.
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
    sector in 90 seconds for its three charms, or
    the zone loses a life as for a trap, and the sector's clock starts again when next
    touched. It runs in the game's steps, so pausing stops it.

The dealer and reasoner (`setting`, `solver`) take, for each stone, the stones its
number counts, so a zone with runes is still dealt only where reasoning opens it. A
first touch in such a zone opens its whole patch at once (every stone round it and
every stone it counts), so a first stone that shows no number still needs no guess.
Mending keeps the guardian's share: a trap moved stays in its region or out of it.
A zone with runes takes longer to deal: about 0.2 s here, at most half a second.

The vault's form keeps the charms earned by beating clocks before 0.13 (`earned`, counted
with the finds when the charms are checked) and each running clock's steps left (`clocks`), refused for a
sector that isn't timed, is solved, or has more time than a clock gives.

### The Hourglass: a run against the clock

The countdown decides everything: how far out dare you go before the sand runs out? The run
(`magicallocks.hourglass`), its upgrades (`magicallocks.upgrades`) and its charms
(`magicallocks.runcharms`) and its unlocks
(`magicallocks.unlocks`) are built (0.14); the records below aren't yet. Every
number is a first guess, to be tuned by playing: they're constants beside what they're for.

**The lock.** Walled sectors of 10 by 10, 21 each way (16 takes minutes: too slow a beat for a
countdown), each dealt on its first touch as a vault's zone is, with a quiet first touch and
no guess. The run starts in the middle one; a sector cleared uncovers the four beside it. The
traps thicken with the distance from the middle, from 10 in a hundred to 28 (30 with
Deep glass). More could still be dealt without a guess (tried up to 64), but past about 32 the
traps clump in blocks nobody has to work out, so a sector gets duller, not harder. So each step is a choice: the safe sectors
near the middle, which run out, or the richer ones further out. One not touched yet says how
many traps it holds (the middle 10, and 2 more each step out). A number counts only inside
its walls.

**The clock.** 60 seconds to start. A sector cleared adds 20 seconds and 2 more for each trap
in it, less 4% for each sector cleared so far, so even the best run ends. The time figure
shows what's left, and the banner warns at 20 seconds. It stands still
while an upgrade is picked, and pausing hides the lock.

The first numbers (90 seconds, 20 and 3, less 2%) were too generous when played. By a model
that solves the nearest sectors at a steady pace, 27 seconds for the first and 1.5 more for
each trap after, a run went on for 45 minutes with over 8 to spare at its most; it's now
about 12 minutes and 22 sectors, with 2 to spare. Someone taking 35 seconds for the first
gets about 10 sectors. Upgrades add time, so the bare clock is kept lean.

**Lives.** Three. A trap costs one, and is sealed; play goes on where it was (a reset would
cost too much against a clock). The run ends with the last life, or the last grain.

**Experience.** A cleared sector pays its traps. It can't be paid seal by seal: that would
tell which seals are right. Level 2 takes 18, and each level after 18 more than the last
(arcadekit's `Levels`). Each level stops the run, sand and all, for one upgrade of three,
shown over the play by arcadeshell's `offer`. A choice can't be made in the first half
second, so the tap that cleared the sector doesn't pick one.

**Upgrades.** Drawn by arcadekit's `upgrades`, as Plop's are: a card from each of three of
the four paths, by rarity, so a pick is a choice of what sort of run to have.

| Path | Upgrades |
| --- | --- |
| Sand | Full glass: 20 seconds now. Golden sand: a tenth more from every sector. Held breath: the sand stands still for 3 seconds in each new sector. Last grains: once, 30 seconds more as the sand runs out |
| Lives | Spare life: one more. Mending: a lost life back every 8 sectors. Charmed life: half the time, a trap costs no life |
| Hints | Keen eye: a trap found in each new sector. Second opening: each new sector opens a second patch |
| Bargains | Restless heart: two lives, but the sand falls 10% faster. Deep glass: 40 seconds now, but 3 more traps in each new sector. Hungry mind: half as much experience again, but the sand falls 10% faster |

Each upgrade, and each unlock below, is a `Rule` (`magicallocks.runrules`): the run tells all that
are in force what's happening (a sector dealt, one cleared, a trap gone off, the sand run out) and
never asks which they are. A new one is a class of its own and a line in its list.

**Gifts.** Each sector cleared gives the next of these, in turn (`magicallocks.runcharms`): a
scrying stone, a tuning fork, 10 seconds more, a stopwatch, a scrying stone, a tuning fork, a
life, a stopwatch. The sand and the life are added at once, as there's no good reason to keep
them for later. The life only gives back one that was lost; with none lost, it's 15 XP
instead. (It used to add one past the most, so a good player ended a run of 67 sectors with 7
lives, and mistakes had stopped mattering.) The rest are charms, used in one press of the
buttons under the lock, or the keys 1 to 3:

* **Scry** finds a trap somewhere in an open sector.
* **Tuning fork** finds the nearest trap along an open edge, beside a stone dissipated.
* **Stopwatch** stops the sand for 12 seconds.

Each charm, here and in the vault, is an `Action` (`magicallocks.charms`): it asks only what it
needs of the lock it's used on, so the tutorials use the very same ones, and the scrying stone
is one class in both modes.

The two that find look in the sector last touched, then in the nearest open one, and take
traps the player hasn't sealed first. With nothing to find, they're kept.

(At first the charms were a ward, a scrying stone held up for the next touch, a dowsing rod
and an hourglass. The ward and the hourglass were only ever used at once. And Sand for blood
took 30 seconds in place of every life: too strong, while the lives shown meant nothing.)

**How it was tuned.** By a bot playing the real rules at a steady pace, twelve runs of each
sort. With the first guesses (30-second glasses, 8 seconds still, a level sooner) a quick
player's run never ended. Now upgrades and charms take the 27-second player from 22 sectors
to about 30, and the 35-second one from 10 to about 14. A very quick one (15 seconds a
sector, as measured) could go past 90 on paper, but every run ends.

**Between runs.** Each sector cleared is a shard of magic crystal (`magicallocks.glasskeep`),
kept whatever becomes of the run, so one left in the middle still pays. Shards are poured into
the empty crystals of a **jewellery box** (`magicallocks.unlocks`), as few at a time as you
like, from the Shards button beside the title. A full crystal counts from the next run (or at
once, if this one hasn't begun). Opening the box pauses the run.

| Unlock | Each full crystal | The crystals hold |
| --- | --- | --- |
| Longer glass | 10 seconds more to start with | 5, 20, 45 |
| First sight | A trap found in the first sector | 5, 15, 30 |
| Deep pocket | A charm to start with: a scrying stone, then a tuning fork too | 15, 30 |
| Stout heart | One life more to start with, up to five | 30, 80 |
| Fourth card | Four upgrades to pick from at each level | 60 |

They hold 335 shards in all. By the bot, that's about 12 runs for the 27-second player and 21
for the 35-second one. It helps those who need it: the 45-second player goes from 2 sectors a
run to 7, while the quick ones hardly change. Only the shards poured are kept, so a crystal
may be made smaller later but never bigger: that would empty a full one.

The box (`magicallocks.drawing.jewels`) is one page of pieces for both screens, each drawing
itself and answering a press on it: a lined case with a
place for each unlock, its crystals in a cut and colour of their own. An empty crystal is an
outline, shards fill it from the bottom, and a full one shines. A press picks a place, and two
buttons pour: one shard, or all that fits. What's poured is kept as the box closes
(`magicallocks.jewelbox`). It's seen pouring (`magicallocks.pouring`): shards fall in, the
level rises, and a crystal that fills throws out sparks, all in about a second. An app says
whether things may move; if not, the new level shows at once.

**The record** is the sectors cleared, once runs are noted: until the numbers settle they
aren't (`magicallocks.practice`), as scores from before a change couldn't be compared, and an
app that syncs its games would keep them for good. It has no difficulties, and a run is one sitting (at
first). A day's run, seeded the same for everyone and without unlocks, could follow.

**The order to build it**: a bare run (the lock, the clock, lives, experience; done), to find
out whether it's fun; then upgrades and charms (done); then the unlocks (done); then its records, in Number Go Up too.

## What it's made of

<!-- engine: roles -->
### Entity: what's there

None of its own.

### Behaviour: where they go next

None of its own.

### Action: what's done

- **Charm**: Something used on a lock.
  - **Scry**: A scrying stone: finds a trap, any of those there.
  - **Fork**: A tuning fork: finds a trap beside a dissipated stone, the nearest.
  - **Watch**: A stopwatch: the sand stands still.
  - **Ward**: Soaks up the next trap in its zone.
  - **Heart**: Gives its zone a life, even past those it started with.
  - **Rod**: Finds a trap the numbers already prove (dowsing).

Each a `Ward`: Ward.

Each a `Scry`: Scrying stone.

Each a `Heart`: Heart.

Each a `Rod`: Dowsing rod.

Each a `Fork`: Tuning fork.

Each a `Watch`: Stopwatch.

### Effect: what's on someone for a while

None of its own.

### Rule: what's in force, told of each moment

- **RunRule**: Something in force in a run, told of its moments; here, it does nothing at any.
  - **LongerGlass**: More sand to start with.
  - **FirstSight**: A trap found in the first sector.
  - **DeepPocket**: A charm to start with: the first of those not carried yet.
  - **StoutHeart**: A life more to start with.
  - **FourthCard**: An upgrade more to pick from at each level.
  - **FullGlass**: More sand, at once.
  - **GoldenSand**: More sand from every sector.
  - **HeldBreath**: The sand stands still in each new sector.
  - **LastGrains**: Sand turned back as it runs out, once for each taken.
  - **SpareLife**: A life more.
  - **Mending**: A lost life back, every so many sectors.
  - **CharmedLife**: A trap may cost nothing.
  - **KeenEye**: A trap found in each new sector.
  - **SecondOpening**: A second patch opened in each new sector.
  - **RestlessHeart**: More lives, but faster sand.
  - **DeepGlass**: More sand at once, but more traps in each new sector.
  - **HungryMind**: More experience, but faster sand.

Each a `LongerGlass`: Longer glass.

Each a `FirstSight`: First sight.

Each a `DeepPocket`: Deep pocket.

Each a `StoutHeart`: Stout heart.

Each a `FourthCard`: Fourth card.

Each a `FullGlass`: Full glass.

Each a `SpareLife`: Spare life.

Each a `KeenEye`: Keen eye.

Each a `GoldenSand`: Golden sand.

Each a `HeldBreath`: Held breath.

Each a `LastGrains`: Last grains.

Each a `Mending`: Mending.

Each a `CharmedLife`: Charmed life.

Each a `SecondOpening`: Second opening.

Each a `RestlessHeart`: Restless heart.

Each a `DeepGlass`: Deep glass.

Each a `HungryMind`: Hungry mind.

### Piece: what's on the screen

- **Case**: The case itself, its lid open: nothing on it to press.
- **Crystals**: An unlock's place in the box: its crystals side by side, and its name under them.
- **Words**: The card itself, and on it what the last touch did and the move to try.
- **ShowMe**: The button that lights the next move the numbers prove, till the lesson's over.

Each a `Words`: words.

Each a `ShowMe`: show me.

Each a `Crystals`: Longer glass, First sight, Deep pocket, Stout heart, Fourth card.

Each a `Case`: case.
<!-- engine: end -->

## How it looks and sounds

There's no sound yet.

### The look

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

What's finished with fades into the ground (`drawing/done`): the numbers and starred traps of
a solved sector, so the eye goes to what's still to do. A number along its edge that counts
stones in a sector not solved yet stays bright, as it's still a clue, and so does a trap a
charm found or that went off, until its sector is solved. A lock of one sector never fades.

**What can be pressed looks like it.** Anything that does something is a real control, a
button with its fill or outline as Pause and New game are, so it's plain it can be pressed.
Words alone are only for a reason of their own, such as a pop-up's Close beside the button
that matters more. The Shards button was bare words on the phone, and read as a figure.

Inside another app (Number Go Up) the screens round the lock are the app's, but the
lock is drawn in the game's own colours (`drawing/dress`): the dark theme if the app's
screens are dark, else the light.

**Notes** (a sector solved, a trap, a find, a charm used) show for a second and a half,
in the banner in the middle of the screen, wherever the view is and at any zoom (a trap's in a run of The Hourglass, half that: it's in the way)
(arcadeshell's `centred_notes`: `words.says`). They were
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
tutorial on a phone) doesn't zoom or move at all: there's nothing better to zoom to. Only the stones in sight are drawn, and with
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

**Paused**, the lock is hidden and the banner says "Click to resume" (or "tap"): pressing
the lock anywhere carries on, as Pause's button does, and does nothing else.

## What was decided

The reasons are where each thing is described. The ones that shape the rest:

- **No lock needs a guess**, whatever it costs to deal. The hints keep to it too: a dowsing rod
  seals only what the numbers in sight already prove.
- **A mistake costs a life, not the lock**, outside Hardcore, and it's shown before the reset.
- **The Vault is first** (0.16), with Classic beside it and every size open.
- **Standard controls are the default** (0.16), so anyone who knows Minesweeper can play at once.
- **Plain words for what a player does**, themed names for places, things and people.
- **What's kept stays kept.** No size's key changes, a vault keeps the layout it was begun with,
  and a damaged file is put aside, never deleted.
- **Three of the engine's roles, not six** (December 2026). Charms are actions, upgrades and
  unlocks are rules, and the jewellery box and a lesson's card are pieces. The stones aren't
  entities: a vault has 331,776, too many to make an object of each. Nothing in a lock moves, so
  there are no behaviours, and the one thing that lasts a while, the sand standing still, is a
  single countdown, so there are no effects.

## Where it stands

All three modes are built, with their tutorials, on the computer and the phone. Testers are playing
0.16.0. Since then the game has moved onto AlloEngine's roles, with nothing new to play and nothing
meant to feel different. Not finished:

- The relics' and lore pages' names and words are placeholders.
- Veiled sectors are resting while a fault with them is found.
- The Hourglass keeps no records until its numbers settle.

<!-- engine: kits -->
Made with: arcadekit, sketchkit, hudkit, arcadeshell, recordkit, savekit, menukit, settingskit.
<!-- engine: end -->

## What's next

- Write the twelve relics and the twelve lore pages.
- Find the fault with Veiled, and bring it back.
- The Hourglass's records, in Number Go Up too, once its numbers settle.
- The elders' keys: Plop's story has a green slime version of this game, with the Vault of the
  Ancients as the elders' vault. Nothing is built for it.

Still undecided:

- Whether The Hourglass gets a day's run, dealt the same for everyone.
- When Number Go Up takes the version on AlloEngine's roles. It has 0.16.0.
