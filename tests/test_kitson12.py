"""elementary-1 module 12 (Kitson ch. XII): the dominant seventh."""

import importlib.util

from music21 import pitch as m21_pitch

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson import _seventh_voicings
from theoria.paths import COURSES_DIR
from theoria.rules.kitson import check_chord, check_connection, check_progression

MODULE_12 = COURSES_DIR / "elementary-1" / "modules" / "12-dominant-seventh"


def _scenes():
    spec = importlib.util.spec_from_file_location("kitson12_scenes", MODULE_12 / "scenes.py")
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    return scenes


def _chord(entry):
    label, (bass, tenor, alto, soprano) = entry
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


def test_seventh_voicings_fix_the_bass_by_figure():
    for figure, bass_name in (("7", "G"), ("6/5", "B"), ("4/3", "D"), ("2", "F")):
        voicings = _seventh_voicings(5, "C", figure)
        assert voicings
        for chord in voicings:
            assert m21_pitch.Pitch(chord.bass).name == bass_name
    # root position offers the fifth-omitted, root-doubled variant
    names = {
        tuple(sorted(m21_pitch.Pitch(p).name for p in chord.pitches()))
        for chord in _seventh_voicings(5, "C", "7")
    }
    assert ("B", "F", "G", "G") in names


def test_the_seventh_must_fall():
    v7 = FourPartChord("G4", "F4", "B3", "G2", roman="V7")
    good = FourPartChord("G4", "E4", "C4", "C3", roman="I")
    assert not any(
        v.rule_id == "KIT-7-RESOLVE" for v in check_connection(v7, good, "C")
    )
    stuck = FourPartChord("G4", "F4", "C4", "C3", roman="I")  # F held, not falling
    assert any(
        v.rule_id == "KIT-7-RESOLVE" for v in check_connection(v7, stuck, "C")
    )


def test_the_43_seventh_may_rise_with_the_bass():
    v43 = FourPartChord("G4", "F4", "B3", "D3", roman="V4/3")
    i6 = FourPartChord("C5", "G4", "C4", "E3", roman="I6")
    assert not any(
        v.rule_id == "KIT-7-RESOLVE" for v in check_connection(v43, i6, "C")
    )


def test_similar_motion_seventh_to_octave_is_flagged():
    first = FourPartChord("F4", "C4", "A3", "G2")  # G2-F4: a seventh
    second = FourPartChord("A4", "C4", "F3", "A2")  # A2-A4: an octave, both rising
    ids = {v.rule_id for v in check_connection(first, second, "C")}
    assert "KIT-7-OCT" in ids


def test_dominant_seventh_generator_covers_all_positions():
    exercise = GENERATORS["dominant-seventh-kitson"](key="C", items=5, seed=1)
    names = {name for name, _ in exercise.params["picks"]}
    assert names == {
        "root to I",
        "root to vi",
        "first inversion",
        "second inversion",
        "third inversion",
    }
    answers = sonorities(exercise.answer_musicxml)
    assert len(answers) == 15
    assert all(len(chord.pitches) == 4 for chord in answers)
    again = GENERATORS["dominant-seventh-kitson"](key="C", items=5, seed=1)
    assert again.answer_musicxml == exercise.answer_musicxml


def test_lesson_examples_are_clean_and_show_their_point():
    """tests/test_scene_examples.py fails any unintended ERROR; here the
    good examples must be warning-free too (no doubled major third, e.g. an
    I6 with its bass doubled), and the lessons' highlights must be real."""
    scenes = _scenes()
    for name, example in scenes.CHORD_EXAMPLES.items():
        if example.get("expect"):
            continue
        chords = [_chord(entry) for entry in example["chords"]]
        if example.get("connect", True) and len(chords) > 1:
            found = check_progression(Progression(key=example["key"], chords=tuple(chords)))
        else:
            found = [v for c in chords for v in check_chord(c, example["key"])]
        assert found == [], (name, [v.rule_id for v in found])
    # the 4/3 licence really rises with the bass; the 4/2 really falls onto I6
    v43, i6 = scenes.CHORD_EXAMPLES["four-three-rising"]["chords"]
    assert (v43[1][3], i6[1][3]) == ("F4", "G4") and (v43[1][0], i6[1][0]) == ("D3", "E3")
    v42, arrival = scenes.CHORD_EXAMPLES["four-two"]["chords"]
    assert (v42[1][0], arrival[1][0], arrival[0]) == ("F3", "E3", "I6")
    # the omitted-fifth lesson: complete V7 -> fifth-less I; fifth-less V7 -> complete I
    def names(chord):
        return {m21_pitch.Pitch(p).name for p in chord}

    complete, tripled = scenes.CHORD_EXAMPLES["seventh-falls"]["chords"]
    assert names(complete[1]) == {"G", "B", "D", "F"} and names(tripled[1]) == {"C", "E"}
    no_fifth, full = scenes.CHORD_EXAMPLES["fifth-omitted"]["chords"]
    assert names(no_fifth[1]) == {"G", "B", "F"} and names(full[1]) == {"C", "E", "G"}


def test_module12_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_12)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheDominantSeventh",
        "TheSeventhFalls",
        "OmittingTheFifth",
        "NoSeventhToOctave",
        "OrnamentalResolution",
        "ThreeInversions",
        "TheSixFive",
        "TheFourThree",
        "TheFourTwo",
    ]
    out = build_module(MODULE_12, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 4  # 2 + 1 + 1 seeds
