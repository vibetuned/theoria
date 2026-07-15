"""elementary-2 module 07 (Kitson Part II ch. VII): the dominant ninth."""

import importlib.util

from music21 import pitch as m21_pitch

from theoria.core import FourPartChord
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson2 import _dominant_ninth_voicings
from theoria.paths import COURSES_DIR
from theoria.rules import Severity, kitson2

MODULE_07 = COURSES_DIR / "elementary-2" / "modules" / "07-dominant-ninth"

V9 = FourPartChord("A4", "B3", "F3", "G2", roman="V9")
I_AFTER = FourPartChord("G4", "C4", "E3", "C3", roman="I")


def test_ninth_voicings_omit_the_fifth():
    for chord in _dominant_ninth_voicings("C")[:8]:
        names = {m21_pitch.Pitch(p).name for p in chord.pitches()}
        assert names == {"G", "B", "F", "A"}
    for chord in _dominant_ninth_voicings("a")[:8]:
        names = {m21_pitch.Pitch(p).name for p in chord.pitches()}
        assert names == {"E", "G#", "D", "F"}  # the minor ninth, diatonic


def test_ninth_rules():
    assert kitson2.check_ninth(V9, I_AFTER, "C") == []
    # the fifth sneaks in: flagged
    with_fifth = FourPartChord("A4", "D4", "B3", "G2", roman="V9")
    after = FourPartChord("G4", "E4", "C4", "C3", roman="I")
    assert any(
        v.rule_id == "KIT2-9-FIVE" for v in kitson2.check_ninth(with_fifth, after, "C")
    )
    # the major ninth below the third: flagged
    low_ninth = FourPartChord("B4", "F4", "A3", "G2", roman="V9")
    after2 = FourPartChord("C5", "E4", "G3", "C3", roman="I")
    assert any(
        v.rule_id == "KIT2-9-ABOVE"
        for v in kitson2.check_ninth(low_ninth, after2, "C")
    )
    # the ninth held instead of falling: flagged
    stuck = FourPartChord("A4", "C4", "E3", "C3", roman="vi")
    assert any(
        v.rule_id == "KIT2-9-RES" for v in kitson2.check_ninth(V9, stuck, "C")
    )


def test_ninth_cells_cover_the_three_ways():
    ex = GENERATORS["ninth-cells"](key="C", items=3, seed=1)
    assert sorted(p[0] for p in ex.params["plans"]) == [
        "appoggiatura",
        "suspended",
        "true ninth",
    ]
    again = GENERATORS["ninth-cells"](key="C", items=3, seed=1)
    assert again.answer_musicxml == ex.answer_musicxml


def test_enharmonic_targets_fall_by_minor_thirds():
    ex = GENERATORS["enharmonic-diminished"](key="F", items=3, seed=1)
    assert ex.params["targets"] == ["F", "d", "b"]  # the book's own drill


def test_scene_constants_pass_the_rules():
    spec = importlib.util.spec_from_file_location(
        "kitson2_07_scenes", MODULE_07 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    def _chord(entry):
        label, (bass, tenor, alto, soprano) = entry
        return FourPartChord(soprano, alto, tenor, bass, roman=label)

    ninth = _chord(scenes.TRUE_NINTH[1])
    resolution = _chord(scenes.TRUE_NINTH[2])
    assert kitson2.check_ninth(ninth, resolution, "C") == []

    # the two spellings are the same sound
    pcs_c = {m21_pitch.Pitch(p).pitchClass for p in scenes.DIM7_IN_C[0][1]}
    pcs_a = {m21_pitch.Pitch(p).pitchClass for p in scenes.DIM7_IN_A[0][1]}
    assert pcs_c == pcs_a
    from theoria.core import Progression

    for key, entries in (("C", scenes.DIM7_IN_C), ("a", scenes.DIM7_IN_A)):
        progression = Progression(key=key, chords=tuple(_chord(e) for e in entries))
        errors = [
            v
            for v in kitson2.check_progression(progression, free_sevenths=True)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (key, errors)


def test_module07_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_07)
    assert module.book.pages == "65-71"
    assert [lesson.scene for lesson in module.lessons] == [
        "TheDominantNinth",
        "TheEnharmonicDoor",
    ]
    out = build_module(MODULE_07, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 6
