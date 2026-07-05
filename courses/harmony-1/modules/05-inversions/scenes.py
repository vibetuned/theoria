"""Module 05 lessons: the sixth chord and the six-four chord.

Render:
    PYGLET_SHADOW_WINDOW=0 uv run manimgl courses/harmony-1/modules/05-inversions/scenes.py TheSixthChord -w -l
"""

from manimlib import (
    BLUE_C,
    DOWN,
    UP,
    YELLOW,
    Arrow,
    FadeIn,
    FadeOut,
    Scene,
    Text,
    VGroup,
    Write,
)

from theoria.audio import add_chord_sequence_sound, add_pitches_sound
from theoria.notation.staff import grand_staff, place_satb


def _grand(scene):
    staves = grand_staff()
    scene.play(Write(staves["treble"].lines), Write(staves["bass"].lines))
    scene.play(
        Write(staves["treble"].clef("gClef")), Write(staves["bass"].clef("fClef"))
    )
    return staves


def _chord(scene, staves, pitches, x, label_text, sound=True, duration=1.2):
    heads, ledgers = place_satb(staves, pitches, x)
    label = Text(label_text, font_size=26)
    label.move_to(staves["bass"].point_for(x + 0.7, -6))
    if sound:
        add_pitches_sound(scene, list(pitches), duration=duration)
    scene.play(
        FadeIn(VGroup(ledgers, *heads.values()), lag_ratio=0.15, scale=0.8),
        FadeIn(label),
        run_time=0.9,
    )
    return heads


class TheSixthChord(Scene):
    def construct(self):
        # {[1]} Checkpoint: title
        title = Text("The sixth chord", font_size=40).to_edge(UP)
        self.play(Write(title))
        staves = _grand(self)

        # {[2]} Checkpoint: root position, then the third in the bass
        root_heads = _chord(self, staves, ("C3", "E4", "G4", "C5"), 6.0, "I")
        self.wait(0.5)
        six_heads = _chord(self, staves, ("E3", "C4", "G4", "C5"), 13.0, "I6")
        caption = Text(
            "same tones — the third in the bass: mark it 6", font_size=26
        )
        caption.next_to(staves["bass"].lines, DOWN, buff=1.2)
        self.play(
            root_heads["C3"].animate.set_color(YELLOW),
            six_heads["E3"].animate.set_color(YELLOW),
            FadeIn(caption),
        )
        self.wait(1.2)

        # {[3]} Checkpoint: side by side, same harmony
        add_chord_sequence_sound(
            self,
            [["C3", "E4", "G4", "C5"], ["E3", "C4", "G4", "C5"]],
            chord_duration=1.2,
        )
        self.wait(2.6)
        self.play(FadeOut(caption))

        # {[4]} Checkpoint: the bass walks — I, V6, I
        walk = (
            (("C3", "E4", "G4", "C5"), "I", 21.0),
            (("B2", "D4", "G4", "G5"), "V6", 27.0),
            (("C3", "C4", "E4", "G5"), "I", 33.0),
        )
        walk_heads = []
        for pitches, label_text, x in walk:
            walk_heads.append(_chord(self, staves, pitches, x, label_text, duration=1.0))
        bass_arrows = VGroup(
            *(
                Arrow(
                    walk_heads[i][walk[i][0][0]].get_center(),
                    walk_heads[i + 1][walk[i + 1][0][0]].get_center(),
                    buff=0.2,
                    stroke_color=BLUE_C,
                )
                for i in range(2)
            )
        )
        walk_caption = Text(
            "the bass slips to the leading tone and back", font_size=26, color=BLUE_C
        )
        walk_caption.next_to(staves["bass"].lines, DOWN, buff=1.2)
        self.play(FadeIn(bass_arrows, lag_ratio=0.3), FadeIn(walk_caption))
        add_chord_sequence_sound(
            self, [list(p) for p, _, _ in walk], chord_duration=1.0
        )
        self.wait(3.2)

        # {[5]} Checkpoint: closing rule
        self.play(FadeOut(walk_caption))
        closing = Text("never double the bass of a sixth chord", font_size=28)
        closing.next_to(staves["bass"].lines, DOWN, buff=1.2)
        self.play(FadeIn(closing))
        self.wait(1.5)


# realize_phrase([1, 4, (1, 2), 5, 1], "C") — verified against the rules
CADENCE = (
    ("I", ("C3", "E4", "G4", "C5")),
    ("IV", ("F3", "F4", "A4", "C5")),
    ("I6/4", ("G3", "E4", "G4", "C5")),
    ("V", ("G3", "D4", "G4", "B4")),
    ("I", ("C3", "E4", "G4", "C5")),
)
CADENCE_X = (6.0, 13.0, 20.0, 27.0, 33.0)


class SixFourCadence(Scene):
    def construct(self):
        # {[1]} Checkpoint: title
        title = Text("The six-four chord", font_size=40).to_edge(UP)
        self.play(Write(title))
        staves = _grand(self)

        # {[2]} Checkpoint: the fifth in the bass, doubled
        alone = _chord(self, staves, ("G3", "E4", "G4", "C5"), 20.0, "I6/4")
        caption = Text(
            "the fifth in the bass — unstable, so its bass is doubled",
            font_size=26,
            color=YELLOW,
        )
        caption.next_to(staves["bass"].lines, DOWN, buff=1.2)
        self.play(
            alone["G3"].animate.set_color(YELLOW),
            alone["G4"].animate.set_color(YELLOW),
            FadeIn(caption),
        )
        self.wait(1.5)
        self.play(FadeOut(VGroup(*alone.values())), FadeOut(caption))

        # {[3]} Checkpoint: the cadence, chord by chord
        chords = {}
        for (label_text, pitches), x in zip(CADENCE, CADENCE_X):
            chords[x] = _chord(self, staves, pitches, x, label_text, duration=1.0)
        self.wait(0.5)

        # {[4]} Checkpoint: the bass steps in and stands still
        bass_caption = Text(
            "the bass steps to G — and stays for V", font_size=26, color=YELLOW
        )
        bass_caption.next_to(staves["bass"].lines, DOWN, buff=1.2)
        step_arrow = Arrow(
            chords[13.0]["F3"].get_center(),
            chords[20.0]["G3"].get_center(),
            buff=0.2,
            stroke_color=YELLOW,
        )
        stay_arrow = Arrow(
            chords[20.0]["G3"].get_center(),
            chords[27.0]["G3"].get_center(),
            buff=0.2,
            stroke_color=YELLOW,
        )
        self.play(
            chords[20.0]["G3"].animate.set_color(YELLOW),
            chords[27.0]["G3"].animate.set_color(YELLOW),
            FadeIn(step_arrow),
            FadeIn(stay_arrow),
            FadeIn(bass_caption),
        )
        self.wait(1.2)

        # {[5]} Checkpoint: the upper voices settle into V
        self.play(FadeOut(bass_caption))
        settle_caption = Text(
            "over the standing bass: C falls to B, E falls to D", font_size=26, color=BLUE_C
        )
        settle_caption.next_to(staves["bass"].lines, DOWN, buff=1.2)
        settle_arrows = VGroup(
            Arrow(
                chords[20.0]["C5"].get_center(),
                chords[27.0]["B4"].get_center(),
                buff=0.2,
                stroke_color=BLUE_C,
            ),
            Arrow(
                chords[20.0]["E4"].get_center(),
                chords[27.0]["D4"].get_center(),
                buff=0.2,
                stroke_color=BLUE_C,
            ),
        )
        add_chord_sequence_sound(
            self,
            [list(CADENCE[2][1]), list(CADENCE[3][1])],
            chord_duration=1.2,
        )
        self.play(
            chords[27.0]["B4"].animate.set_color(BLUE_C),
            chords[27.0]["D4"].animate.set_color(BLUE_C),
            FadeIn(settle_arrows, lag_ratio=0.3),
            FadeIn(settle_caption),
        )
        self.wait(1.5)

        # {[6]} Checkpoint: the whole close
        self.play(FadeOut(settle_caption))
        closing = Text("the six-four announces the cadence", font_size=28)
        closing.next_to(staves["bass"].lines, DOWN, buff=1.2)
        add_chord_sequence_sound(
            self, [list(p) for _, p in CADENCE], chord_duration=1.0
        )
        self.play(FadeIn(closing))
        self.wait(4.5)
