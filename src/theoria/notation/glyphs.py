"""Tier 1: SMuFL glyphs as Manim mobjects.

Glyph outlines are fontTools-extracted Bravura paths in font units (y-up,
matching Manim — no flip anywhere). Each glyph keeps its SMuFL registration
point (origin = baseline) as an invisible marker so it can be placed on a
staff and queried for anchor points after being shifted.

Anchor math assumes rigid transforms (shift) after construction; re-scaling a
built glyph invalidates `anchor_point`.
"""

from __future__ import annotations

import numpy as np
import svgelements as se
from manimlib import ORIGIN, Rectangle, VectorizedPoint
from manimlib.mobject.svg.svg_mobject import VMobjectFromSVGPath

from theoria.notation.outlines import glyph_path_d
from theoria.notation.smufl import (
    FONT_UNITS_PER_STAFF_SPACE,
    engraving_defaults,
    glyph_anchors,
)
from theoria.theme import INK

DEFAULT_STAFF_SPACE = 0.35  # scene units per staff space

NOTEHEAD_BY_DURATION = {
    "whole": "noteheadWhole",
    "half": "noteheadHalf",
    "quarter": "noteheadBlack",
}


class SmuflGlyph(VMobjectFromSVGPath):
    def __init__(
        self,
        glyph_name: str,
        staff_space: float = DEFAULT_STAFF_SPACE,
        color=INK,
        **kwargs,
    ):
        self.glyph_name = glyph_name
        self.staff_space = staff_space
        path = se.Path(glyph_path_d(glyph_name))
        super().__init__(
            path,
            fill_color=color,
            fill_opacity=1.0,
            stroke_width=0.0,
            **kwargs,
        )
        self.scale(staff_space / FONT_UNITS_PER_STAFF_SPACE, about_point=ORIGIN)
        self._origin_marker = VectorizedPoint(ORIGIN)
        self.add(self._origin_marker)

    def origin(self) -> np.ndarray:
        """Current scene position of the glyph's SMuFL registration point."""
        return self._origin_marker.get_center()

    def anchor_point(self, anchor: str) -> np.ndarray:
        """Scene position of a SMuFL anchor (e.g. "stemUpSE")."""
        ax, ay = glyph_anchors(self.glyph_name)[anchor]
        return self.origin() + np.array([ax, ay, 0.0]) * self.staff_space


class Notehead(SmuflGlyph):
    def __init__(self, duration: str = "quarter", **kwargs):
        super().__init__(NOTEHEAD_BY_DURATION[duration], **kwargs)


_NAMED_HEAD_SUFFIX = {"whole": "Whole", "half": "Half", "quarter": "Black"}


class NamedNotehead(SmuflGlyph):
    """Notehead with the note name inside (SMuFL U+E150–E1AF) — preferred when
    a lesson first introduces pitches. `name` is a letter A–G or solfège
    syllable (Do, Re, Mi, Fa, Sol, La, Ti/Si)."""

    def __init__(self, name: str, duration: str = "quarter", **kwargs):
        glyph = f"note{name[:1].upper()}{name[1:]}{_NAMED_HEAD_SUFFIX[duration]}"
        super().__init__(glyph, **kwargs)


def stem_for(
    notehead: SmuflGlyph,
    direction: str = "up",
    length_ss: float = 3.5,
    color=INK,
) -> Rectangle:
    """A stem attached at the notehead's SMuFL stem anchor."""
    ss = notehead.staff_space
    thickness = engraving_defaults()["stemThickness"] * ss
    origin_y = notehead.origin()[1]
    if direction == "up":
        attach = notehead.anchor_point("stemUpSE")
        x_center = attach[0] - thickness / 2
        y_top, y_bottom = origin_y + length_ss * ss, attach[1]
    else:
        attach = notehead.anchor_point("stemDownNW")
        x_center = attach[0] + thickness / 2
        y_top, y_bottom = attach[1], origin_y - length_ss * ss
    stem = Rectangle(
        width=thickness,
        height=y_top - y_bottom,
        fill_color=color,
        fill_opacity=1.0,
        stroke_width=0.0,
    )
    stem.move_to(np.array([x_center, (y_top + y_bottom) / 2, 0.0]))
    return stem
