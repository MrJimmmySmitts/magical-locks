"""Random players for ``task record`` (see ``tools/scenes.py``), and what they note as they play.

A player knows where the traps are, so it gets somewhere: mostly it opens a safe stone or seals a
trap, now and then it presses a number, seals or springs the wrong stone, uses a charm, or presses
anywhere at all. Its moves come from a fixed seed, and it goes through the spec, as a screen does.

What's noted is spelt out here, value by value and in order, never a class's own ``repr``: so the
code can change its names and classes, and only a change in the play shows.
"""

from __future__ import annotations

import json
import random
from collections.abc import Iterable, Iterator
from hashlib import sha256

from recording import Look
from test_drawing import Recorder

from magicallocks.guided import GuidedLock
from magicallocks.lessoncard import CARD, SHOW_ME
from magicallocks.hourglass import Run
from magicallocks.lock import Cell, Lock
from magicallocks.palette import DARK, LIGHT
from magicallocks.runlesson import PracticeRun
from magicallocks.spec import SPEC
from magicallocks.tips import stone_tip
from magicallocks.vault import Vault
from magicallocks.vaultform import to_form
from magicallocks.vaultlesson import PracticeVault
from magicallocks.walled import WalledLesson

STEPS = 120  # a second
AROUND = 9  # stones in sight each side of the last touched


def _cells(cells: Iterable[Cell]) -> str:
    return sha256(repr(sorted(cells)).encode()).hexdigest()[:12]


def drawn(sketch: Recorder) -> str:
    """Return what's drawn on ``sketch``; what's left at nothing is as good as not asked for."""
    every = (*sketch.marks, *sketch.glows)
    return repr([(kind, at, {name: how for name, how in more.items() if how})
                 for kind, at, more in every])  # fmt: skip


def now(game: Lock) -> str:
    """Return what may change at any step."""
    sand = (game.sand, game.still) if isinstance(game, (Run, PracticeRun)) else ()
    clocks = (
        sorted(game.clocks.seconds_left(game.ticks).items()) if isinstance(game, Vault) else ()
    )
    return repr((game.ticks, game.phase.name, game.won, game.score, game.lives, sand, clocks))


def whole(game: Lock) -> str:
    """Return all there is to know of ``game``, just after it's touched."""
    known = [
        _cells(game.dissipated), _cells(game.seals), _cells(game.traps), _cells(game.solved),
        game.to_deal, game.sprung, game.mistake is not None, game.traps_left, game.most_lives,
        sha256(repr(game.random.getstate()).encode()).hexdigest()[:12],
    ]  # fmt: skip
    if isinstance(game, (Run, Vault, WalledLesson)):
        known += [_cells(game.uncovered), _cells(game.locked), game.here, game.touched]
    if isinstance(game, (Run, PracticeRun)):
        known += [
            sorted((charm.value, held) for charm, held in game.pouch.held.items()),
            sorted(game.dealt.items()), [each.key for each in game.offered],
        ]  # fmt: skip
    if isinstance(game, Run):
        known += [game.climb.progress.level, game.climb.xp, game.level_ups, game.saved, game.cards]
    if isinstance(game, Vault):
        known += [sorted(game.zones[game.here].__dict__.items()), game.hoard.scrying]
        known += [sorted((kind.value, held) for kind, held in game.hoard.charms.items())]
    if isinstance(game, PracticeVault):
        known += [sorted((kind.value, held) for kind, held in game.charms.items())]
        known += [sorted(game.warded)]
    if isinstance(game, GuidedLock):
        advice = game.advice
        known += [game.said, sorted(game.about), sorted(game.numbers)]
        known += [advice and (advice.words, sorted(advice.light), sorted(advice.numbers))]
    return repr(known)


def kept(vault: Vault) -> str:
    """Return ``vault`` as its file has it."""
    return json.dumps(to_form(vault), sort_keys=True)


def seen(game: Lock, at: Cell, chance: random.Random) -> Look:
    """Return what's on the screen round ``at``: the lock, its map, the buttons and the words."""
    x, y = at
    sight = (x - AROUND, y - AROUND, x + AROUND, y + AROUND)
    shown = game.mistake or game
    drawings = [(SPEC.draw, ()), (SPEC.distant, ())]
    if chance.random() < 0.1:
        drawings.append((SPEC.overview, (sight,)))
    marks: list[str] = []
    for draw, more in drawings:
        sketch = Recorder(chance.choice((DARK, LIGHT)), sight, chance.choice((8.0, 14.0, 30.0)))
        draw(sketch, shown, *more)
        marks.append(drawn(sketch))
    offer = SPEC.offer(game)
    says = SPEC.says(game)
    words = (
        repr(says), SPEC.shown(game), SPEC.status(game), SPEC.clock(game),
        [(tool.key, tool.name, tool.count, tool.ready, tool.held, tool.tip)
         for tool in SPEC.tools(game)],
        offer and (offer.title, [(each.key, each.name, each.text) for each in offer.choices]),
        stone_tip(game, x + 0.5, y + 0.5),
    )  # fmt: skip
    return Look(repr((marks, words)))


def _open(game: Lock, sector: tuple[int, int]) -> bool:
    if isinstance(game, Run):
        return sector in game.uncovered
    if isinstance(game, Vault):
        left, top, _wide, _high = game.sectors.box(sector)
        return not game.is_covered(game.zone_of((left, top)))
    if isinstance(game, WalledLesson):
        left, top, _wide, _high = game.sectors.box(sector)
        return game.part_of((left, top)) in game.uncovered
    return True


class Player:
    """One player of one lock."""

    def __init__(
        self, seed: int, favourite: str = "", *, wild: float = 0.12, clumsy: float = 0.0
    ) -> None:
        """Play from ``seed``, picking ``favourite`` if it's offered.

        ``wild`` is how often it makes an odd move, and ``clumsy`` how often it springs a trap.
        """
        self.chance = random.Random(seed)
        self.favourite = favourite
        self.wild = wild
        self.clumsy = clumsy
        self.sector: tuple[int, int] | None = None
        self.at: Cell = (0, 0)
        self.said = ""

    def _sector(self, game: Lock) -> tuple[int, int] | None:
        """Return the sector to work in: the last, till it's solved, then another open one."""
        if self.sector is not None and self.sector not in game.solved and _open(game, self.sector):
            return self.sector
        if isinstance(game, Run):
            choices = sorted(game.uncovered - game.solved)
        elif isinstance(game, Vault):
            zones = [zone for zone in sorted(game.uncovered) if not game.is_covered(zone)
                     and not game.zones[zone].cleared]  # fmt: skip
            zone = game.here if game.here in zones else self.chance.choice(zones)
            choices = [each for each in game.zone_sectors(zone) if each not in game.solved]
            odd = [each for each in choices if game.hoard.layout.special(each)]
            choices = odd if odd and self.chance.random() < 0.6 else choices
        else:
            across, down = game.sectors.of((game.size.columns - 1, game.size.rows - 1))
            every = [(x, y) for x in range(across + 1) for y in range(down + 1)]
            choices = [each for each in every if each not in game.solved and _open(game, each)]
        self.sector = self.chance.choice(choices) if choices else None
        return self.sector

    def touch(self, game: Lock) -> None:
        """Make one move."""
        chance = self.chance
        sector = self._sector(game)
        cells = list(game.sectors.cells(sector)) if sector is not None else [self.at]
        if chance.random() < self.wild:
            kind = chance.randrange(5)
            if kind == 0:  # anywhere at all, the card's buttons and past the edges too
                at = (chance.uniform(-2, game.width + 2), chance.uniform(-2, game.height + 2))
                game.point(*at, alt=chance.random() < 0.5)
                return
            if kind == 1 and isinstance(game, GuidedLock):
                button = CARD.box_of(SHOW_ME.key, game.card)
                game.point(button.x + 0.5, button.y + 0.5, alt=False)
                return
            self.at = chance.choice(cells)
            game.point(self.at[0] + 0.5, self.at[1] + 0.5, alt=kind == 2)
            return
        charged = [
            cell for cell in cells if cell not in game.dissipated and cell not in game.seals
        ]
        safe = [cell for cell in charged if cell not in game.traps]
        wrong = [cell for cell in cells if cell in game.seals and cell not in game.traps]
        traps = [cell for cell in charged if cell in game.traps]
        if traps and self.clumsy and chance.random() < self.clumsy:
            self.at, alt = chance.choice(traps), False
        elif wrong:
            self.at, alt = chance.choice(wrong), True
        elif traps and chance.random() < 0.25:
            self.at, alt = chance.choice(traps), True
        else:
            self.at, alt = chance.choice(safe or cells), False
        game.point(self.at[0] + 0.5, self.at[1] + 0.5, alt=alt)

    def act(self, game: Lock) -> None:
        """Pick an upgrade if there's one to pick, use a charm, or make a move."""
        offer = SPEC.offer(game)
        if offer is not None:
            keys = [each.key for each in offer.choices]
            key = self.favourite if self.favourite in keys else self.chance.choice(keys)
            SPEC.choose(game, key)
            return
        ready = SPEC.tools(game)
        if ready and self.chance.random() < 0.15:
            self.said = SPEC.use_tool(game, self.chance.choice(ready).key)
            return
        self.touch(game)

    def played(self, game: Lock, seconds: int, pace: int = 60) -> Iterator[str | Look]:
        """Play ``game`` for up to ``seconds``, acting about every ``pace`` steps."""
        wait = 1
        for step in range(seconds * STEPS):
            wait -= 1
            if not wait:
                self.act(game)
                wait = self.chance.randint(max(pace // 2, 1), pace * 3 // 2)
                yield whole(game) + self.said
                yield seen(game, self.at, self.chance)
                self.said = ""
            game.step()
            yield now(game)
            if isinstance(game, Vault) and step % (10 * STEPS) == 0:
                yield kept(game)
            if game.over:
                break
        yield whole(game)
        yield seen(game, self.at, self.chance)
        if isinstance(game, Vault):
            yield kept(game)
