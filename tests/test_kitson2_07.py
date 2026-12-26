"""elementary-2 module 07 (Kitson Part II ch. VII): the dominant ninth."""

import importlib.util

from music21 import pitch as m21_pitch

from theoria.core import FourPartChord, Progression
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


def _scenes():
    spec = importlib.util.spec_from_file_location(
        "kitson2_07_scenes", MODULE_07 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    return scenes


def _chord(entry):
    label, (bass, tenor, alto, soprano) = entry
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


def test_scene_ninths_and_ornaments_pass_their_own_rules():
    """The ninth's own rules (check_ninth) and the ninth held over a
    standing dominant (check_suspension) for every lesson example that
    names them; `special_expect` lists what a deliberate example shows.
    The plain chords are checked by tests/test_scene_examples.py."""
    examples = _scenes().CHORD_EXAMPLES
    special = 0
    for name, example in examples.items():
        chords = [_chord(entry) for entry in example["chords"]]
        if "ninth" in example:
            i = example["ninth"]
            violations = kitson2.check_ninth(chords[i], chords[i + 1], example["key"])
        elif "suspension" in example:
            voice, pitch = example["suspension"]
            violations = kitson2.check_suspension(
                chords[0], chords[1], voice, pitch, example["key"]
            )
        else:
            continue
        special += 1
        expect = set(example.get("special_expect", ()))
        fired = {v.rule_id for v in violations}
        errors = {v.rule_id for v in violations if v.severity == Severity.ERROR}
        assert expect <= fired, (name, sorted(expect - fired))
        assert errors <= expect, (name, sorted(errors - expect))
    assert special >= 10
    # the wrong placements and resolutions really are the ones shown
    assert examples["ninth-below-third"]["special_expect"] == {"KIT2-9-ABOVE"}
    assert examples["ninth-held"]["special_expect"] == {"KIT2-9-RES"}


def test_scene_free_sevenths_connect_cleanly():
    """The borrowed diminished seventh in C enters free (ch. II §3): the
    course checker waives its preparation only with free_sevenths, so
    those entries are connected here."""
    for name, example in _scenes().CHORD_EXAMPLES.items():
        if not example.get("free_sevenths"):
            continue
        progression = Progression(
            key=example["key"], chords=tuple(_chord(e) for e in example["chords"])
        )
        errors = [
            v
            for v in kitson2.check_progression(progression, free_sevenths=True)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (name, errors)


def test_scene_enharmonic_spellings_are_one_sound():
    scenes = _scenes()
    pcs_c = [m21_pitch.Pitch(p).pitchClass for p in scenes.DIM7_C]
    pcs_a = [m21_pitch.Pitch(p).pitchClass for p in scenes.DIM7_A]
    assert pcs_c == pcs_a  # the same keys on the piano, voice by voice
    assert scenes.DIM7_C != scenes.DIM7_A  # ...spelled differently
    # the diminished seventh is the dominant minor ninth without its root
    ninth = {m21_pitch.Pitch(p).pitchClass for p in scenes.V9_MINOR} | {2}  # + the omitted fifth D
    assert {m21_pitch.Pitch(p).pitchClass for p in scenes.DIM7_C} == ninth - {7}


def test_module07_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_07)
    assert module.book.pages == "65-71"
    assert [lesson.scene for lesson in module.lessons] == [
        "TheDominantNinth",
        "NinthAboveTheThird",
        "TheTrueNinth",
        "TheEmbellishedDominant",
        "TheMinorNinth",
        "IntoTheSixthDegreeSeventh",
        "TheDiminishedSeventh",
        "TheEnharmonicDoor",
    ]
    out = build_module(MODULE_07, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 6
