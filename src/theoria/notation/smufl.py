"""SMuFL metadata access: glyph codepoints, anchors, bboxes, engraving defaults.

All coordinates and thicknesses returned here are in staff spaces (SMuFL's
native unit). 1 staff space = 250 Bravura font units (1000 upm / 4).
"""

from __future__ import annotations

import json
from functools import cache

from theoria.paths import BRAVURA_METADATA, GLYPHNAMES

FONT_UNITS_PER_STAFF_SPACE = 250.0


@cache
def _bravura() -> dict:
    return json.loads(BRAVURA_METADATA.read_text())


@cache
def _glyphnames() -> dict:
    return json.loads(GLYPHNAMES.read_text())


def glyph_char(name: str) -> str:
    """The codepoint of a SMuFL glyph name, as a one-character string."""
    codepoint = _glyphnames()[name]["codepoint"]  # e.g. "U+E050"
    return chr(int(codepoint[2:], 16))


@cache
def engraving_defaults() -> dict[str, float]:
    return dict(_bravura()["engravingDefaults"])


def glyph_anchors(name: str) -> dict[str, tuple[float, float]]:
    """Anchor points (staff spaces, y-up, relative to glyph origin)."""
    anchors = _bravura()["glyphsWithAnchors"].get(name, {})
    return {k: (v[0], v[1]) for k, v in anchors.items()}


def glyph_bbox(name: str) -> tuple[tuple[float, float], tuple[float, float]]:
    """((sw_x, sw_y), (ne_x, ne_y)) in staff spaces."""
    box = _bravura()["glyphBBoxes"][name]
    return (tuple(box["bBoxSW"]), tuple(box["bBoxNE"]))


def glyph_advance(name: str) -> float:
    return _bravura()["glyphAdvanceWidths"][name]
