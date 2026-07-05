"""Tier 1: a five-line staff with a staff-space coordinate system.

Positions are given as (x in staff spaces from the staff's left edge, step in
diatonic steps above the bottom line — lines are even steps 0/2/4/6/8). The
staff carries its own origin marker, so it can be centered or shifted freely
and still place glyphs correctly.
"""

from __future__ import annotations

import numpy as np
from manimlib import ORIGIN, WHITE, Rectangle, VectorizedPoint, VGroup

from theoria.notation.glyphs import DEFAULT_STAFF_SPACE, SmuflGlyph
from theoria.notation.smufl import engraving_defaults

CLEF_STEPS = {"gClef": 2, "fClef": 6}  # reference line: G line / F line


class Staff(VGroup):
    def __init__(
        self,
        width_ss: float = 32.0,
        staff_space: float = DEFAULT_STAFF_SPACE,
        color=WHITE,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.staff_space = staff_space
        self.width_ss = width_ss
        thickness = engraving_defaults()["staffLineThickness"] * staff_space
        self.lines = VGroup(
            *(
                Rectangle(
                    width=width_ss * staff_space,
                    height=thickness,
                    fill_color=color,
                    fill_opacity=1.0,
                    stroke_width=0.0,
                ).move_to(np.array([width_ss * staff_space / 2, i * staff_space, 0.0]))
                for i in range(5)
            )
        )
        self._origin_marker = VectorizedPoint(ORIGIN)
        self.add(self.lines, self._origin_marker)

    def origin(self) -> np.ndarray:
        """Scene position of (x=0, step=0): left end of the bottom line."""
        return self._origin_marker.get_center()

    def point_for(self, x_ss: float, step: float) -> np.ndarray:
        """Scene point for a staff position (diatonic steps are 0.5 ss apart)."""
        return self.origin() + np.array(
            [x_ss * self.staff_space, step * 0.5 * self.staff_space, 0.0]
        )

    def place(self, glyph: SmuflGlyph, x_ss: float, step: float) -> SmuflGlyph:
        """Shift a glyph so its SMuFL origin sits at the given staff position."""
        glyph.shift(self.point_for(x_ss, step) - glyph.origin())
        return glyph

    def clef(self, name: str = "gClef", x_ss: float = 1.0, **kwargs) -> SmuflGlyph:
        """A clef glyph placed on its reference line."""
        glyph = SmuflGlyph(name, staff_space=self.staff_space, **kwargs)
        return self.place(glyph, x_ss, CLEF_STEPS[name])

    def ledger_lines(
        self, x_ss: float, step: float, head_width_ss: float = 1.2, color=WHITE
    ) -> VGroup:
        """Ledger lines a notehead at (x_ss, step) needs. Lines sit on even
        steps below -2 or above 10; empty group if none are needed."""
        defaults = engraving_defaults()
        thickness = defaults["legerLineThickness"] * self.staff_space
        width = (head_width_ss + 2 * defaults["legerLineExtension"]) * self.staff_space
        if step <= -2:
            lines_at = range(-2, int(step) - 1, -2)
        elif step >= 10:
            lines_at = range(10, int(step) + 1, 2)
        else:
            lines_at = ()
        group = VGroup()
        for line_step in lines_at:
            line = Rectangle(
                width=width,
                height=thickness,
                fill_color=color,
                fill_opacity=1.0,
                stroke_width=0.0,
            )
            center = self.point_for(x_ss + head_width_ss / 2, line_step)
            line.move_to(center)
            group.add(line)
        return group
