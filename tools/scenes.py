"""The scenes ``task record`` plays (see ``tools/recording.py``): all of Magical Locks.

Every size in every mode, the lessons, runs of The Hourglass that favour each upgrade and start
with each unlock, vaults (new, kept by older versions, and closed and opened again), the jewellery
box, and the title menu. The moves are random, from fixed seeds (``tools/players.py``).
"""

from __future__ import annotations

import json
import random
import sys
import tempfile
from collections.abc import Iterator
from datetime import UTC, datetime
from functools import partial
from itertools import accumulate
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from arcadeshell.app import Frame
from arcadeshell.spec import join_variant
from menukit.screen import Stage
from players import Player, drawn, now, whole
from recording import Look, Scene
from test_drawing import Recorder
from sketchkit.sketch import XY

from magicallocks.drawing import jewels
from magicallocks.glasskeep import GlassKeeper, SavedGlass
from magicallocks.glasswords import crystal_text, fill_text, picked_title
from magicallocks.hourglass import HOURGLASS, Run
from magicallocks.jewelbox import JewelBox
from magicallocks.keeper import Keeper
from magicallocks.ledger import note
from magicallocks.lessons import HOURGLASS_LESSON, LESSONS, VAULT_LESSON
from magicallocks.levels import make_lock
from magicallocks.lock import Size
from magicallocks.modes import Mode
from magicallocks.palette import DARK
from magicallocks.save import Save, store
from magicallocks.spec import SPEC
from magicallocks.title import title
from magicallocks.unlocks import COSTS, HOLDS
from magicallocks.upgrades import PATHS
from magicallocks.vault import Vault
from magicallocks.vaultform import from_form, to_form

CHRISTMAS = datetime(2026, 12, 25, tzinfo=UTC)
BUTTON = (4.6, 0.95)  # a lesson's button, across and down (written out, so a change shows)
KEYS = ("Up", "Down", "Left", "Right", "Enter", "Space", "Escape", "Tab", "W", "S", "T", "Q", "7")


def lock(variant: str, seed: int, seconds: int, pace: int = 40) -> Iterator[str | Look]:
    """Play a lock of ``variant``, and note it in a save."""
    game = make_lock(seed, variant)
    yield from Player(seed, wild=0.05 if seed % 2 else 0.12).played(game, seconds, pace)
    if variant.split(".")[0] not in LESSONS:
        save = Save()
        done = note(save, variant, game, CHRISTMAS)
        yield repr((done.opened, done.xp, done.place, save.to_dict()))


def run(
    seed: int, favourite: str, filled: dict[str, int], pace: int, clumsy: float = 0.0
) -> Iterator[str | Look]:
    """Play a run, its shards kept as they're earned."""
    save = Save(shards=sum(filled.values()), crystals=dict(filled))
    keeper = GlassKeeper(SavedGlass(save, lambda: None))
    game = keeper.run(seed)
    yield whole(game)
    player = Player(seed, favourite, wild=0.03, clumsy=clumsy)
    yield from player.played(game, 240, pace)
    keeper.settle()
    yield repr(save.to_dict())


def vault(seed: int, mode: Mode, seconds: int, pace: int = 40) -> Iterator[str | Look]:
    """Play a vault, close it, open it again and play on."""
    player = Player(seed, wild=0.02 if pace < 20 else 0.08)
    game = Vault(seed, mode)
    yield from player.played(game, seconds, pace)
    again = from_form(json.loads(json.dumps(to_form(game))), mode)
    yield whole(again)
    yield from player.played(again, seconds // 3, pace)


def hard_run(seed: int, favourite: str) -> Iterator[str | Look]:
    """Play a long run with many upgrades from its first sector, many traps and lives to spare."""
    game = Run(seed)
    game.level_ups = 9  # (offered one after another, once a sector's cleared)
    game.lives = game.most = 60
    yield from Player(seed, favourite, wild=0.03, clumsy=0.12).played(game, 200, 24)


def button_edges(key: str) -> Iterator[str | Look]:
    """Press all along the edges of a lesson's button, just on it and just off it."""
    game = make_lock(3800, key)
    game.point(2.5, 2.5, alt=False)
    left, top, foot = (game.size.columns - BUTTON[0]) / 2, 5.5, game.size.rows
    for step in range(-15, 16):
        off = step / 50
        for x, y in (
            (left + off, top + 0.5),
            (left + BUTTON[0] + off, top + 0.5),
            (left + 1, top + off),
            (left + 1, top + BUTTON[1] + off),
        ):
            game.point(1.5, 1.5, alt=True)  # (the card says something else, till it's pressed)
            game.point(x, foot + y, alt=False)
            yield whole(game)


def left_alone(variant: str, seed: int) -> Iterator[str | Look]:
    """Play a run (or its lesson) for a minute, then leave it until its sand's run out."""
    game = make_lock(seed, variant)
    player = Player(seed, "last", wild=0.0)
    yield from player.played(game, 60, 24)
    while SPEC.offer(game) is not None:
        player.act(game)
    yield from player.played(game, 900 if isinstance(game, Run) else 120, 10**6)


def clumsy_lesson(seed: int) -> Iterator[str | Look]:
    """Play a mode's lesson, setting off a good many traps."""
    lesson = (HOURGLASS_LESSON, VAULT_LESSON)[seed % 2]
    game = make_lock(3700 + seed, lesson.key)
    yield from Player(seed, clumsy=0.3).played(game, 90, 60)


def rune(name: str, seed: int, pace: int) -> Iterator[str | Look]:
    """Play a vault from a sector with the rune ``name``, every zone uncovered."""
    game = Vault(seed)
    game.uncovered.update(game.zones)
    marked = sorted(game.hoard.layout.runes.items())
    player = Player(seed)
    player.sector = next(
        at for at, mark in marked
        if mark.name == name and not game.is_covered((at[0] * 8 // 64, at[1] * 8 // 64))
    )  # fmt: skip
    yield from player.played(game, 100, pace)


def old_vault(name: str, seed: int) -> Iterator[str | Look]:
    """Open a vault an older version kept, and play on."""
    form = json.loads((ROOT / "tests" / "fixtures" / name).read_text("utf-8"))
    game = from_form(form, Mode.STANDARD)
    yield whole(game) + now(game)
    yield json.dumps(to_form(game), sort_keys=True)
    yield from Player(seed).played(game, 60)


def jewellery(seed: int) -> Iterator[str | Look]:
    """Press all over the jewellery box, and pour."""
    chance = random.Random(seed)
    filled = {key: chance.randrange(holds) for key, holds in HOLDS.items()}
    save = Save(shards=sum(filled.values()) + chance.randrange(200), crystals=filled)
    for _opened in range(4):
        box = JewelBox(GlassKeeper(SavedGlass(save, lambda: None)), moves=chance.random() < 0.8)
        for _press in range(60):
            at = XY(chance.uniform(-3, jewels.WIDTH + 3), chance.uniform(-3, jewels.HEIGHT + 3))
            key = box.picked.key if jewels.BOX.press(at, jewels.WHOLE, box) else None
            if chance.random() < 0.5:
                box.pour(chance.choice((1, 1, box.fits)))
            box.pouring.tick(chance.uniform(0, 0.4))
            sketch = Recorder(DARK)
            jewels.BOX.draw(sketch, jewels.WHOLE, box)
            yield repr((key, box.picked.key, box.fits, sorted(box.glass.filled.items())))
            yield Look(repr((drawn(sketch), picked_title(box), crystal_text(box), fill_text(box))))
        yield repr((box.close(), save.to_dict()))


def menus(seed: int) -> Iterator[str | Look]:
    """Press all over the title menu and every screen it opens."""
    chance = random.Random(seed)
    with (
        tempfile.TemporaryDirectory() as folder,
        mock.patch("magicallocks.title.open_form", return_value=("The form's open.",)),
    ):
        path = Path(folder) / "save.json"
        if seed % 3:
            store(path, Save(opened={"archive.standard": 1}, toured=seed % 3 == 1, shards=40))
        for _visit in range(4):
            keeper = Keeper(path, DARK, lambda _said: None)
            frame = Frame(
                touch=seed % 4 == 0, full_screen=lambda _on: None, light=lambda _on: None
            )
            flow = title(keeper, frame)
            if frame.touch:
                flow.fit_to(448.0, 960.0)  # (a phone's screen, upright)
            stage = flow.stage
            assert isinstance(stage, Stage)
            for _turn in range(60):
                sketch = Recorder(DARK)
                flow.draw(sketch)
                yield Look(drawn(sketch).replace(folder, ""))
                yield repr((type(flow.screen).__name__, len(flow.stack), flow.status,
                            flow.fault_count, sorted(keeper.save.to_dict().items())))  # fmt: skip
                if flow.finished:
                    break
                move, at = (
                    chance.random(),
                    XY(
                        chance.gauss(stage.width / 2, stage.width / 6),
                        chance.uniform(0, stage.height),
                    ),
                )
                if move < 0.35:
                    flow.key(chance.choice(KEYS))
                elif move < 0.55:
                    flow.point(at)
                else:
                    flow.press(at)
                flow.tick(chance.uniform(0, 0.2))


def _scenes() -> dict[str, Scene]:
    found: dict[str, Scene] = {}
    for number, size in enumerate(each for each in Size if each is not Size.ANCIENTS):
        for mode in Mode:
            for go in range(2):
                variant = join_variant(size.key, mode.key)
                seed = 1000 + number * 10 + go
                found[f"{variant} {go + 1}"] = partial(lock, variant, seed, 60, 30)
    for key in LESSONS:
        found[f"{key} button"] = partial(button_edges, key)
        for seed in range(6):
            found[f"{key} {seed + 1}"] = partial(lock, key, 2000 + seed, 90, 60)
    everything = dict(HOLDS)
    for number, upgrade in enumerate(each for path in PATHS.values() for each in path):
        found[f"run for {upgrade.key}"] = partial(run, 3000 + number, upgrade.key, {}, 24)
        found[f"hard run for {upgrade.key}"] = partial(hard_run, 3150 + number, upgrade.key)
        found[f"run for {upgrade.key}, all unlocked"] = partial(
            run, 3100 + number, upgrade.key, everything, 24
        )
    for number, (key, costs) in enumerate(COSTS.items()):
        for filled in accumulate(costs):
            name = f"run with {key} at {filled}"
            found[name] = partial(run, 3200 + number, "", {key: filled}, 40)
        found[f"run too slow with {key}"] = partial(run, 3300 + number, "last", {key: 5}, 170)
        found[f"run with traps and {key}"] = partial(
            run, 3400 + number, "luck", {key: 5}, 24, 0.05
        )
    for seed in range(4):
        found[f"run left alone {seed + 1}"] = partial(left_alone, HOURGLASS.key, 3500 + seed)
        found[f"lesson left alone {seed + 1}"] = partial(
            left_alone, HOURGLASS_LESSON.key, 3600 + seed
        )
        found[f"clumsy lesson {seed + 1}"] = partial(clumsy_lesson, seed)
    for name in ("CROSS", "FAR", "TIMED"):
        for pace in (24, 150):
            found[f"rune {name} at {pace}"] = partial(rune, name, 4300 + pace, pace)
    for mode in Mode:
        for seed in range(3):
            found[f"vault.{mode.key} {seed + 1}"] = partial(vault, 4000 + seed, mode, 90)
    found["vault, a zone and on"] = partial(vault, 4100, Mode.STANDARD, 120, 6)
    for name in ("vault_v2.json", "vault_v3.json"):
        for seed in range(2):
            found[f"{name} {seed + 1}"] = partial(old_vault, name, 4200 + seed)
    for seed in range(6):
        found[f"jewellery box {seed + 1}"] = partial(jewellery, 5000 + seed)
        found[f"menus {seed + 1}"] = partial(menus, 6000 + seed)
    return found


SCENES = _scenes()
"""Every scene, by name."""
