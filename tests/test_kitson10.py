"""elementary-1 module 10 (Kitson ch. X): the chord of the six-four."""

import importlib.util

from music21 import pitch as m21_pitch

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson import _six_four_voicings
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_six_four

MODULE_10 = COURSES_DIR / "elementary-1" / "modules" / "10-six-four"


def _chord(entry):
    label, (bass, tenor, alto, soprano) = entry
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


def test_six_four_voicings_put_the_fifth_in_the_bass_doubled():
    for degree, fifth_name in ((1, "G"), (4, "C"), (5, "D")):
        voicings = _six_four_voicings(degree, "C")
        assert voicings
        for chord in voicings:
            assert m21_pitch.Pitch(chord.bass).name == fifth_name
            doubled = sum(
                1
                for p in chord.pitches()
                if m21_pitch.Pitch(p).name == fifth_name
            )
            assert doubled == 2  # the bass note is doubled


def test_stranded_six_four_is_flagged():
    # a six-four with no classifiable context
    i = FourPartChord("E4", "C4", "G3", "C3", roman="I")
    stray = FourPartChord("D5", "G4", "B3", "D3", roman="V6/4")
    vi = FourPartChord("C5", "A4", "C4", "A2", roman="vi")
    progression = Progression(key="C", chords=(i, stray, vi))
    assert any(v.rule_id == "KIT-64-USE" for v in check_six_four(progression))


def test_cadential_six_four_resolution_is_checked():
    approach = FourPartChord("A4", "F4", "C4", "F3", roman="IV")
    six_four = FourPartChord("G4", "E4", "C4", "G3", roman="I6/4")
    good_v = FourPartChord("G4", "D4", "B3", "G3", roman="V")
    good = Progression(key="C", chords=(approach, six_four, good_v))
    assert not [
        v for v in check_six_four(good) if v.severity == Severity.ERROR
    ]
    # a rising "resolution" breaks the appoggiatura logic
    bad_v = FourPartChord("B4", "G4", "D4", "G3", roman="V")
    bad = Progression(key="C", chords=(approach, six_four, bad_v))
    assert any(v.rule_id == "KIT-64-CAD" for v in check_six_four(bad))


def test_passing_and_auxiliary_classifications():
    passing = Progression(
        key="C",
        chords=(
            FourPartChord("E5", "G4", "C4", "C3", roman="I"),
            FourPartChord("D5", "G4", "B3", "D3", roman="V6/4"),
            FourPartChord("C5", "G4", "C4", "E3", roman="I6"),
        ),
    )
    assert not [
        v for v in check_six_four(passing) if v.severity == Severity.ERROR
    ]
    auxiliary = Progression(
        key="C",
        chords=(
            FourPartChord("G4", "E4", "C4", "C3", roman="I"),
            FourPartChord("A4", "F4", "C4", "C3", roman="IV6/4"),
            FourPartChord("G4", "E4", "C4", "C3", roman="I"),
        ),
    )
    assert not [
        v for v in check_six_four(auxiliary) if v.severity == Severity.ERROR
    ]


def test_decorated_close_covers_the_catalogue():
    exercise = GENERATORS["decorated-close"](key="C", items=4, seed=1)
    names = {name for name, _ in exercise.params["picks"]}
    assert names == {"perfect", "false", "half", "plagal"}
    answers = sonorities(exercise.answer_musicxml)
    assert all(len(chord.pitches) == 4 for chord in answers)
    labels = [plan for _, plan in exercise.params["picks"]]
    assert all(any(p == [1, "6/4"] or p == [4, "6/4"] for p in plan) for plan in labels)
    again = GENERATORS["decorated-close"](key="C", items=4, seed=1)
    assert again.answer_musicxml == exercise.answer_musicxml


def test_six_four_ways_covers_all_three():
    exercise = GENERATORS["six-four-ways"](key="C", items=3, seed=1)
    ways = {way for way, _ in exercise.params["ways"]}
    assert ways == {"passing", "auxiliary", "arpeggio"}
    answers = sonorities(exercise.answer_musicxml)
    assert len(answers) == 9
    again = GENERATORS["six-four-ways"](key="C", items=3, seed=1)
    assert again.answer_musicxml == exercise.answer_musicxml


# the module's scene chords are checked by tests/test_scene_examples.py
# (scenes.py CHORD_EXAMPLES, with the ch. X classification); what the
# lessons claim about them is checked here


def test_scene_examples_show_what_the_lessons_say():
    spec = importlib.util.spec_from_file_location(
        "kitson10_scenes", MODULE_10 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    examples = scenes.CHORD_EXAMPLES

    # the passing cell's voice exchange really is an exchange
    passing = [voices for _, voices in examples["passing"]["chords"]]
    basses = [m21_pitch.Pitch(v[0]).name for v in passing]
    sopranos = [m21_pitch.Pitch(v[3]).name for v in passing]
    assert basses == list(reversed(sopranos))

    # the auxiliary six-four keeps its bass; the arpeggio walks its chord
    assert len({v[0] for _, v in examples["auxiliary"]["chords"]}) == 1
    arpeggio = [m21_pitch.Pitch(v[0]).name for _, v in examples["arpeggio"]["chords"]]
    assert arpeggio[:3] == ["C", "E", "G"]

    # every six-four shown has its bass doubled
    for example in examples.values():
        for label, voices in example["chords"]:
            if label.endswith("6/4"):
                bass = m21_pitch.Pitch(voices[0]).name
                assert sum(m21_pitch.Pitch(p).name == bass for p in voices) == 2, label


def test_module10_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_10)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheSixFour",
        "TheCadentialSixFour",
        "DecoratedCloses",
        "ThePassingSixFour",
        "TheAuxiliarySixFour",
        "TheArpeggioSixFour",
        "BeSparing",
    ]
    out = build_module(MODULE_10, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 6  # 2 + 1 + 2 + 1 seeds
