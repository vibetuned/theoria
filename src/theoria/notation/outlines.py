"""Bravura glyph outline extraction with fontTools.

Outlines come out as SVG path `d` strings in font units, y-up — the same
orientation Manim uses, so no flip is applied anywhere. Never render music
glyphs through Pango text: PUA codepoints silently fall back to other fonts.
"""

from __future__ import annotations

from functools import cache

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

from theoria.notation.smufl import glyph_char
from theoria.paths import BRAVURA_FONT


@cache
def _font() -> TTFont:
    return TTFont(str(BRAVURA_FONT))


@cache
def glyph_path_d(name: str) -> str:
    """SVG path data for a SMuFL glyph name, in font units (y-up)."""
    font = _font()
    cmap = font.getBestCmap()
    codepoint = ord(glyph_char(name))
    if codepoint not in cmap:
        raise KeyError(f"Bravura has no outline for {name} (U+{codepoint:04X})")
    glyph_set = font.getGlyphSet()
    pen = SVGPathPen(glyph_set)
    glyph_set[cmap[codepoint]].draw(pen)
    return pen.getCommands()
