"""A lesson: a small lock played freely, that says what each move does and why (no toolkit).

A :class:`GuidedLock` is a :class:`~magicallocks.lock.Lock` with a card below its stones. The
player may touch anything from the start. The card says what each touch did and why
(:mod:`magicallocks.coach`), and until they've sealed a proven trap and cleared round a number
it also lights a move to try. After that a move is shown only when they press
:data:`SHOW`.

A trap that goes off is sealed for them and play goes on, so a lesson never ends in a loss.
Its traps are dealt on the first touch, as any lock's, but only where one or two numbers at a
time open the whole lock, so there's always a move to show. A lesson is not a size: opening
one counts toward no records and opens nothing.
"""

from __future__ import annotations

from collections.abc import Hashable
from dataclasses import dataclass, field, replace
from enum import Enum

from magicallocks import coach
from magicallocks.coach import Advice
from magicallocks.controls import Controls
from magicallocks.lock import Cell, Lock
from magicallocks.modes import Mode
from magicallocks.reasoning import Proof, opens, proofs
from magicallocks.setting import set_traps

CARD = 7.0
"""The card's room under the stones, in stones."""
DEALS = 200
"""Deals to try for one that teaches each move in turn (a few do)."""


@dataclass(frozen=True)
class Button:
    """A button on the card: where it is, from the card's top left, in stones."""

    label: str
    x: float
    y: float
    width: float
    height: float = 0.95

    def holds(self, x: float, y: float) -> bool:
        """Return whether (``x``, ``y``), from the card's top left, is on it."""
        return self.x <= x <= self.x + self.width and self.y <= y <= self.y + self.height


SHOW = Button("Show me a move", 1.7, 5.5, 4.6)
"""Lights the next move the numbers prove."""


@dataclass(frozen=True)
class Lesson:
    """A lesson's board. It's a :class:`~magicallocks.lock.Shape`: a lock can be made to it."""

    key: str
    label: str
    columns: int
    rows: int
    traps: int
    done: str  # what's said once it's open
    sector: int = 0


class Skill(Enum):
    """What the lesson shows until it's been done once."""

    SEAL = "seal"
    CLEAR = "clear"


@dataclass
class Card:
    """What the card shows now."""

    said: str = coach.WELCOME  # what the last touch did
    advice: Advice | None = field(default_factory=lambda: Advice(coach.BEGIN, frozenset()))
    about: frozenset[Cell] = frozenset()  # the stones what's said is about, ringed
    numbers: frozenset[Cell] = frozenset()  # and the numbers that show why


class GuidedLock(Lock):
    """A lock of a :class:`Lesson`'s board, played freely, each move explained."""

    def __init__(self, seed: int, lesson: Lesson) -> None:
        """Start the lesson: nothing dealt yet, the card's room below."""
        super().__init__(seed, lesson, mode=Mode.ZEN)
        self.lesson = lesson
        self.controls = Controls.CLICK  # how the player opens and seals, for the card to say
        self.height = float(lesson.rows) + CARD
        self.learnt: set[Skill] = set()
        self.locked: set[Cell] = set()  # traps shown (gone off, or found): sealed for good
        self._told = False  # that they know every move
        self._card = Card()

    @property
    def said(self) -> str:
        """Return what the last touch did."""
        return self.controls.put(self._card.said)

    @property
    def advice(self) -> Advice | None:
        """Return the move being shown, if one is."""
        advice = self._card.advice
        return None if advice is None else replace(advice, words=self.controls.put(advice.words))

    @property
    def about(self) -> frozenset[Cell]:
        """Return the stones what's said is about: those touched, or a trap that went off."""
        return self._card.about

    @property
    def numbers(self) -> frozenset[Cell]:
        """Return the numbers that prove the move shown, or what's said of the last."""
        return self._card.numbers if self.advice is None else self.advice.numbers

    @property
    def button(self) -> Button:
        """Return :data:`SHOW`, in the middle of this lesson's card."""
        return replace(SHOW, x=(self.size.columns - SHOW.width) / 2)

    def shown(self) -> set[Cell]:
        """Return the traps the lock has shown the player: they're sealed for good."""
        return self.locked

    def look(self) -> Hashable:
        """Return all the drawing shows: the lock's, and the card's."""
        card = self._card
        return super().look(), card

    def pointed(self, x: float, y: float, *, alt: bool) -> None:
        """Take a touch: the card's button, or a stone, then say what it did."""
        down = y - self.size.rows
        if self.button.holds(x, down):
            self._show()
        elif 0 <= x < self.size.columns and 0 <= y < self.size.rows:
            self._touch((int(x), int(y)), alt=alt)

    def _show(self) -> None:
        if self.armed:
            self._card = Card("", self._advise(self._middle()))

    def _middle(self) -> Cell:
        return self.size.columns // 2, self.size.rows // 2

    def _advise(self, near: Cell) -> Advice | None:
        return coach.advise(self, near, self.shown())

    def _touch(self, cell: Cell, *, alt: bool) -> None:
        """Touch ``cell`` and explain it, with a move to try while there's one to learn."""
        first = not self.armed_at(cell)
        proved = {} if first else {
            stone: proof for proof in proofs(self, cell, self.shown()) for stone in proof.cells
        }  # fmt: skip
        opened, gone_off = len(self.dissipated), set(self.locked)
        number, held = cell in self.dissipated, cell in self.seals and not alt
        shown = cell in self.shown()
        super().pointed(cell[0] + 0.5, cell[1] + 0.5, alt=alt)
        opened = len(self.dissipated) - opened
        if self.won:
            self._card = Card(self.lesson.done, None)
            return
        advice = None
        sprung = frozenset(self.locked - gone_off)
        proof = proved.get(cell)
        why: frozenset[Cell] = frozenset()
        if sprung:
            said, advice = self._trap_said(cell, proof, number=number)
        elif first:
            said = coach.FIRST_OPENED
        elif number:
            said = self._clear_said(cell, opened)
        elif shown:
            said = coach.SHOWN
        elif held:
            said = coach.SEALED_HELD
        elif opened:
            said = coach.opened_text(self, cell, proof)
        else:
            said = self._seal_said(cell, proof)
            if proof is not None and cell in self.seals:
                why = proof.numbers
                if not proof.trap:
                    advice = coach.unseal(self, proof, frozenset({cell}))
        if advice is None and len(self.learnt) < len(Skill):
            advice = self._advise(cell)
            if said.endswith(coach.IT_WAS):  # (one reason at a time: the next move's)
                said = coach.SEALED
        elif advice is None and not self._told:
            self._told = True
            advice = Advice(coach.ON_YOUR_OWN, frozenset())
        self._card = Card(said, advice, sprung or frozenset({cell}), why)

    def _trap_said(
        self, cell: Cell, proof: Proof | None, *, number: bool
    ) -> tuple[str, Advice | None]:
        """Return what's said of a trap gone off, and the seal or the numbers that show why."""
        if number:
            wrong = frozenset(n for n in self.counted(cell) if n in self.seals - self.traps)
            return coach.WRONG_CLEAR, Advice(coach.WRONG_SEAL, wrong) if wrong else None
        if proof is not None and proof.trap:
            why = f"{coach.reason(self, proof)}, so the glowing stone had to be a trap."
            return coach.TRAP, Advice(why, frozenset({cell}), proof.numbers)
        return coach.TRAP, None

    def _clear_said(self, cell: Cell, opened: int) -> str:
        """Return what's said of a touch on the number ``cell`` that opened ``opened`` stones."""
        count = self.energy(cell)
        if opened:
            self.learnt.add(Skill.CLEAR)
            return coach.cleared_text(count, opened)
        seals = sum(1 for n in self.counted(cell) if n in self.seals)
        return coach.too_few_text(self, cell) if seals < count else coach.ALL_DONE

    def _seal_said(self, cell: Cell, proof: Proof | None) -> str:
        """Return what's said of a seal put on ``cell``, or taken off."""
        if cell not in self.seals:
            return coach.UNSEALED
        if proof is None:
            return coach.UNPROVEN_SEAL
        if not proof.trap:
            return coach.NEEDS_NO_SEAL
        self.learnt.add(Skill.SEAL)
        return f"Sealed. {coach.reason(self, proof)}{coach.IT_WAS}"

    # ----- the rules -----

    def seal(self, cell: Cell) -> None:
        """Put a seal on or take it off, but not off a trap that's been shown."""
        if cell not in self.shown():
            super().seal(cell)

    def _deal(self, first: Cell) -> None:
        """Deal the traps round ``first``, so each move comes up and there's always one to show."""
        size = self.size
        for _deal in range(DEALS):
            self.traps = set_traps(self.random, size.columns, size.rows, size.traps, first)
            if self._teaches(first):
                break
        self.to_deal = 0
        self.start()

    def _teaches(self, first: Cell) -> bool:
        """Return whether this deal shows sealing, then clearing, by one number, and opens."""
        trial = Lock(0, self.size, mode=Mode.ZEN)
        trial.traps, trial.to_deal = self.traps, 0
        trial.dissipate(first)
        if trial.over:
            return False
        kinds: list[Proof] = []
        for proof in proofs(trial, first):
            kinds.append(proof)
            if not proof.trap:
                break
        plain = all(proof.other is None for proof in kinds)
        return plain and len(kinds) > 1 and not kinds[-1].trap and opens(trial, first)

    def _spring(self, cell: Cell) -> None:
        """A trap went off: seal it for the player, and play on."""
        self.seals.add(cell)
        self.locked.add(cell)
        if len(self.dissipated) == self.safe_cells:
            self._open()
