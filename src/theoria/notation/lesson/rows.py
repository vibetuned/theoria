"""Tier 1 lesson music: big single-staff note rows, a piano keyboard, and
the marks drawn around them (step marks, brackets, staff highlights).

Positions are known exactly (staff spaces), so labels sit under each
note and highlights cover the right degree — the didactic workhorse for
pitch lessons. Engraving rules followed here: accidentals tidy (the
highest nearest its notehead, lower ones staggered left only where they
would collide), a second's upper head steps aside, a unison's second head
sits beside the first.
"""

from __future__ import annotations

import numpy as np
from manimlib import DOWN, RIGHT, UP, Line, Rectangle, Text, VGroup

from theoria.core.pitches import diatonic_steps_from, semitones_between
from theoria.core.spelling import midi_number, pitch_label, split_pitch
from theoria.notation.glyphs import NamedNotehead, Notehead, SmuflGlyph, stem_for
from theoria.notation.lesson.base import LABEL_SIZE, SMALL_SIZE, words
from theoria.notation.staff import STAFF_REFERENCE, Staff
from theoria.theme import BLUE, HIGHLIGHT, INK, MUTED, RED

_ACCIDENTALS = {
    "#": "accidentalSharp",
    "-": "accidentalFlat",
    "##": "accidentalDoubleSharp",
    "--": "accidentalDoubleFlat",
    "n": "accidentalNatural",
}
_NAMED_SUFFIX = {"#": "Sharp", "-": "Flat"}

ACCIDENTAL_GAP_SS = 0.25  # accidental's right edge to its notehead
ACCIDENTAL_COLUMN_GAP_SS = 0.2  # between staggered accidental columns


def _is_head(mob) -> bool:
    return isinstance(mob, (Notehead, NamedNotehead))


def _is_accidental(mob) -> bool:
    return isinstance(mob, SmuflGlyph) and mob.glyph_name.startswith("accidental")


def tidy_accidentals(group: VGroup, staff_space: float, gap_ss: float = ACCIDENTAL_GAP_SS) -> VGroup:
    """Engravers' order for the accidentals of one note or chord column:
    the highest sits nearest the noteheads (its right edge `gap_ss` left
    of the leftmost head); a lower one moves one column further left only
    where it would collide with an accidental already placed. Each column
    is as wide as its widest sign, so a double flat never touches its
    neighbour; signs are right-aligned in their column."""
    signs = [m for m in group if _is_accidental(m)]
    heads = [m for m in group if _is_head(m)]
    if not signs or not heads:
        return group
    columns: list[list] = []
    for sign in sorted(signs, key=lambda s: -s.origin()[1]):  # highest first
        k = 0
        while k < len(columns) and any(
            sign.get_bottom()[1] < other.get_top()[1] and sign.get_top()[1] > other.get_bottom()[1] for other in columns[k]
        ):
            k += 1
        if k == len(columns):
            columns.append([])
        columns[k].append(sign)
    right = min(h.get_left()[0] for h in heads) - gap_ss * staff_space
    for column in columns:
        for sign in column:
            sign.shift(RIGHT * (right - sign.get_right()[0]))
        right -= max(sign.get_width() for sign in column) + ACCIDENTAL_COLUMN_GAP_SS * staff_space
    return group


class NoteRow(VGroup):
    """A short line of notes on one large staff.

    `pitches`: music21 names ('C4', 'F#4', 'B-3'; 'Bn4' draws a natural
    sign); `None` leaves a gap; a list is a column — an interval or chord
    at one x (use whole notes). `named=True` uses the SMuFL note-name
    noteheads (letter inside the head) — the CLAUDE.md rule for lessons
    that first introduce pitches. Accidentals are drawn before the head
    unless `named` (the named head carries its own sharp/flat), or
    `show_accidentals=False`.

    `notes[i]` is note i's group — per tone: head, ledger lines, accidental
    (if any); then the stem — so `row.notes[i].set_color(...)` lights a
    whole note; `tones(i)` splits a column tone by tone, `signs(i)` gives
    its accidentals. `place(x, y)` positions the row by its STAFF centre.
    """

    def __init__(
        self,
        pitches: list,
        clef: str = "treble",
        staff_space: float = 0.42,
        spacing_ss: float = 4.2,
        duration: str = "quarter",
        named: bool = False,
        show_accidentals: bool = True,
        chord: bool = False,
        left_margin_ss: float = 5.5,
        right_margin_ss: float = 2.0,
        color=INK,
    ):
        super().__init__()
        columns = 1 if chord else len(pitches)
        width_ss = left_margin_ss + spacing_ss * max(columns - 1, 0) + 1.5 + right_margin_ss
        self.staff = Staff(width_ss=width_ss, staff_space=staff_space, color=color)
        clef_name = "gClef" if clef == "treble" else "fClef"
        self.clef = self.staff.clef(clef_name, x_ss=0.8, color=color)
        self.add(self.staff, self.clef)
        self.notes: list[VGroup | None] = []
        self.steps: list[float | None] = []
        reference = STAFF_REFERENCE[clef]
        head_width = 1.7 if duration == "whole" else 1.2
        for i, entry in enumerate(pitches):
            if entry is None:
                self.notes.append(None)
                self.steps.append(None)
                continue
            x = left_margin_ss + (0 if chord else i * spacing_ss)
            column = isinstance(entry, (list, tuple))
            names = sorted(entry, key=lambda q: diatonic_steps_from(q, reference)) if column else [entry]
            parts = VGroup()
            previous_step, shifted = None, False
            for name in names:
                letter, accidental, _ = split_pitch(name)
                step = diatonic_steps_from(name, reference)
                dx = 0.0
                if previous_step is not None and step == previous_step:
                    dx = head_width + 0.05  # a unison: the second head beside the first
                elif previous_step is not None and step - previous_step == 1 and not shifted:
                    dx, shifted = head_width * 0.92, True  # a second: the upper head steps aside
                else:
                    shifted = False
                previous_step = step
                if named and accidental in ("", "n", "#", "-"):
                    head = NamedNotehead(letter + _NAMED_SUFFIX.get(accidental, ""), duration, staff_space=staff_space, color=color)
                else:
                    head = Notehead(duration, staff_space=staff_space, color=color)
                self.staff.place(head, x + dx, step)
                parts.add(head)
                parts.add(self.staff.ledger_lines(x + dx, step, head_width_ss=head_width * 0.75, color=color))
                if show_accidentals and accidental and not (named and accidental in ("#", "-")):
                    glyph = SmuflGlyph(_ACCIDENTALS[accidental], staff_space=staff_space, color=color)
                    self.staff.place(glyph, x - 1.6, step)
                    parts.add(glyph)
            tidy_accidentals(parts, staff_space)
            if not column and duration in ("quarter", "half") and not chord:
                parts.add(stem_for(parts[0], "up" if step < 4 else "down", color=color))
            self.notes.append(parts)
            self.steps.append(step)
            self.add(parts)

    # -- placement -------------------------------------------------------------
    def place(self, x: float, y: float) -> NoteRow:
        """Put the row's STAFF centre at (x, y) — centring the whole group
        would move the staff whenever the notes' range changes."""
        self.shift(np.array([x, y, 0.0]) - self.staff.get_center())
        return self

    def head(self, i: int):
        return self.notes[i][0]

    def note_x(self, i: int) -> float:
        return self.head(i).get_center()[0]

    def x_ss(self, i: int) -> float:
        """Staff-space x of note i's head origin (its left edge)."""
        return (self.head(i).origin()[0] - self.staff.origin()[0]) / self.staff.staff_space

    def tones(self, i: int) -> list[VGroup]:
        """Column i tone by tone, bottom to top: each head with its ledger
        lines and accidental (a single note's stem joins its one tone) —
        to reveal or colour one tone at a time."""
        tones, current = [], None
        for part in self.notes[i]:
            if _is_head(part):
                current = VGroup(part)
                tones.append(current)
            else:
                current.add(part)
        return tones

    def signs(self, i: int) -> VGroup:
        """The accidental glyphs of note i."""
        return VGroup(*(m for m in self.notes[i] if _is_accidental(m)))

    def add_sign(self, i: int, glyph_name: str = "accidentalNatural") -> SmuflGlyph:
        """Draw an extra accidental (a courtesy natural) before note i's
        lowest head; it joins the note's group so it lights with it."""
        ss = self.staff.staff_space
        step = (self.head(i).origin()[1] - self.staff.origin()[1]) / (0.5 * ss)
        glyph = SmuflGlyph(glyph_name, staff_space=ss)
        self.staff.place(glyph, self.x_ss(i) - 1.6, step)
        self.notes[i].add(glyph)
        tidy_accidentals(self.notes[i], self.staff.staff_space)
        return glyph

    # -- labels ------------------------------------------------------------------
    def label_under(self, i: int, text: str, size: float = LABEL_SIZE, color=INK, buff: float = 0.35) -> Text:
        """A label under note i, below the staff (or below its ledger lines)."""
        mob = words(text, size, color)
        bottom = min(self.staff.get_bottom()[1], self.notes[i].get_bottom()[1])
        mob.move_to(np.array([self.note_x(i), bottom - buff - mob.get_height() / 2, 0.0]))
        return mob

    def labels_under(self, texts: list[str | None], **kwargs) -> VGroup:
        """Labels under the notes on one shared baseline. The group is
        indexed like the row: `labels[i]` belongs to note i, and a gap (no
        text, or no note) holds an empty placeholder group."""
        group = VGroup()
        drawn = []
        for i, text in enumerate(texts):
            if text is not None and i < len(self.notes) and self.notes[i] is not None:
                mob = self.label_under(i, text, **kwargs)
                drawn.append(mob)
                group.add(mob)
            else:
                group.add(VGroup())
        # one shared baseline: align every label to the lowest one
        if len(drawn) > 1:
            low = min(m.get_center()[1] for m in drawn)
            for m in drawn:
                m.set_y(low)
        return group

    def label_between(self, i: int, j: int, text: str, size: float = SMALL_SIZE, color=MUTED, above: bool = True) -> Text:
        """A label centred between notes i and j, above (or below) the staff."""
        x = (self.note_x(i) + self.note_x(j)) / 2
        mob = words(text, size, color)
        if above:
            top = max(self.staff.get_top()[1], self.notes[i].get_top()[1], self.notes[j].get_top()[1])
            mob.move_to(np.array([x, top + 0.3 + mob.get_height() / 2, 0.0]))
        else:
            bottom = min(self.staff.get_bottom()[1], self.notes[i].get_bottom()[1], self.notes[j].get_bottom()[1])
            mob.move_to(np.array([x, bottom - 0.3 - mob.get_height() / 2, 0.0]))
        return mob


def row_of(entries, x: float = 0.0, y: float = 0.9, staff_space: float = 0.4, spacing: float = 3.4,
           duration: str = "whole", **kwargs) -> NoteRow:
    """A NoteRow of whole notes placed by its staff centre at (x, y)."""
    return NoteRow(entries, staff_space=staff_space, spacing_ss=spacing, duration=duration, **kwargs).place(x, y)


def note_on(staff: Staff, pitch: str, x_ss: float, clef: str = "treble", named: bool = False,
            duration: str = "whole", color=INK) -> VGroup:
    """One notehead on a bare staff (letter inside if `named`) plus any
    ledger lines: VGroup(head, ledgers)."""
    step = diatonic_steps_from(pitch, STAFF_REFERENCE[clef])
    if named:
        head = NamedNotehead(pitch[0], duration, staff_space=staff.staff_space, color=color)
    else:
        head = Notehead(duration, staff_space=staff.staff_space, color=color)
    staff.place(head, x_ss, step)
    width = 1.7 if duration == "whole" else 1.2
    return VGroup(head, staff.ledger_lines(x_ss, step, head_width_ss=width * 0.75))


# ---------------------------------------------------------------------------
# Marks around rows and staves


def degree_band(staff: Staff, step: float, color=BLUE, opacity: float = 0.18) -> Rectangle:
    """A tinted strip over one staff degree (a space, or the band of a line)."""
    ss = staff.staff_space
    strip = Rectangle(
        width=staff.width_ss * ss, height=ss * 0.6,
        fill_color=color, fill_opacity=opacity, stroke_width=0,
    )
    strip.move_to(staff.point_for(staff.width_ss / 2, step))
    return strip


def line_glow(staff: Staff, index: int, color=HIGHLIGHT) -> Rectangle:
    """A thick coloured copy of staff line `index` (0 = bottom line)."""
    line = staff.lines[index]
    return Rectangle(
        width=line.get_width(), height=staff.staff_space * 0.16,
        fill_color=color, fill_opacity=1.0, stroke_width=0,
    ).move_to(line.get_center())


def bracket(x0: float, x1: float, y: float, text: str, color=BLUE, below: bool = True, size: float = LABEL_SIZE) -> VGroup:
    """A square bracket from x0 to x1 with its label (under or over it)."""
    tick = 0.18 if below else -0.18
    line = VGroup(
        Line(np.array([x0, y + tick, 0]), np.array([x0, y, 0])),
        Line(np.array([x0, y, 0]), np.array([x1, y, 0])),
        Line(np.array([x1, y, 0]), np.array([x1, y + tick, 0])),
    ).set_stroke(color, width=4)
    label = words(text, size, color)
    label.next_to(line, DOWN if below else UP, buff=0.15)
    return VGroup(line, label)


STEP_LABELS = {1: "H", 2: "W", 3: "1½"}  # semitones -> mark (English default)
STEP_COLORS = {1: HIGHLIGHT, 2: BLUE}  # anything else: RED


def step_marks(row: NoteRow, pitches: list[str], color_for=None, labels: dict[int, str] | None = None,
               size: float = 40) -> VGroup:
    """Step marks between neighbouring notes (W / H / 1½ by default), on
    one baseline above the staff. `labels` maps semitones to the printed
    mark ({1: 'H', 2: 'G'} — from the content file, to translate);
    `color_for(i, text)` overrides the colour of mark i."""
    labels = labels or STEP_LABELS
    top = max([row.staff.get_top()[1]] + [n.get_top()[1] for n in row.notes if n is not None])
    marks = VGroup()
    for i in range(len(pitches) - 1):
        semis = midi_number(pitches[i + 1]) - midi_number(pitches[i])
        text = labels.get(semis, "?")
        color = color_for(i, text) if color_for else STEP_COLORS.get(semis, RED)
        mark = words(text, size, color, weight="BOLD")
        mark.move_to(np.array([(row.note_x(i) + row.note_x(i + 1)) / 2, top + 0.4, 0.0]))
        marks.add(mark)
    return marks


def time_signature(top: str, bottom: str, staff_space: float = 0.42) -> VGroup:
    """A free-standing time signature from SMuFL digits (centred stack)."""
    def number(digits: str) -> VGroup:
        glyphs = VGroup(*(SmuflGlyph(f"timeSig{d}", staff_space=staff_space) for d in digits))
        return glyphs.arrange(RIGHT, buff=0.02)

    upper, lower = number(top), number(bottom)
    upper.move_to(UP * staff_space)
    lower.move_to(DOWN * staff_space)
    return VGroup(upper, lower)


# ---------------------------------------------------------------------------
# A piano keyboard: half and whole steps are easiest to SEE on the keys.

_WHITE_PCS = (0, 2, 4, 5, 7, 9, 11)


class Keyboard(VGroup):
    """Piano keys from `low` to `high` (pitch names, both white keys).
    `key(pitch)` returns the key rectangle for any spelling of a pitch."""

    def __init__(self, low: str = "C4", high: str = "C5", white_width: float = 0.62, height: float = 2.4):
        from theoria.theme import KEY_WHITE

        super().__init__()
        lo, hi = midi_number(low), midi_number(high)
        self.keys: dict[int, Rectangle] = {}
        whites, blacks = VGroup(), VGroup()
        x = 0.0
        for midi in range(lo, hi + 1):
            if midi % 12 in _WHITE_PCS:
                rect = Rectangle(
                    width=white_width, height=height,
                    fill_color=KEY_WHITE, fill_opacity=1.0, stroke_color=INK, stroke_width=2.5,
                )
                rect.move_to(np.array([x + white_width / 2, 0.0, 0.0]))
                whites.add(rect)
                self.keys[midi] = rect
                x += white_width
            else:
                rect = Rectangle(
                    width=white_width * 0.6, height=height * 0.62,
                    fill_color=INK, fill_opacity=1.0, stroke_color=INK, stroke_width=1.5,
                )
                rect.move_to(np.array([x, height * 0.19, 0.0]))
                blacks.add(rect)
                self.keys[midi] = rect
        self.whites, self.blacks = whites, blacks
        self.add(whites, blacks)  # blacks drawn on top
        self.center()

    def key(self, pitch: str):
        return self.keys[midi_number(pitch)]

    def is_black(self, pitch: str) -> bool:
        return midi_number(pitch) % 12 not in _WHITE_PCS

    def press(self, pitch: str, color=HIGHLIGHT):
        """Colour a key (returns the key so callers can animate/restore)."""
        rect = self.key(pitch)
        rect.set_fill(color, opacity=1.0)
        return rect

    def release(self, pitch: str):
        from theoria.theme import KEY_WHITE

        rect = self.key(pitch)
        rect.set_fill(INK if self.is_black(pitch) else KEY_WHITE, opacity=1.0)
        return rect

    def dot(self, pitch: str, color=HIGHLIGHT, radius: float = 0.14):
        """A marker dot near the bottom of a key (keeps the key colour)."""
        from manimlib import Dot

        rect = self.key(pitch)
        return Dot(radius=radius, fill_color=color).move_to(
            rect.get_bottom() + UP * (0.35 if not self.is_black(pitch) else 0.3)
        )

    def letter(self, pitch: str, text: str | None = None, size: float = SMALL_SIZE, color=INK, names=None):
        """A pitch name under a key: `text` as given, else the pitch's name
        with its letter translated by `names` (see spelling.pitch_label:
        {'B': 'H'} or seven names from the content file)."""
        label = text or pitch_label(pitch, names)
        return words(label, size, color).next_to(self.key(pitch), DOWN, buff=0.18)


def half_step_count(keyboard: Keyboard, low: str, high: str, color=HIGHLIGHT, size: float = 34) -> VGroup:
    """Numbers 1, 2, 3 ... just above the keyboard, one over every key
    above `low` up to `high`: the half steps, counted key by key."""
    group = VGroup()
    base = midi_number(low)
    top = keyboard.get_top()[1]
    for k in range(1, semitones_between(low, high) + 1):
        rect = keyboard.keys[base + k]
        number = words(str(k), size, color, weight="BOLD")
        number.move_to(np.array([rect.get_center()[0], top + 0.3, 0.0]))
        group.add(number)
    return group
