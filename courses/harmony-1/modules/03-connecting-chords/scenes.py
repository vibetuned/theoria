"""Module 03, lesson: the harmonic band and the law of the shortest way.

Render:
    PYGLET_SHADOW_WINDOW=0 uv run manimgl courses/harmony-1/modules/03-connecting-chords/scenes.py HarmonicBand -w -l
"""

from manimlib import (
    BLUE_C,
    DOWN,
    UP,
    YELLOW,
    Arrow,
    FadeIn,
    Scene,
    Text,
    VGroup,
    Write,
)

from theoria.core.pitches import diatonic_steps_from
from theoria.notation.glyphs import Notehead
from theoria.notation.staff import Staff

I_CHORD = ("C4", "E4", "G4")
IV_CHORD = ("C4", "F4", "A4")
X_I, X_IV = 8.0, 20.0


class HarmonicBand(Scene):
    def construct(self):
        # {[1]} Checkpoint: title
        title = Text("The harmonic band", font_size=40).to_edge(UP)
        self.play(Write(title))

        # {[2]} Checkpoint: staff with the I and IV triads
        staff = Staff(width_ss=30, staff_space=0.32)
        staff.center()
        staff.shift(DOWN * 0.4)
        self.play(Write(staff.lines))
        clef = staff.clef("gClef")
        self.play(Write(clef))

        chords = {}
        for x, pitches, label_text in (
            (X_I, I_CHORD, "I"),
            (X_IV, IV_CHORD, "IV"),
        ):
            heads = {}
            ledgers = VGroup()
            for pitch in pitches:
                step = diatonic_steps_from(pitch)
                ledgers.add(staff.ledger_lines(x, step))
                head = Notehead("half", staff_space=staff.staff_space)
                staff.place(head, x, step)
                heads[pitch] = head
            label = Text(label_text, font_size=28)
            label.move_to(staff.point_for(x + 0.6, -6))
            chords[label_text] = heads
            self.play(
                FadeIn(VGroup(ledgers, *heads.values()), lag_ratio=0.2, scale=0.8),
                FadeIn(label),
                run_time=0.9,
            )
        self.wait(0.5)

        # {[3]} Checkpoint: highlight the shared tone C — the harmonic band
        band_label = Text("the shared tone stays", font_size=28, color=YELLOW)
        band_label.next_to(staff.lines, DOWN, buff=1.7)
        self.play(
            chords["I"]["C4"].animate.set_color(YELLOW),
            chords["IV"]["C4"].animate.set_color(YELLOW),
            FadeIn(band_label),
        )
        band_line = Arrow(
            chords["I"]["C4"].get_center(),
            chords["IV"]["C4"].get_center(),
            buff=0.25,
            stroke_color=YELLOW,
        )
        self.play(FadeIn(band_line))
        self.wait(0.5)

        # {[4]} Checkpoint: the other voices take the shortest way
        step_label = Text("the others step: E to F, G to A", font_size=28, color=BLUE_C)
        step_label.next_to(band_label, DOWN, buff=0.3)
        arrows = VGroup(
            *(
                Arrow(
                    chords["I"][src].get_center(),
                    chords["IV"][dst].get_center(),
                    buff=0.25,
                    stroke_color=BLUE_C,
                )
                for src, dst in (("E4", "F4"), ("G4", "A4"))
            )
        )
        self.play(
            chords["I"]["E4"].animate.set_color(BLUE_C),
            chords["IV"]["F4"].animate.set_color(BLUE_C),
            chords["I"]["G4"].animate.set_color(BLUE_C),
            chords["IV"]["A4"].animate.set_color(BLUE_C),
            FadeIn(arrows, lag_ratio=0.3),
            FadeIn(step_label),
        )
        self.wait(1.5)
