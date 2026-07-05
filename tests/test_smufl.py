"""Glyph metadata and outline extraction against bravura_metadata.json values."""

from fontTools.ttLib import TTFont

from theoria.notation.outlines import glyph_path_d
from theoria.notation.smufl import (
    FONT_UNITS_PER_STAFF_SPACE,
    engraving_defaults,
    glyph_anchors,
    glyph_bbox,
    glyph_char,
)
from theoria.paths import BRAVURA_FONT


def test_codepoints():
    assert ord(glyph_char("gClef")) == 0xE050
    assert ord(glyph_char("noteheadBlack")) == 0xE0A4
    assert ord(glyph_char("accidentalSharp")) == 0xE262


def test_engraving_defaults_units():
    defaults = engraving_defaults()
    assert defaults["staffLineThickness"] == 0.13
    assert defaults["stemThickness"] == 0.12


def test_stem_anchor():
    assert glyph_anchors("noteheadBlack")["stemUpSE"] == (1.18, 0.168)


def test_outline_extent_matches_metadata_bbox():
    """The extracted outline's extent (font units) must match the published
    bbox (staff spaces) within rounding."""
    (sw_x, sw_y), (ne_x, ne_y) = glyph_bbox("gClef")
    font = TTFont(str(BRAVURA_FONT))
    glyph_set = font.getGlyphSet()
    cmap = font.getBestCmap()
    from fontTools.pens.boundsPen import BoundsPen

    pen = BoundsPen(glyph_set)
    glyph_set[cmap[0xE050]].draw(pen)
    x_min, y_min, x_max, y_max = pen.bounds
    assert abs(x_min / FONT_UNITS_PER_STAFF_SPACE - sw_x) < 0.01
    assert abs(y_min / FONT_UNITS_PER_STAFF_SPACE - sw_y) < 0.01
    assert abs(x_max / FONT_UNITS_PER_STAFF_SPACE - ne_x) < 0.01
    assert abs(y_max / FONT_UNITS_PER_STAFF_SPACE - ne_y) < 0.01


def test_outline_nonempty():
    assert glyph_path_d("noteheadBlack").startswith("M")


def test_note_name_notehead_outlines_exist():
    """U+E150–E1AF letter noteheads (preferred in early chapters) all extract."""
    for letter in "ABCDEFG":
        for suffix in ("Whole", "Half", "Black"):
            assert glyph_path_d(f"note{letter}{suffix}")
