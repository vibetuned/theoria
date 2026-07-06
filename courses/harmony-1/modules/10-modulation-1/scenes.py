"""Module 10 lessons: the circle of fifths and the first modulations.

Render:
    PYGLET_SHADOW_WINDOW=0 uv run manimgl courses/harmony-1/modules/10-modulation-1/scenes.py TheCircleOfFifths -w -l
"""

import numpy as np
from manimlib import (
    BLUE_C,
    DOWN,
    GREY_B,
    ORANGE,
    PI,
    TAU,
    UP,
    WHITE,
    YELLOW,
    Arrow,
    FadeIn,
    FadeOut,
    Scene,
    Text,
    VGroup,
    Write,
)

from theoria.audio import add_chord_sequence_sound, add_pitches_sound, add_sequence_sound
from theoria.notation.staff import grand_staff_for, place_satb

MAJORS = ("C", "G", "D", "A", "E", "B", "F#", "Db", "Ab", "Eb", "Bb", "F")
MINORS = ("a", "e", "b", "f#", "c#", "g#", "eb", "bb", "f", "c", "g", "d")


def _ring(names, radius, font_size, center=np.array([0.0, -0.15, 0.0])):
    ring = VGroup()
    for i, name in enumerate(names):
        angle = PI / 2 - i * TAU / 12
        position = center + radius * np.array([np.cos(angle), np.sin(angle), 0.0])
        label = Text(name, font_size=font_size)
        label.move_to(position)
        ring.add(label)
    return ring


class TheCircleOfFifths(Scene):
    def construct(self):
        # {[1]} Checkpoint: title
        title = Text("The circle of fifths", font_size=40).to_edge(UP)
        self.play(Write(title))

        # {[2]} Checkpoint: the majors close into a circle
        majors = _ring(MAJORS, 2.65, 32)
        add_sequence_sound(self, ["C3", "G3", "D4", "A4"], note_duration=0.5)
        self.play(FadeIn(majors, lag_ratio=0.08), run_time=3.0)
        sharps_caption = Text(
            "clockwise: one sharp more — counter-clockwise: one flat more",
            font_size=24,
        )
        sharps_caption.to_edge(DOWN, buff=0.4)
        add_sequence_sound(self, ["C4", "F3", "B-2"], note_duration=0.5)
        self.play(FadeIn(sharps_caption))
        self.wait(1.2)

        # {[3]} Checkpoint: the relative minors live inside
        minors = _ring(MINORS, 1.8, 24)
        minors.set_color(GREY_B)
        self.play(FadeIn(minors, lag_ratio=0.08), run_time=2.0)
        self.play(FadeOut(sharps_caption))
        relative_caption = Text(
            "inside each major: its relative minor — same signature",
            font_size=24,
        )
        relative_caption.to_edge(DOWN, buff=0.4)
        self.play(FadeIn(relative_caption))
        self.wait(1.2)

        # {[4]} Checkpoint: the first journeys — one step each way
        self.play(FadeOut(relative_caption))
        c_major = majors[0]
        g_major = majors[1]
        f_major = majors[11]
        a_minor = minors[0]
        arrows = VGroup(
            Arrow(c_major.get_center(), g_major.get_center(), buff=0.35, stroke_color=BLUE_C),
            Arrow(c_major.get_center(), f_major.get_center(), buff=0.35, stroke_color=ORANGE),
            Arrow(c_major.get_center(), a_minor.get_center(), buff=0.3, stroke_color=YELLOW),
        )
        journeys = Text(
            "our first journeys: up to G, down to F, inward to a",
            font_size=24,
        )
        journeys.to_edge(DOWN, buff=0.4)
        self.play(
            c_major.animate.set_color(WHITE).scale(1.3),
            g_major.animate.set_color(BLUE_C),
            f_major.animate.set_color(ORANGE),
            a_minor.animate.set_color(YELLOW),
            FadeIn(arrows, lag_ratio=0.3),
            FadeIn(journeys),
        )
        self.wait(2.0)


def _grand(scene, n_slots):
    staves, xs = grand_staff_for(n_slots)
    scene.play(Write(staves["treble"].lines), Write(staves["bass"].lines))
    scene.play(
        Write(staves["treble"].clef("gClef")), Write(staves["bass"].clef("fClef"))
    )
    return staves, xs


def _chord(scene, staves, pitches, x, label_text, duration=1.1, label_size=22):
    heads, extras = place_satb(staves, pitches, x)
    label = Text(label_text, font_size=label_size)
    label.move_to(staves["bass"].point_for(x + 0.7, -6))
    add_pitches_sound(scene, list(pitches), duration=duration)
    scene.play(
        FadeIn(VGroup(extras, *heads.values()), lag_ratio=0.15, scale=0.8),
        FadeIn(label),
        run_time=0.8,
    )
    return heads


# realize_modulation([("C", [1, 6]), ("G", [5, 1, 4, (1,"6/4"), 5, 1])]) — verified
TO_G = (
    ("I", ("C3", "E4", "G4", "C5")),
    ("vi = ii", ("A2", "E4", "A4", "C5")),
    ("G: V", ("D3", "F#4", "A4", "D5")),
    ("I", ("G3", "G4", "B4", "D5")),
    ("IV", ("C3", "G4", "C5", "E5")),
    ("I6/4", ("D3", "G4", "B4", "D5")),
    ("V", ("D3", "F#4", "A4", "D5")),
    ("I", ("G3", "G4", "B4", "D5")),
)


class ThreePhases(Scene):
    def construct(self):
        # {[1]} Checkpoint: title
        title = Text("The road to a new key: C to G", font_size=40).to_edge(UP)
        self.play(Write(title))
        staves, xs = _grand(self, len(TO_G))

        # {[2]} Checkpoint: neutral ground — one chord, two names
        chords = {}
        for (label_text, pitches), x in zip(TO_G[:2], xs[:2]):
            chords[x] = _chord(self, staves, pitches, x, label_text)
        neutral_caption = Text(
            "neutral ground: vi of C is already ii of G — the door",
            font_size=25,
            color=YELLOW,
        )
        neutral_caption.next_to(staves["bass"].lines, DOWN, buff=1.2)
        self.play(FadeIn(neutral_caption))
        self.wait(1.3)

        # {[3]} Checkpoint: the means — the first foreign tone
        self.play(FadeOut(neutral_caption))
        chords[xs[2]] = _chord(self, staves, TO_G[2][1], xs[2], TO_G[2][0], duration=1.4)
        means_caption = Text(
            "the means: F sharp — and we are elsewhere", font_size=25, color=ORANGE
        )
        means_caption.next_to(staves["bass"].lines, DOWN, buff=1.2)
        self.play(
            chords[xs[2]]["F#4"].animate.set_color(ORANGE),
            FadeIn(means_caption),
        )
        self.wait(1.3)

        # {[4]} Checkpoint: the cadence settles the new key
        self.play(FadeOut(means_caption))
        for (label_text, pitches), x in zip(TO_G[3:], xs[3:]):
            chords[x] = _chord(self, staves, pitches, x, label_text, duration=0.9)
        cadence_caption = Text(
            "the cadence: G is not visited — it is settled", font_size=25, color=BLUE_C
        )
        cadence_caption.next_to(staves["bass"].lines, DOWN, buff=1.2)
        self.play(FadeIn(cadence_caption))
        self.wait(1.2)

        # {[5]} Checkpoint: the whole journey heard
        self.play(FadeOut(cadence_caption))
        closing = Text("neutral ground — the foreign tone — the close", font_size=27)
        closing.next_to(staves["bass"].lines, DOWN, buff=1.2)
        add_chord_sequence_sound(self, [list(p) for _, p in TO_G], chord_duration=1.0)
        self.play(FadeIn(closing))
        self.wait(7.5)


# realize_modulation([("C", [1, 6]), ("F", [(7,"6"), 1, 4, 5, 1])]) — verified
TO_F = (
    ("I", ("C3", "E4", "G4", "C5")),
    ("vi = iii", ("A2", "E4", "A4", "C5")),
    ("F: vii°6", ("G2", "E4", "B-4", "G5")),
    ("I", ("F3", "A3", "F4", "C5")),
    ("IV", ("B-2", "B-3", "F4", "D5")),
    ("V", ("C3", "G3", "E4", "C5")),
    ("I", ("F3", "A3", "F4", "C5")),
)


class FlatSide(Scene):
    def construct(self):
        # {[1]} Checkpoint: title
        title = Text("Downward: C to F", font_size=40).to_edge(UP)
        self.play(Write(title))
        staves, xs = _grand(self, len(TO_F))

        # {[2]} Checkpoint: neutral ground
        chords = {}
        for (label_text, pitches), x in zip(TO_F[:2], xs[:2]):
            chords[x] = _chord(self, staves, pitches, x, label_text)

        # {[3]} Checkpoint: the dominant of F would announce nothing — B flat does
        chords[xs[2]] = _chord(self, staves, TO_F[2][1], xs[2], TO_F[2][0], duration=1.4)
        means_caption = Text(
            "the dominant of F is native to C — B flat is the announcement",
            font_size=24,
            color=ORANGE,
        )
        means_caption.next_to(staves["bass"].lines, DOWN, buff=1.2)
        self.play(
            chords[xs[2]]["B-4"].animate.set_color(ORANGE),
            FadeIn(means_caption),
        )
        self.wait(1.4)

        # {[4]} Checkpoint: the cadence settles F
        self.play(FadeOut(means_caption))
        for (label_text, pitches), x in zip(TO_F[3:], xs[3:]):
            chords[x] = _chord(self, staves, pitches, x, label_text, duration=0.9)
        closing = Text("one flat, three phases — and F is home", font_size=26)
        closing.next_to(staves["bass"].lines, DOWN, buff=1.2)
        add_chord_sequence_sound(self, [list(p) for _, p in TO_F], chord_duration=1.0)
        self.play(FadeIn(closing))
        self.wait(6.5)


# realize_modulation([("C", [1, 6]), ("a", [5, 1, 4, 5, 1])]) — verified
TO_A = (
    ("I", ("C3", "E4", "G4", "C5")),
    ("vi = i", ("A2", "E4", "A4", "C5")),
    ("a: V", ("E2", "E4", "G#4", "B4")),
    ("i", ("A2", "E4", "A4", "C5")),
    ("iv", ("D3", "D4", "A4", "F5")),
    ("V", ("E3", "B3", "G#4", "E5")),
    ("i", ("A3", "C4", "A4", "E5")),
)


class RelativeKeys(Scene):
    def construct(self):
        # {[1]} Checkpoint: title
        title = Text("The relative: C to A minor", font_size=40).to_edge(UP)
        self.play(Write(title))
        staves, xs = _grand(self, len(TO_A))

        # {[2]} Checkpoint: the same chord, at home in both keys
        chords = {}
        for (label_text, pitches), x in zip(TO_A[:2], xs[:2]):
            chords[x] = _chord(self, staves, pitches, x, label_text)
        door_caption = Text(
            "vi of C is i of A minor: the same chord, at home in both keys",
            font_size=24,
            color=YELLOW,
        )
        door_caption.next_to(staves["bass"].lines, DOWN, buff=1.2)
        self.play(FadeIn(door_caption))
        self.wait(1.3)

        # {[3]} Checkpoint: one foreign tone — the new leading tone
        self.play(FadeOut(door_caption))
        chords[xs[2]] = _chord(self, staves, TO_A[2][1], xs[2], TO_A[2][0], duration=1.4)
        means_caption = Text(
            "one foreign tone: G sharp, the new leading tone", font_size=25, color=ORANGE
        )
        means_caption.next_to(staves["bass"].lines, DOWN, buff=1.2)
        self.play(
            chords[xs[2]]["G#4"].animate.set_color(ORANGE),
            FadeIn(means_caption),
        )
        self.wait(1.3)

        # {[4]} Checkpoint: the cadence makes it true
        self.play(FadeOut(means_caption))
        for (label_text, pitches), x in zip(TO_A[3:], xs[3:]):
            chords[x] = _chord(self, staves, pitches, x, label_text, duration=0.9)
        closing = Text(
            "the same seven tones — now speaking minor", font_size=26
        )
        closing.next_to(staves["bass"].lines, DOWN, buff=1.2)
        add_chord_sequence_sound(self, [list(p) for _, p in TO_A], chord_duration=1.0)
        self.play(FadeIn(closing))
        self.wait(6.5)
