"""Tier 1: a five-line staff with a staff-space coordinate system.

Positions are given as (x in staff spaces from the staff's left edge, step in
diatonic steps above the bottom line — lines are even steps 0/2/4/6/8). The
staff carries its own origin marker, so it can be centered or shifted freely
and still place glyphs correctly.
"""

from __future__ import annotations

import numpy as np
from manimlib import ORIGIN, Rectangle, VectorizedPoint, VGroup

from theoria.core.pitches import diatonic_steps_from
from theoria.notation.glyphs import DEFAULT_STAFF_SPACE, Notehead, SmuflGlyph
from theoria.notation.smufl import engraving_defaults
from theoria.theme import INK

CLEF_STEPS = {"gClef": 2, "fClef": 6}  # reference line: G line / F line
STAFF_REFERENCE = {"treble": "E4", "bass": "G2"}  # pitch of the bottom line
# minimum space between the two staves of a grand staff, in staff spaces:
# room for a tenor's ledger lines (to G4) and an alto's (to A3) to read
# unambiguously as belonging to their own staff
MIN_GAP_SS = 6.0


class Staff(VGroup):
    def __init__(
        self,
        width_ss: float = 32.0,
        staff_space: float = DEFAULT_STAFF_SPACE,
        color=INK,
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
        self, x_ss: float, step: float, head_width_ss: float = 1.2, color=INK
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


def grand_staff(
    width_ss: float = 34.0,
    staff_space: float = 0.28,
    treble_y: float = 1.6,
    bass_y: float = -0.2,
) -> dict[str, Staff]:
    """A treble+bass staff pair, centered horizontally, not yet on a scene.
    Returns {"treble": Staff, "bass": Staff} (add clefs via .clef()).

    The staves are kept at least MIN_GAP_SS staff spaces apart. The old
    defaults (centres 1.8 apart at 0.28) left ~2.4 staff spaces between
    them, so a tenor F4 on bass-staff ledger lines sat exactly where the
    treble's E4 line is — chords read a step off (V13 lost its seventh,
    G major read as G7). A gap that is too small is widened, mostly
    upward (captions live at the bottom edge)."""
    min_distance = (4 + MIN_GAP_SS) * staff_space
    if treble_y - bass_y < min_distance:
        extra = min_distance - (treble_y - bass_y)
        treble_y += 0.65 * extra
        bass_y -= 0.35 * extra
    staves = {}
    for name, y in (("treble", treble_y), ("bass", bass_y)):
        staff = Staff(width_ss=width_ss, staff_space=staff_space)
        staff.center()
        staff.shift(np.array([0.0, y, 0.0]))
        staves[name] = staff
    return staves


ACCIDENTAL_GLYPHS = {"#": "accidentalSharp", "-": "accidentalFlat"}

# standard treble-clef signature positions (diatonic steps, E4 line = 0),
# in accumulation order: sharps F C G D A E B, flats B E A D G C F
_SIGNATURE_STEPS = {
    "#": (8, 5, 9, 6, 3, 7, 4),
    "-": (4, 7, 3, 6, 2, 5, 1),
}


# a clef's signature steps relative to the treble's (bass: a third lower
# on the staff, i.e. every step two lower)
_SIGNATURE_SHIFT = {"treble": 0, "bass": -2}


def signature_glyphs(staff: Staff, key: str, x_start: float = 3.2, clef: str = "treble") -> VGroup:
    """The key signature of `key` as placed accidental glyphs on a treble
    (or `clef="bass"`) staff, starting at `x_start` staff spaces. Works for
    major and minor keys (music21 supplies the shared signature)."""
    from music21 import key as m21_key

    sharps = m21_key.Key(key[0].upper() + key[1:], "minor" if key[0].islower() else "major").sharps
    kind = "#" if sharps >= 0 else "-"
    glyph_name = ACCIDENTAL_GLYPHS[kind]
    shift = _SIGNATURE_SHIFT[clef]
    group = VGroup()
    for i in range(abs(sharps)):
        glyph = SmuflGlyph(glyph_name, staff_space=staff.staff_space)
        staff.place(glyph, x_start + i * 1.1, _SIGNATURE_STEPS[kind][i] + shift)
        group.add(glyph)
    return group


def place_satb(
    staves: dict[str, Staff], pitches: tuple, x_ss: float, duration: str = "half"
):
    """Noteheads + ledger lines + accidentals for an SATB chord at one x
    position. `pitches` is ascending (bass, tenor, alto, soprano);
    grand-staff convention: bass+tenor on the bass staff, alto+soprano on
    the treble, regardless of register.
    Returns ({pitch: head}, extras VGroup — ledgers and accidentals)."""
    heads, extras = {}, VGroup()
    for voice_index, pitch in enumerate(pitches):
        staff_name = "bass" if voice_index < 2 else "treble"
        staff = staves[staff_name]
        step = diatonic_steps_from(pitch, STAFF_REFERENCE[staff_name])
        extras.add(staff.ledger_lines(x_ss, step))
        head = Notehead(duration, staff_space=staff.staff_space)
        staff.place(head, x_ss, step)
        heads[pitch] = head
        accidental = ACCIDENTAL_GLYPHS.get(pitch[1] if len(pitch) > 2 else "")
        if accidental:
            glyph = SmuflGlyph(accidental, staff_space=staff.staff_space)
            staff.place(glyph, x_ss - 1.3, step)
            extras.add(glyph)
    return heads, extras


def system_scale(n_chords: int) -> float:
    """Size heuristic for chord rows: shrink the system as the count grows
    (full size up to 7 chords, 4/5 above that, 3/4 from 10, 2/3 from 13)."""
    if n_chords <= 7:
        return 1.0
    if n_chords < 10:
        return 0.8
    if n_chords < 13:
        return 0.75
    return 0.65


def grand_staff_for(
    n_slots: int,
    base_staff_space: float = 0.28,
    usable_width: float = 13.0,
    treble_y: float = 1.6,
    bass_y: float = -0.2,
    clef_margin_ss: float = 5.0,
    right_margin_ss: float = 2.5,
) -> tuple[dict[str, Staff], list[float]]:
    """A grand staff sized for `n_slots` chord positions, plus the x
    positions (staff spaces) that keep every chord inside the system.
    Use this instead of hand-picking x values."""
    staff_space = base_staff_space * system_scale(n_slots)
    width_ss = usable_width / staff_space
    staves = grand_staff(
        width_ss=width_ss, staff_space=staff_space, treble_y=treble_y, bass_y=bass_y
    )
    span = width_ss - clef_margin_ss - right_margin_ss
    if n_slots == 1:
        xs = [clef_margin_ss + span / 2]
    else:
        xs = [clef_margin_ss + i * span / (n_slots - 1) for i in range(n_slots)]
    return staves, xs
