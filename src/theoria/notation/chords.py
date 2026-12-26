"""Four-part chords on a grand staff, for harmony lessons (Tier 1).

`ChordStaff` is the harmony courses' workhorse in the short-lesson style
(see theoria.notation.lesson): a big two-staff system with brace, clefs and
key signatures in BOTH clefs, and a few SATB chords placed by the rules of
four-part writing — soprano and alto on the treble staff, tenor and bass
on the bass staff (stems up for S/T, down for A/B when `stems=True`),
seconds and unisons drawn apart, accidentals only where the key signature
doesn't already cover the note, staggered when they would collide.

Everything a harmony lesson points at is addressable: a voice of a chord
(`voice(i, "tenor")`), its notehead centre, a voice-leading line between
two chords, a motion arrow, an interval bracket, a numeral under the
system — so captions can always point at what they talk about.

Positions are computed here, never hand-picked (the CLAUDE.md chord-row
rule): pass the chords, a width and a centre.
"""

from __future__ import annotations

import numpy as np
from manimlib import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Arrow,
    Line,
    Rectangle,
    Text,
    VGroup,
)

from theoria.core.pitches import diatonic_steps_from
from theoria.notation.glyphs import Notehead, SmuflGlyph, stem_for
from theoria.notation.staff import STAFF_REFERENCE, Staff
from theoria.theme import BLUE as BLUE_ANALYSIS
from theoria.theme import FONT, HIGHLIGHT, INK

VOICES = ("bass", "tenor", "alto", "soprano")
_STAFF_OF = {"bass": "bass", "tenor": "bass", "alto": "treble", "soprano": "treble"}
_STEM_UP = {"soprano": True, "alto": False, "tenor": True, "bass": False}
_ACCIDENTAL = {2: "accidentalDoubleSharp", 1: "accidentalSharp", 0: "accidentalNatural",
               -1: "accidentalFlat", -2: "accidentalDoubleFlat"}
# key-signature positions (diatonic steps above the bottom line), in order
_SIGNATURE_STEPS = {
    "treble": {"#": (8, 5, 9, 6, 3, 7, 4), "-": (4, 7, 3, 6, 2, 5, 1)},
    "bass": {"#": (6, 3, 7, 4, 1, 5, 2), "-": (2, 5, 1, 4, 0, 3, -1)},
}


def _text(text: str, size: float, color=INK, weight: str = "NORMAL") -> Text:
    return Text(text, font=FONT, font_size=size, color=color, weight=weight).set_color(color)


def _numeral_mob(text: str, figures: str | None, size: float, color):
    """A bold numeral, with the book's stacked figures to its right."""
    mob = _text(text, size, color, weight="BOLD")
    if not figures:
        return mob
    digits = VGroup(*(_text(f, size * 0.55, color, weight="BOLD") for f in figures.split()))
    digits.arrange(DOWN, buff=0.02)
    digits.next_to(mob, RIGHT, buff=0.05).align_to(mob, UP).shift(UP * 0.08)
    return VGroup(mob, digits)


def _voice_index(voice) -> int:
    return voice if isinstance(voice, int) else VOICES.index(voice)


def key_alterations(key: str) -> dict[str, int]:
    """Letter -> alteration the key signature applies ('G' -> {'F': 1})."""
    from music21 import key as m21_key

    mode = "minor" if key[0].islower() else "major"
    k = m21_key.Key(key[0].upper() + key[1:], mode)
    return {p.step: int(p.alter) for p in k.alteredPitches}


def _parse(name: str) -> tuple[str, int]:
    """'F#4' -> ('F', 1); 'B-3' -> ('B', -1)."""
    letter, middle = name[0].upper(), name[1:-1]
    return letter, middle.count("#") - middle.count("-")


class ChordStaff(VGroup):
    """A grand staff holding a few four-part chords.

    `chords`: list of (bass, tenor, alto, soprano) pitch-name tuples
    (music21 spelling: 'F#4', 'B-3'); a whole chord or a single voice may be
    None (an empty slot to fill later). `key` sets both signatures (lower
    case = minor). `duration` 'whole' (no stems — the default, and the
    textbook look for four-part examples) or 'half'/'quarter' (SATB stems:
    S/T up, A/B down; they add ~1 unit above and below, so use a smaller
    staff_space or fewer annotations). `bounds` (top, bottom) is the stage
    the system must fit — the default suits a title shown as a corner tag
    and a two-line caption; with a full title pass (2.75, -2.45). The
    system centres itself there and shrinks only for extreme ledger notes. The frame (`self.frame`) and each voice are separate
    submobjects, so a scene can fade in the staves first and the notes one
    voice at a time.
    """

    def __init__(
        self,
        chords: list[tuple | None],
        key: str = "C",
        duration: str = "whole",
        staff_space: float = 0.3,
        gap_ss: float = 5.5,
        width: float = 12.6,
        center: tuple[float, float] = (0.0, 0.5),
        spacing_ss: float = 8.0,
        right_margin_ss: float = 2.5,
        color=INK,
        bounds: tuple[float, float] | None = (3.25, -2.45),
    ):
        super().__init__()
        self.key = key
        self.staff_space = ss = staff_space
        self.duration = duration
        self.chords = [tuple(c) if c is not None else (None,) * 4 for c in chords]
        alterations = key_alterations(key)
        n_signs = len(alterations)
        width_ss = width / ss
        cx, cy = center
        half = (gap_ss / 2 + 2) * ss
        self.staves = {}
        for name, dy in (("treble", half), ("bass", -half)):
            staff = Staff(width_ss=width_ss, staff_space=ss, color=color)
            staff.center()
            staff.shift(np.array([cx, cy + dy, 0.0]))
            self.staves[name] = staff
        treble, bass = self.staves["treble"], self.staves["bass"]

        # frame: staves, clefs, system line, brace, signatures
        top, bottom = treble.get_top()[1], bass.get_bottom()[1]
        left = treble.get_left()[0]
        line = Rectangle(width=0.03, height=top - bottom, fill_color=color, fill_opacity=1.0, stroke_width=0)
        line.move_to(np.array([left, (top + bottom) / 2, 0.0]))
        brace = SmuflGlyph("brace", staff_space=ss, color=color)
        brace.stretch_to_fit_height(top - bottom).set_width(0.26, stretch=True)
        brace.move_to(np.array([left - 0.2, (top + bottom) / 2, 0.0]))
        self.frame = VGroup(
            treble, bass, treble.clef("gClef", x_ss=0.8, color=color),
            bass.clef("fClef", x_ss=0.8, color=color), line, brace,
        )
        self.signature = VGroup()
        if n_signs:
            sign = "#" if next(iter(alterations.values())) > 0 else "-"
            glyph_name = "accidentalSharp" if sign == "#" else "accidentalFlat"
            for name, staff in self.staves.items():
                for k in range(n_signs):
                    glyph = SmuflGlyph(glyph_name, staff_space=ss, color=color)
                    staff.place(glyph, 3.6 + 1.1 * k, _SIGNATURE_STEPS[name][sign][k])
                    self.signature.add(glyph)
        self.frame.add(self.signature)
        self.add(self.frame)

        # chord x positions: the block of chords centred in the free width
        left_ss = 6.0 + 1.1 * n_signs
        free = width_ss - left_ss - right_margin_ss
        n = len(self.chords)
        spacing = min(spacing_ss, free / max(n - 1, 1)) if n > 1 else 0.0
        start = left_ss + (free - spacing * (n - 1)) / 2
        self.xs_ss = [start + i * spacing for i in range(n)]

        self.voices: list[list[VGroup | None]] = []
        for i, chord in enumerate(self.chords):
            self.voices.append(self._place_chord(chord, self.xs_ss[i], alterations, color))
            for mob in self.voices[-1]:
                if mob is not None:
                    self.add(mob)
        if bounds is not None:
            self.fit(*bounds)

    def fit(self, top: float, bottom: float, numeral_room: float = 0.75):
        """Centre the system between `top` and `bottom` (scene y), keeping
        `numeral_room` under the lowest note for numerals; shrink only if
        the notes' real range doesn't fit (ledger-line extremes)."""
        content_top = self.notes_top()
        content_bottom = self.notes_bottom() - numeral_room
        height = content_top - content_bottom
        available = top - bottom
        if height > available:
            factor = available / height
            self.scale(factor, about_point=np.array([self.get_center()[0], content_bottom, 0.0]))
            for staff in self.staves.values():
                staff.staff_space *= factor
            self.staff_space *= factor
            content_top = self.notes_top()
            content_bottom = self.notes_bottom() - numeral_room * factor
        middle = (content_top + content_bottom) / 2
        self.shift(np.array([0.0, (top + bottom) / 2 - middle, 0.0]))
        return self

    # -- building ------------------------------------------------------------
    def _place_chord(self, chord, x_ss: float, alterations: dict, color) -> list[VGroup | None]:
        ss = self.staff_space
        head_w = 1.7 if self.duration == "whole" else 1.2
        placed: list[VGroup | None] = [None] * 4
        info = {}
        for v, pitch in enumerate(chord):
            if pitch is None:
                continue
            staff_name = _STAFF_OF[VOICES[v]]
            info[v] = (staff_name, diatonic_steps_from(pitch, STAFF_REFERENCE[staff_name]), pitch)
        for staff_name in ("treble", "bass"):
            staff = self.staves[staff_name]
            members = sorted((v for v in info if info[v][0] == staff_name), key=lambda v: info[v][1])
            accidentals = []
            previous_step, shifted = None, False
            for v in members:
                _, step, pitch = info[v]
                dx = 0.0
                close = previous_step is not None and step - previous_step <= 1
                if close and not shifted:  # second or unison: step aside
                    dx, shifted = head_w * 0.95, True
                else:
                    shifted = False
                previous_step = step
                head = Notehead(self.duration, staff_space=ss, color=color)
                staff.place(head, x_ss + dx, step)
                group = VGroup(head, staff.ledger_lines(x_ss + dx, step, head_width_ss=head_w * 0.8, color=color))
                if self.duration != "whole":
                    group.add(stem_for(head, "up" if _STEM_UP[VOICES[v]] else "down", color=color))
                letter, alter = _parse(pitch)
                if alter != alterations.get(letter, 0):
                    accidentals.append((step, alter, group))
                placed[v] = group
            # accidentals: highest nearest the notes, a new column only on collision
            columns: list[list[int]] = []
            for step, alter, group in sorted(accidentals, key=lambda a: -a[0]):
                column = 0
                while column < len(columns) and any(abs(step - s) < 6 for s in columns[column]):
                    column += 1
                if column == len(columns):
                    columns.append([])
                columns[column].append(step)
                glyph = SmuflGlyph(_ACCIDENTAL[alter], staff_space=ss, color=color)
                staff.place(glyph, x_ss - 1.5 - 1.25 * column, step)
                group.add(glyph)
        return placed

    # -- addressing ------------------------------------------------------------
    def voice(self, i: int, voice) -> VGroup:
        return self.voices[i][_voice_index(voice)]

    def chord(self, i: int) -> VGroup:
        return VGroup(*(m for m in self.voices[i] if m is not None))

    def head(self, i: int, voice) -> np.ndarray:
        """Centre of a voice's notehead."""
        return self.voice(i, voice)[0].get_center()

    def x(self, i: int) -> float:
        return self.staves["treble"].point_for(self.xs_ss[i], 0)[0]

    def notes_bottom(self) -> float:
        return min([self.staves["bass"].get_bottom()[1]] + [m.get_bottom()[1] for row in self.voices for m in row if m is not None])

    def notes_top(self) -> float:
        return max([self.staves["treble"].get_top()[1]] + [m.get_top()[1] for row in self.voices for m in row if m is not None])

    # -- annotations -----------------------------------------------------------
    def numeral(self, i: int, text: str, size: float = 42, color=INK, buff: float = 0.3,
                figures: str | None = None) -> VGroup:
        """A label (roman numeral) under the system at chord i — every
        numeral of a system shares one baseline. `figures` adds the book's
        stacked inversion figures to its right: numeral(i, "V", figures="6 5")
        draws V with 6 over 5 (V⁶₅)."""
        mob = _numeral_mob(text, figures, size, color)
        mob.move_to(np.array([self.x(i), self.notes_bottom() - buff - 0.2, 0.0]))
        return mob

    def numerals(self, texts: list[str | None], **kwargs) -> VGroup:
        """Numerals for several chords; an entry may be (numeral, figures),
        e.g. ["I", ("V", "6 5"), "I"]."""
        group = VGroup()
        for i, t in enumerate(texts):
            if not t:
                continue
            label, figs = (t, None) if isinstance(t, str) else t
            group.add(self.numeral(i, label, figures=figs, **kwargs))
        return group

    def above(self, i: int, text: str, size: float = 34, color=INK, buff: float = 0.35) -> Text:
        mob = _text(text, size, color)
        # never into the title-tag band (y > 3.45), whatever the notes do
        y = min(self.notes_top() + buff + 0.15, 3.3 - mob.get_height() / 2)
        mob.move_to(np.array([self.x(i), y, 0.0]))
        return mob

    def beside(self, i: int, voice, text: str, size: float = 30, color=HIGHLIGHT, side: float = 1.0) -> Text:
        """A short label right next to one voice's notehead (inner voices
        too — `above` sits over the whole system)."""
        mob = _text(text, size, color, weight="BOLD")
        head = self.voice(i, voice)[0]
        edge = head.get_right() if side > 0 else head.get_left()
        mob.move_to(edge + np.array([side * (0.2 + mob.get_width() / 2), 0.0, 0.0]))
        return mob

    def figures(self, i: int, text: str, size: float = 34, color=INK) -> VGroup:
        """Figured-bass digits stacked under chord i's bass note ('6 4',
        '7', '6 5'); numerals go below them (pass a bigger `buff`)."""
        digits = VGroup(*(_text(t, size, color, weight="BOLD") for t in text.split()))
        digits.arrange(DOWN, buff=0.06)
        top = min(self.staves["bass"].get_bottom()[1], self.voice(i, "bass").get_bottom()[1]) - 0.12
        digits.move_to(np.array([self.x(i), top - digits.get_height() / 2, 0.0]))
        return digits

    def analysis(self, rows: list[tuple[str, list[str | None]]], size: float = 38,
                 colors=None, gap: float = 0.55) -> VGroup:
        """Several rows of numerals under the system — a modulation's
        two-key analysis: [("C:", ["I", "vi", None]), ("G:", [None, "ii", "V"])].
        Each row's key label sits left of its first numeral; rows stack
        downward from the usual numeral baseline."""
        group = VGroup()
        base = self.notes_bottom() - 0.5
        for r, (key_label, labels) in enumerate(rows):
            color = (colors or [INK, BLUE_ANALYSIS])[r % len(colors or [INK, BLUE_ANALYSIS])]
            y = base - r * gap
            row = VGroup()
            for i, label in enumerate(labels):
                if label:
                    text, figs = (label, None) if isinstance(label, str) else label
                    row.add(_numeral_mob(text, figs, size, color).move_to(np.array([self.x(i), y, 0.0])))
            if len(row):
                first = next(i for i, label in enumerate(labels) if label)
                key = _text(key_label, size * 0.8, color)
                key.move_to(np.array([self.x(first) - 0.75 - key.get_width() / 2, y, 0.0]))
                row.add(key)
            group.add(row)
        return group

    def pivot_box(self, i: int, analysis: VGroup, color=HIGHLIGHT) -> Rectangle:
        """A box around chord i's numerals in every row of an analysis —
        the pivot chord, read in both keys."""
        from manimlib import RoundedRectangle

        x = self.x(i)
        members = [m for row in analysis for m in row if abs(m.get_center()[0] - x) < 0.3]
        top = max(m.get_top()[1] for m in members)
        bottom = min(m.get_bottom()[1] for m in members)
        width = max(m.get_width() for m in members) + 0.35
        box = RoundedRectangle(width=width, height=top - bottom + 0.25, corner_radius=0.1,
                               stroke_color=color, stroke_width=4)
        return box.move_to(np.array([x, (top + bottom) / 2, 0.0]))

    def connect(self, i: int, j: int, voice, color=HIGHLIGHT, width: float = 5) -> Line:
        """A voice-leading line from chord i's voice to chord j's."""
        a, b = self.head(i, voice), self.head(j, voice)
        return Line(a + RIGHT * 0.22, b + LEFT * 0.22).set_stroke(color, width=width)

    def arrow(self, i: int, j: int, voice, color=HIGHLIGHT) -> Arrow:
        """A motion arrow from chord i's voice to chord j's (fill-coloured —
        manimgl arrows ignore stroke colour)."""
        a, b = self.head(i, voice), self.head(j, voice)
        target = self.voice(j, voice)
        # stop before the target's accidental, if it has one
        end_buff = 0.25 + (target.get_width() - target[0].get_width() if len(target) > 2 else 0.0)
        return Arrow(a, b - (b - a) / max(np.linalg.norm(b - a), 1e-6) * (end_buff - 0.25),
                     buff=0.25, fill_color=color, thickness=4)

    def interval(self, i: int, low, high, text: str | None = None, color=HIGHLIGHT, side: float = 1.0) -> VGroup:
        """A bracket joining two voices of chord i (to name the interval
        between them), on the right (side=1) or left (side=-1)."""
        a, b = self.head(i, low), self.head(i, high)
        x = a[0] + side * (0.55 if self.duration == "whole" else 0.45)
        bracket = VGroup(
            Line(np.array([x, a[1], 0]), np.array([x, b[1], 0])),
            Line(np.array([x - side * 0.12, a[1], 0]), np.array([x, a[1], 0])),
            Line(np.array([x - side * 0.12, b[1], 0]), np.array([x, b[1], 0])),
        ).set_stroke(color, width=4)
        if text:
            label = _text(text, 30, color, weight="BOLD")
            label.next_to(bracket, RIGHT if side > 0 else LEFT, buff=0.12)
            bracket.add(label)
        return bracket

    def note_between(self, i: int, voice, pitch: str, frac: float = 0.5, color=HIGHLIGHT,
                     duration: str = "quarter") -> VGroup:
        """An extra note in one voice between chord i and chord i+1 (a
        passing, auxiliary or anticipating tone): a smaller black head on the
        voice's staff at `frac` of the way, with ledger lines and an
        accidental if the key signature doesn't cover it."""
        v = _voice_index(voice)
        staff_name = _STAFF_OF[VOICES[v]]
        staff = self.staves[staff_name]
        x_next = self.xs_ss[i + 1] if i + 1 < len(self.xs_ss) else self.xs_ss[i] + 6.0
        x_ss = self.xs_ss[i] + frac * (x_next - self.xs_ss[i])
        step = diatonic_steps_from(pitch, STAFF_REFERENCE[staff_name])
        head = Notehead(duration, staff_space=self.staff_space, color=color)
        staff.place(head, x_ss, step)
        group = VGroup(head, staff.ledger_lines(x_ss, step, head_width_ss=1.0, color=color))
        letter, alter = _parse(pitch)
        if alter != key_alterations(self.key).get(letter, 0):
            sign = SmuflGlyph(_ACCIDENTAL[alter], staff_space=self.staff_space, color=color)
            staff.place(sign, x_ss - 1.4, step)
            group.add(sign)
        return group

    def tie(self, i: int, voice, color=INK, j: int | None = None):
        """A tie (or a held-note arc) from a voice of chord i to the same
        voice of chord j (default i+1): suspensions and held common tones."""
        from manimlib import ArcBetweenPoints

        j = i + 1 if j is None else j
        a, b = self.head(i, voice), self.head(j, voice)
        below = _STEM_UP[VOICES[_voice_index(voice)]] is False
        offset = DOWN * 0.18 if below else UP * 0.18
        return ArcBetweenPoints(a + RIGHT * 0.2 + offset, b + LEFT * 0.2 + offset,
                                angle=(1 if below else -1) * np.pi / 5).set_stroke(color, width=4)

    def light(self, i: int, color=HIGHLIGHT, voices=None):
        for v in (voices if voices is not None else range(4)):
            mob = self.voices[i][_voice_index(v)]
            if mob is not None:
                mob.set_color(color)

    def restore(self, i: int, color=INK):
        self.light(i, color)

    def pitches(self, i: int) -> list[str]:
        return [p for p in self.chords[i] if p is not None]


def _colors(staff: ChordStaff, i: int) -> list:
    # the notehead's FILL: a group's get_color() reports its stroke, which
    # is the pale default — restoring that turned played chords grey
    return [m[0].get_fill_color() if m is not None else None for m in staff.voices[i]]


def _repaint(staff: ChordStaff, i: int, colors) -> None:
    for mob, color in zip(staff.voices[i], colors):
        if mob is not None and color is not None:
            mob.set_color(color)


def play_chords(scene, staff: ChordStaff, order=None, seconds: float = 1.2, last: float = 2.0,
                color=HIGHLIGHT, keep: bool = False, voices=None):
    """Sound the staff's chords back to back (or in `order`), each lit while
    it sounds; afterwards each voice gets its own colour back (a green held
    tone stays green). `voices` sounds and lights only those voices (e.g.
    ("bass", "soprano") for the outer parts); `keep` leaves the light on."""
    from theoria.audio import add_events_sound

    chosen = None if voices is None else {_voice_index(v) for v in voices}
    order = list(order if order is not None else range(len(staff.chords)))
    durations = [seconds] * (len(order) - 1) + [last]
    events, t = [], 0.0
    for i, d in zip(order, durations):
        pitches = [p for v, p in enumerate(staff.chords[i]) if p is not None and (chosen is None or v in chosen)]
        events.append((t, tuple(pitches), d * 0.97))
        t += d
    add_events_sound(scene, events)
    for i, d in zip(order, durations):
        before = _colors(staff, i)
        staff.light(i, color, voices=None if chosen is None else sorted(chosen))
        scene.wait(d)
        if not keep:
            _repaint(staff, i, before)


def play_voice(scene, staff: ChordStaff, voice, order=None, seconds: float = 0.8, color=HIGHLIGHT):
    """Sound one voice as a melody across the chords, each note lit."""
    from theoria.audio import add_events_sound

    v = _voice_index(voice)
    order = list(order if order is not None else range(len(staff.chords)))
    notes = [(i, staff.chords[i][v]) for i in order if staff.chords[i][v] is not None]
    add_events_sound(scene, [(k * seconds, (p,), seconds * 0.95) for k, (_, p) in enumerate(notes)])
    for i, _ in notes:
        before = staff.voice(i, v)[0].get_fill_color()
        staff.voice(i, v).set_color(color)
        scene.wait(seconds)
        staff.voice(i, v).set_color(before)
