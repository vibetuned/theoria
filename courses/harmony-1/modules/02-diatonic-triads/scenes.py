"""Module 02, lesson: the diatonic triads.

Render:
    PYGLET_SHADOW_WINDOW=0 uv run manimgl courses/harmony-1/modules/02-diatonic-triads/scenes.py DiatonicTriads -w -l
"""

from manimlib import BLUE_C, DOWN, UP, FadeIn, Scene, Text, VGroup, Write

from theoria.core.pitches import diatonic_steps_from
from theoria.notation.glyphs import NamedNotehead
from theoria.notation.staff import Staff

SCALE = ("C4", "D4", "E4", "F4", "G4", "A4", "B4")
DEGREE_LABELS = ("I", "II", "III", "IV", "V", "VI", "VII")
THIRDS = {"C": "E", "D": "F", "E": "G", "F": "A", "G": "B", "A": "C", "B": "D"}


LETTER_ORDER = "CDEFGAB"  # octave increments when the letter wraps past B


def _third_and_fifth(pitch: str) -> tuple[str, str]:
    letter, octave = pitch[0], int(pitch[-1])
    third = THIRDS[letter]
    fifth = THIRDS[third]
    third_octave = octave + (1 if LETTER_ORDER.index(third) < LETTER_ORDER.index(letter) else 0)
    fifth_octave = third_octave + (1 if LETTER_ORDER.index(fifth) < LETTER_ORDER.index(third) else 0)
    return f"{third}{third_octave}", f"{fifth}{fifth_octave}"


class DiatonicTriads(Scene):
    def construct(self):
        # {[1]} Checkpoint: title
        title = Text("The diatonic triads", font_size=40).to_edge(UP)
        self.play(Write(title))

        # {[2]} Checkpoint: the C major scale with named noteheads
        staff = Staff(width_ss=30, staff_space=0.3)
        staff.center()
        staff.shift(DOWN * 0.5)
        self.play(Write(staff.lines))
        clef = staff.clef("gClef")
        self.play(Write(clef))

        scale_heads = []
        for i, pitch in enumerate(SCALE):
            step = diatonic_steps_from(pitch)
            scale_heads.append(staff.ledger_lines(5.0 + i * 3.4, step))
            head = NamedNotehead(pitch[0], staff_space=staff.staff_space)
            staff.place(head, 5.0 + i * 3.4, step)
            scale_heads.append(head)
        self.play(
            FadeIn(VGroup(*scale_heads), lag_ratio=0.15, scale=0.8), run_time=2.0
        )
        self.wait(0.5)

        # {[3]} Checkpoint: stack third and fifth on the first degree
        first_third, first_fifth = _third_and_fifth(SCALE[0])
        demo = VGroup(
            *(
                NamedNotehead(p[0], staff_space=staff.staff_space, color=BLUE_C)
                for p in (first_third, first_fifth)
            )
        )
        for head, pitch in zip(demo, (first_third, first_fifth)):
            staff.place(head, 5.0, diatonic_steps_from(pitch))
        self.play(FadeIn(demo, lag_ratio=0.4, scale=0.8))
        self.wait(0.5)

        # {[4]} Checkpoint: complete all seven triads with degree labels
        rest = []
        labels = []
        for i, pitch in enumerate(SCALE):
            third, fifth = _third_and_fifth(pitch)
            if i > 0:
                for upper in (third, fifth):
                    head = NamedNotehead(
                        upper[0], staff_space=staff.staff_space, color=BLUE_C
                    )
                    staff.place(head, 5.0 + i * 3.4, diatonic_steps_from(upper))
                    rest.append(head)
            label = Text(DEGREE_LABELS[i], font_size=26)
            label.move_to(staff.point_for(5.6 + i * 3.4, -6))
            labels.append(label)
        self.play(FadeIn(VGroup(*rest), lag_ratio=0.08, scale=0.8), run_time=2.0)
        self.play(FadeIn(VGroup(*labels), lag_ratio=0.15))
        self.wait(1.5)
