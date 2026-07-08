"""elementary-1 module 06 (Kitson ch. VI): first inversions in minor."""

import importlib.util

from music21 import pitch as m21_pitch

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson import _sixth_voicings
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_chord, check_progression

MODULE_06 = COURSES_DIR / "elementary-1" / "modules" / "06-first-inversions-minor"


def test_v6_carries_the_raised_leading_note_in_the_bass():
    voicings = _sixth_voicings(5, "a")
    assert voicings
    for chord in voicings:
        assert m21_pitch.Pitch(chord.bass).name == "G#"
        # the leading note in the bass is never doubled by a legal voicing
        legal = not any(
            v.severity == Severity.ERROR for v in check_chord(chord, "a")
        )
        doubled = (
            sum(1 for p in chord.pitches() if m21_pitch.Pitch(p).name == "G#") > 1
        )
        assert not (legal and doubled)


def test_iio6_is_available_in_minor():
    voicings = [
        chord
        for chord in _sixth_voicings(2, "a")
        if not any(v.severity == Severity.ERROR for v in check_chord(chord, "a"))
    ]
    assert voicings
    for chord in voicings:
        assert m21_pitch.Pitch(chord.bass).name == "D"


def test_minor_inversion_generators_are_deterministic_and_clean():
    for name, kwargs in (
        ("sixth-arrangement", dict(key="a", items=4, seed=1)),
        ("figured-phrase", dict(key="a", items=2, seed=1)),
        ("cadence-approach-6", dict(key="d", items=4, seed=1)),
    ):
        a = GENERATORS[name](**kwargs)
        b = GENERATORS[name](**kwargs)
        assert a.answer_musicxml == b.answer_musicxml, name
        assert sonorities(a.answer_musicxml), name


def test_minor_figured_phrase_uses_the_raised_leading_note():
    exercise = GENERATORS["figured-phrase"](key="a", items=2, seed=1)
    answers = sonorities(exercise.answer_musicxml)
    names = {p.name for chord in answers for p in chord.pitches}
    assert "G#" in names
    assert "G" not in names  # harmonic minor only, no natural seventh


def test_scene_constants_pass_the_rules():
    spec = importlib.util.spec_from_file_location(
        "kitson06_scenes", MODULE_06 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    chords = tuple(
        FourPartChord(p[3], p[2], p[1], p[0], roman=label)
        for label, p in scenes.MINOR_APPROACH
    )
    progression = Progression(key="a", chords=chords)
    errors = [
        v for v in check_progression(progression) if v.severity == Severity.ERROR
    ]
    assert errors == [], errors


def test_module06_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_06)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheMinorSixths",
        "MinorSixthCadences",
    ]
    out = build_module(MODULE_06, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 6
