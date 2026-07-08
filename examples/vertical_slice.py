"""M0 vertical slice: exercises every pipeline joint in one scene.

Tier 1 (glyph build-up) → Tier 2 (Verovio engraving) → audio (FluidSynth)
with timemap-synchronized highlighting.

Render:
    PYGLET_SHADOW_WINDOW=0 uv run manimgl examples/vertical_slice.py VerticalSlice -w -l
"""

from manimlib import DOWN, LEFT, RIGHT, UP, FadeIn, Scene, Text, Write

from theoria.audio import progression_to_wav
from theoria.core import FourPartChord, Progression
from theoria.core.pitches import diatonic_steps_from
from theoria.notation.glyphs import Notehead, stem_for
from theoria.notation.score import EngravedScore
from theoria.notation.staff import Staff
from theoria.paths import MEDIA_DIR
from theoria.theme import HIGHLIGHT, INK

PROGRESSION = Progression(
    key="C",
    chords=(
        FourPartChord("E5", "G4", "C4", "C3", roman="I"),
        FourPartChord("F5", "A4", "C4", "F3", roman="IV"),
        FourPartChord("D5", "G4", "B3", "G3", roman="V"),
        FourPartChord("E5", "G4", "C4", "C3", roman="I"),
    ),
)

TRIAD = (("C5", "root"), ("E5", "third"), ("G5", "fifth"))


class VerticalSlice(Scene):
    def construct(self):
        self.embed()
        # {[1]} Checkpoint: title
        title = Text("The C major triad", font_size=40).to_edge(UP)
        self.play(Write(title))

        # {[2]} Checkpoint: build the triad glyph by glyph on a staff
        staff = Staff(width_ss=20)
        staff.shift(UP * 0.8 + LEFT * 4.5)
        self.play(Write(staff.lines))
        clef = staff.clef("gClef")
        self.play(Write(clef))

        noteheads = []
        for pitch, label_text in TRIAD:
            notehead = Notehead("quarter")
            staff.place(notehead, 8.0, diatonic_steps_from(pitch))
            label = Text(label_text, font_size=28, color=INK)
            label.move_to(notehead.get_center() + RIGHT * 1.8)
            self.play(FadeIn(notehead, scale=0.7), FadeIn(label), run_time=0.6)
            noteheads.append(notehead)
        self.play(FadeIn(stem_for(noteheads[0], "up")), run_time=0.4)
        self.wait(0.5)

        # {[3]} Checkpoint: the same triad living in an engraved I-IV-V-I progression
        score = EngravedScore(PROGRESSION.to_musicxml())
        score.set_width(8.0)
        # note: fragments keep raw SVG coordinates (far off-screen); move_to
        # recenters the whole group — to_edge alone would not fix x.
        score.move_to(DOWN * 1.8)
        self.play(FadeIn(score))
        self.wait(0.5)

        # {[4]} Checkpoint: audio with timemap-synchronized highlighting
        wav = progression_to_wav(PROGRESSION, MEDIA_DIR / "audio" / "slice.wav")
        self.add_sound(str(wav))
        elapsed = 0.0
        previous_ids: list[str] = []
        for onset, note_ids in score.onset_note_ids():
            if onset > elapsed:
                self.wait(onset - elapsed)
                elapsed = onset
            for note_id in previous_ids:
                score.note(note_id).set_color(INK)
            for note_id in note_ids:
                score.note(note_id).set_color(HIGHLIGHT)
            previous_ids = note_ids
        self.wait(1.5)
        for note_id in previous_ids:
            score.note(note_id).set_color(INK)
        self.wait(1.0)
