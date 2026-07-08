"""elementary-1 module 07 (Kitson ch. VII): the melodic minor scale."""

import importlib.util

from music21 import pitch as m21_pitch

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson import _melodic_chords, _melodic_options
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_connection, check_progression

MODULE_07 = COURSES_DIR / "elementary-1" / "modules" / "07-melodic-minor"


def test_melodic_chord_vocabulary():
    chords, raised_sixth, flat_seventh = _melodic_chords("a")
    assert raised_sixth == "F#" and flat_seventh == "G"
    assert chords["ii"] == ("B", "D", "F#")  # perfect fifth restored
    assert chords["IV"] == ("D", "F#", "A")  # raised third
    assert chords["III"] == ("C", "E", "G")
    assert chords["v"] == ("E", "G", "B")
    assert chords["VII"] == ("G", "B", "D")


def test_raised_sixth_is_never_doubled():
    for label in ("ii", "ii6", "IV"):
        for chord in _melodic_options(label, "a"):
            count = sum(
                1
                for p in chord.pitches()
                if m21_pitch.Pitch(p).pitchClass == m21_pitch.Pitch("F#").pitchClass
            )
            assert count <= 1, (label, chord.pitches())


def test_cross_relation_rules():
    # F (minor sixth) against F# (major sixth) in consecutive chords
    with_f = FourPartChord("F4", "D4", "A3", "D3", roman="iv")
    with_fs = FourPartChord("F#4", "D4", "B3", "B2", roman="ii")
    assert any(
        v.rule_id == "KIT-CROSS-REL"
        for v in check_connection(with_f, with_fs, "a")
    )
    # G (flattened seventh) in two chords running
    v_nat = FourPartChord("G4", "B3", "G3", "E3", roman="v")
    third = FourPartChord("G4", "E4", "C4", "C3", roman="III")
    assert any(
        v.rule_id == "KIT-CROSS-REL"
        for v in check_connection(v_nat, third, "a")
    )
    # the ordinary harmonic-minor seam stays legal: G# in consecutive chords
    dominant = FourPartChord("G#4", "E4", "B3", "E3", roman="V")
    dominant_again = FourPartChord("G#4", "B3", "E4", "E3", roman="V")
    assert not any(
        v.rule_id == "KIT-CROSS-REL"
        for v in check_connection(dominant, dominant_again, "a")
    )


def test_melodic_minor_line_shapes():
    exercise = GENERATORS["melodic-minor-line"](key="a", items=2, seed=1)
    directions = [direction for direction, _ in exercise.params["plans"]]
    assert directions == ["ascending", "descending"]
    answers = sonorities(exercise.answer_musicxml)
    assert len(answers) == 9  # 4 + 5 chords
    sopranos = [c.pitches[-1].nameWithOctave for c in answers]
    assert sopranos[:4] == ["E4", "F#4", "G#4", "A4"]
    assert sopranos[4:] == ["A4", "G4", "F4", "E4", "E4"]
    # worksheet: first chord of each phrase given, then the melody alone
    given = sonorities(exercise.worksheet_musicxml)
    assert len(given) == 9
    assert len(given[0].pitches) == 4 and len(given[4].pitches) == 4
    assert all(len(chord.pitches) == 1 for chord in given[1:4] + given[5:])
    b = GENERATORS["melodic-minor-line"](key="a", items=2, seed=1)
    assert b.answer_musicxml == exercise.answer_musicxml


def test_melodic_minor_line_transposes():
    exercise = GENERATORS["melodic-minor-line"](key="e", items=2, seed=1)
    answers = sonorities(exercise.answer_musicxml)
    sopranos = [c.pitches[-1].nameWithOctave for c in answers]
    assert sopranos[:4] == ["B4", "C#5", "D#5", "E5"]


def test_scene_constants_pass_the_rules():
    spec = importlib.util.spec_from_file_location(
        "kitson07_scenes", MODULE_07 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    chords = tuple(
        FourPartChord(p[3], p[2], p[1], p[0], roman=label)
        for label, p in scenes.DESCENT
    )
    progression = Progression(key="a", chords=chords)
    errors = [
        v for v in check_progression(progression) if v.severity == Severity.ERROR
    ]
    assert errors == [], errors
    # the lesson's point is in the constants: b7 then #7, a chord apart
    assert "G4" in scenes.DESCENT[1][1]
    assert "G#3" in scenes.DESCENT[3][1]


def test_module07_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_07)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheMelodicMinor",
        "HarmonizingTheDescent",
    ]
    out = build_module(MODULE_07, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 4  # 2 + 1 + 1 seeds
