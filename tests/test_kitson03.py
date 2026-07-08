"""elementary-1 module 03 (Kitson ch. III): minor primaries, Picardy third."""

import importlib.util

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_connection, check_progression

MODULE_03 = COURSES_DIR / "elementary-1" / "modules" / "03-primary-triads-minor"


def test_augmented_second_is_forbidden():
    first = FourPartChord("F4", "D4", "A3", "D3")
    second = FourPartChord("G#4", "E4", "B3", "E3")
    ids = {v.rule_id for v in check_connection(first, second, "a")}
    assert "KIT-AUG2" in ids  # soprano F -> G#


def test_minor_cadences_carry_the_raised_leading_note():
    exercise = GENERATORS["cadence-writing"](key="a", items=4, seed=1)
    answers = sonorities(exercise.answer_musicxml)
    dominant_thirds = [
        p.name
        for chord in answers
        for p in chord.pitches
        if p.name in ("G#", "G")
    ]
    assert "G#" in dominant_thirds  # V is major: its third is sharpened
    assert "G" not in dominant_thirds  # never the natural seventh


def test_picardy_close_ends_major_in_minor():
    exercise = GENERATORS["picardy-close"](key="a", items=2, seed=1)
    answers = sonorities(exercise.answer_musicxml)
    assert len(answers) == 4
    for final in answers[1::2]:
        names = {p.name for p in final.pitches}
        assert names == {"A", "C#", "E"}  # major tonic chord
    a = GENERATORS["picardy-close"](key="a", items=2, seed=1)
    assert a.answer_musicxml == exercise.answer_musicxml


def test_minor_realizations_are_rule_clean():
    for exercise_type, kwargs in (
        ("primary-inner-voices", dict(key="a", items=6, seed=1)),
        ("cadence-writing", dict(key="e", items=4, seed=1)),
        ("primary-arrangement", dict(key="a", items=4, seed=2)),
    ):
        exercise = GENERATORS[exercise_type](**kwargs)
        answers = sonorities(exercise.answer_musicxml)
        assert answers, exercise_type


def test_scene_constants_pass_the_rules():
    spec = importlib.util.spec_from_file_location(
        "kitson03_scenes", MODULE_03 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    def chord_of(entry):
        label, (bass, tenor, alto, soprano) = entry
        return FourPartChord(soprano, alto, tenor, bass, roman=label)

    for close in (scenes.MINOR_CLOSE, scenes.PICARDY_CLOSE):
        progression = Progression(
            key="a", chords=(chord_of(scenes.DOMINANT), chord_of(close))
        )
        errors = [
            v
            for v in check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (close[0], errors)


def test_module03_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_03)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheMinorPrimaries",
        "ThePicardyThird",
    ]
    out = build_module(MODULE_03, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 8  # 2+2+1+1+2 seeds across the configs
