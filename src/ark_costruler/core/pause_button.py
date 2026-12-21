"""Read the top-right pause button (toggle_pause) to tell whether the game is paused.

The button shows two bars while the game runs and a triangle while it is paused. The glyph is
counted as bright pixels (all channels above ``GLYPH_BRIGHT``) inside its box; the count is
normalised to a 1280x720 screen so one pair of ranges serves every resolution and UI scale:

- running (two bars): 560..710, paused (triangle): 380..500. Measured on six Global 1920x1080
  UI 90% recordings 2026-12-21 (188,751 frames): running 621..661, paused 388..471.
- side view (holding a card, a unit selected, a skill pending) hides the button: < 30.
- an effect over it, the mouse cursor or the switch between glyphs gives anything in between.

Geometry follows the client's UI prefab: reference canvas 1920x1080, scaled by height when the
screen is 16:9 or wider and by width otherwise, then by the in-game UI scale (PC 90% / 100%);
the box is given as distances from the top-right corner in reference units.
"""

from __future__ import annotations

from enum import Enum

from ark_costruler.core.color import extract_row_rgb
from ark_costruler.types import Frame, Rect

REF_W, REF_H = 1920.0, 1080.0
# toggle_pause glyph box: (left edge from the right, top, right edge from the right, bottom), reference units.
GLYPH_BOX_REF = (138.0, 57.0, 75.0, 103.5)
GLYPH_BRIGHT = 180
RUNNING_AREA = (560.0, 710.0)
PAUSED_AREA = (380.0, 500.0)


class ButtonState(Enum):
    RUNNING = "running"
    PAUSED = "paused"
    OTHER = "other"  # hidden (side view) or covered: says nothing about pause


def ui_unit(width: int, height: int, ui_scaler: float) -> float:
    """Pixels per reference unit for an element that scales with the in-game UI scale."""
    ref = height / REF_H if width / max(1, height) >= REF_W / REF_H else width / REF_W
    return ref * ui_scaler


def glyph_rows(width: int, height: int, ui_scaler: float) -> tuple[Rect, ...]:
    """One 1-px-tall Rect per scanline of the glyph box (ROI-only backends copy each Rect's centre row)."""
    k = ui_unit(width, height, ui_scaler)
    left, top, right, bottom = GLYPH_BOX_REF
    x0, x1 = int(width - left * k), int(width - right * k)
    y0, y1 = int(top * k), int(bottom * k)
    return tuple(Rect(x0, y, x1 - x0, 1) for y in range(y0, y1))


def read_pause_button(frame: Frame, ui_scaler: float) -> tuple[ButtonState | None, float | None]:
    """Return (state, normalised area); state None when the glyph rows were not captured."""
    rows = glyph_rows(frame.width, frame.height, ui_scaler)
    if not rows:
        return None, None
    bright = 0
    for rect in rows:
        row = extract_row_rgb(frame, rect)
        if len(row) != rect.width:
            return None, None
        bright += sum(1 for p in row if min(p[0], p[1], p[2]) > GLYPH_BRIGHT)
    scale720 = ui_unit(frame.width, frame.height, ui_scaler) * 1.5
    area = bright / (scale720 * scale720)
    if RUNNING_AREA[0] <= area <= RUNNING_AREA[1]:
        return ButtonState.RUNNING, area
    if PAUSED_AREA[0] <= area <= PAUSED_AREA[1]:
        return ButtonState.PAUSED, area
    return ButtonState.OTHER, area
