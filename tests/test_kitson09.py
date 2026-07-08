"""elementary-1 module 09 (Kitson ch. IX): passing notes in minor."""

import importlib.util

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson import _passing_tone
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_passing_note, check_progression

MODULE_09 = COURSES_DIR / "elementary-1" / "modules" / "09-passing-notes-minor"


def _chord(entry):
    label, (bass, tenor, alto, soprano) = entry
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


def test_the_curious_table_falls_out_of_the_aug2_rule():
    # minor seventh (natural) between the sixth degree and the tonic
    assert _passing_tone("F4", "A4", "a") == "G4"
    assert _passing_tone("A4", "F4", "a") == "G4"
    # major sixth (raised) between the fifth degree and the leading note
    assert _passing_tone("E4", "G#4", "a") == "F#4"
    assert _passing_tone("G#4", "E4", "a") == "F#4"
    # and in another minor key
    assert _passing_tone("C4", "E4", "e") == "D4"
    assert _passing_tone("B3", "D#4", "e") == "C#4"


def test_minor_passing_exercises_use_the_specials():
    plans = []
    for seed in (1, 2, 3):
        exercise = GENERATORS["passing-rewrite"](key="a", items=4, seed=seed)
        plans += exercise.params["plans"]
    passing_tones = {passing for _, passing in plans}
    assert any(p.startswith("G") and "#" not in p for p in passing_tones)
    assert any(p.startswith("F#") for p in passing_tones)


def test_minor_answers_are_deterministic_and_engravable():
    exercise = GENERATORS["passing-inner-voices"](key="a", items=4, seed=1)
    again = GENERATORS["passing-inner-voices"](key="a", items=4, seed=1)
    assert exercise.answer_musicxml == again.answer_musicxml
    answers = sonorities(exercise.answer_musicxml)
    assert len(answers) == 12
    assert all(len(chord.pitches) == 4 for chord in answers)


def test_scene_constants():
    spec = importlib.util.spec_from_file_location(
        "kitson09_scenes", MODULE_09 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    for pair, passing in (
        (scenes.NATURAL_SEVEN, scenes.NATURAL_SEVEN_PASSING),
        (scenes.RAISED_SIX, scenes.RAISED_SIX_PASSING),
    ):
        chords = tuple(_chord(entry) for entry in pair)
        progression = Progression(key="a", chords=chords)
        errors = [
            v
            for v in check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (pair[0][0], errors)
        assert not [
            v
            for v in check_passing_note(chords[0], chords[1], "soprano", passing, "a")
            if v.severity == Severity.ERROR
        ]

    # the double step: both passing tones pass by step in one direction
    double = tuple(_chord(entry) for entry in scenes.DOUBLE)
    progression = Progression(key="a", chords=double)
    assert not [
        v for v in check_progression(progression) if v.severity == Severity.ERROR
    ]
    line = (double[0].soprano, *scenes.DOUBLE_PASSING, double[1].soprano)
    assert line == ("A4", "G4", "F4", "E4")


def test_module09_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_09)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheCuriousPassing",
        "TheDoubleStep",
    ]
    out = build_module(MODULE_09, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 5  # 2 + 1 + 2 seeds
