"""The jewellery box on the phone (Flet): drawn, a crystal picked by a tap, and filled."""

from __future__ import annotations

import asyncio
import contextlib
import time
from typing import TYPE_CHECKING

import flet as ft
import flet.canvas as cv
from sketchkit.fit import Fit
from sketchkit.flet.canvas import CanvasSketch
from sketchkit.flet.shapes import ShapeCache

from magicallocks.drawing import jewels
from magicallocks.glasswords import (
    ADD_ONE,
    FROM_NEXT,
    crystal_text,
    fill_text,
    picked_title,
    shards_text,
)
from magicallocks.palette import ours

if TYPE_CHECKING:
    from sketchkit.palette import Palette

    from magicallocks.jewelbox import JewelBox

WIDEST, NARROWEST = 360.0, 220.0  # the box as drawn, in pixels
FRAME = 1 / 30  # seconds between frames, while shards pour


class JewelView:
    """An open ``box``: :attr:`control` is all of it."""

    def __init__(self, page: ft.Page, box: JewelBox, colours: Palette, width: float) -> None:
        """Draw ``box`` about ``width`` pixels wide, in the game's own theme for ``colours``.

        ``page`` runs the frames while shards pour.
        """
        self.page = page
        self._flowing = False
        self.box = box
        self.colours = ours(colours)
        across = min(max(width, NARROWEST), WIDEST)
        self.fit = Fit(across / jewels.WIDTH, 0.0, 0.0)
        self._shapes = ShapeCache()
        self.canvas = cv.Canvas(width=across, height=jewels.HEIGHT * self.fit.scale)
        self.shards = ft.Text(size=16, weight=ft.FontWeight.W_700)
        self.title = ft.Text(size=16, weight=ft.FontWeight.W_700)
        self.words = ft.Text(size=14)
        self.one = ft.OutlinedButton(ADD_ONE, on_click=lambda _e: self.pour(1))
        self.fill = ft.FilledButton("", on_click=lambda _e: self.pour(self.box.fits))
        self.control = ft.Column(
            [
                self.shards,
                ft.GestureDetector(content=self.canvas, on_tap_down=self._tapped),
                self.title,
                self.words,
                ft.Row([self.one, self.fill], spacing=8),
                ft.Text(FROM_NEXT, size=12),
            ],
            spacing=12,
            tight=True,
        )
        self.show_box()

    def _tapped(self, event: ft.TapEvent[ft.GestureDetector]) -> None:
        if event.local_position is not None:
            self.tap(event.local_position.x, event.local_position.y)

    def tap(self, x: float, y: float) -> None:
        """Pick the unlock drawn at the pixel (``x``, ``y``), if there's one."""
        at = self.fit.to_game(x, y)
        key = jewels.unlock_at(at.x, at.y)
        if key is not None:
            self.box.pick(key)
            self.show_box()

    def pour(self, shards: int) -> None:
        """Pour ``shards`` into the picked unlock's next crystal."""
        self.box.pour(shards)
        self.show_box()

    def show_box(self) -> None:
        """Show the shards left, and the picked unlock as it is now."""
        box = self.box
        self._draw()
        self.shards.value = f"You have {shards_text(box.glass.shards)}"
        self.title.value = picked_title(box)
        self.words.value = f"{box.picked.text}\n{crystal_text(box)}"
        self.fill.content = fill_text(box)
        self.one.disabled = self.fill.disabled = box.fits == 0
        with contextlib.suppress(RuntimeError):  # not on the page yet
            self.control.update()
        if not box.pouring.still and not self._flowing:
            self._flowing = True
            self.page.run_task(self.flow)

    async def flow(self) -> None:
        """Draw a frame at a time until the shards have poured in (only the box is sent)."""
        last = time.monotonic()
        while not self.box.pouring.still:
            await asyncio.sleep(FRAME)
            now = time.monotonic()
            self.box.pouring.tick(now - last)
            last = now
            self._draw()
            with contextlib.suppress(RuntimeError):  # closed meanwhile
                self.canvas.update()
        self._flowing = False

    def _draw(self) -> None:
        sketch = CanvasSketch(self.fit, self.colours)
        jewels.draw(sketch, self.box.pouring, self.box.picked.key)
        shapes = self._shapes.shapes(sketch.marks)
        if shapes is not None:
            self.canvas.shapes = shapes
