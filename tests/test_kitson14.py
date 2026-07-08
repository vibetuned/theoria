"""elementary-1 module 14 (Kitson ch. XIV): the mediant triad."""

import importlib.util

import pytest
from music21 import pitch as m21_pitch

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_connection, check_progression

MODULE_14 = COURSES_DIR / "elementary-1" / "modules" / "14-mediant-triad"


def _chord(entry):
    label, (bass, tenor, alto, soprano) = entry
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


def test_mediant_needs_a_common_tone_except_falling_to_iv():
    iii = FourPartChord("B4", "G4", "E4", "E3", roman="iii")
    no_common = FourPartChord("C5", "A4", "F4", "F3", roman="IV")
    # iii -> IV has no common tone, but it is the descending-scale exception
    assert not any(
        v.rule_id == "KIT-III" for v in check_connection(iii, no_common, "C")
    )
    # the reverse direction enjoys no such licence
    assert any(
        v.rule_id == "KIT-III" for v in check_connection(no_common, iii, "C")
    )


def test_mediant_generator_covers_all_uses():
    exercise = GENERATORS["mediant-uses"](key="C", items=4, seed=1)
    names = {name for name, _ in exercise.params["picks"]}
    assert names == {
        "common tones",
        "descending scale",
        "consecutive sixths",
        "veiled dominant",
    }
    answers = sonorities(exercise.answer_musicxml)
    assert len(answers) == 12
    again = GENERATORS["mediant-uses"](key="C", items=4, seed=1)
    assert again.answer_musicxml == exercise.answer_musicxml


def test_mediant_generator_is_major_only():
    with pytest.raises(ValueError):
        GENERATORS["mediant-uses"](key="a", items=4, seed=1)


def test_veiled_dominant_sixth_falls():
    exercise = GENERATORS["mediant-uses"](key="C", items=4, seed=2)
    answers = sonorities(exercise.answer_musicxml)
    for index, (name, _) in enumerate(exercise.params["picks"]):
        if name != "veiled dominant":
            continue
        mediant = answers[3 * index + 1]
        final = answers[3 * index + 2]
        bass = mediant.pitches[0]
        sixth = next(
            p
            for p in mediant.pitches
            if (p.diatonicNoteNum - bass.diatonicNoteNum) % 7 == 5
        )
        assert any(
            1 <= sixth.ps - p.ps <= 4 for p in final.pitches
        )  # the sixth fell a step or a third somewhere in the arrival


def test_scene_constants_pass_the_rules():
    spec = importlib.util.spec_from_file_location(
        "kitson14_scenes", MODULE_14 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    for name, sequence in (
        ("descending", scenes.DESCENDING),
        ("veiled", scenes.VEILED),
    ):
        progression = Progression(
            key="C", chords=tuple(_chord(entry) for entry in sequence)
        )
        errors = [
            v
            for v in check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (name, errors)

    # the soprano really walks 8-7-6-5
    sopranos = [m21_pitch.Pitch(entry[1][3]) for entry in scenes.DESCENDING]
    assert [p.name for p in sopranos] == ["C", "B", "A", "G"]
    # and the veiled arrival is the fifth-omitted tonic
    final = scenes.VEILED[2][1]
    names = [m21_pitch.Pitch(p).name for p in final]
    assert names.count("C") == 3 and "G" not in names


def test_module14_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_14)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheMediant",
        "TheVeiledDominant",
    ]
    out = build_module(MODULE_14, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 4  # 2 + 1 + 1 seeds
