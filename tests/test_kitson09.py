"""elementary-1 module 09 (Kitson ch. IX): passing notes in minor."""

import importlib.util

from conftest import sonorities
from theoria.core import FourPartChord
from theoria.core.pitches import semitones_between
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson import _passing_tone
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_passing_note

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


def _scenes():
    spec = importlib.util.spec_from_file_location(
        "kitson09_scenes", MODULE_09 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    return scenes


# the module's scene chords are checked by tests/test_scene_examples.py
# (scenes.py CHORD_EXAMPLES); the passing notes the videos draw between
# them are checked here


def test_scene_passing_notes():
    scenes = _scenes()
    for name, example in scenes.PASSING_EXAMPLES.items():
        progression = scenes.CHORD_EXAMPLES[example["chords"]]
        first, second = (_chord(entry) for entry in progression["chords"])
        voice, notes = example["voice"], example["notes"]
        expect = set(example.get("expect", ()))
        if len(notes) == 1:
            violations = check_passing_note(first, second, voice, notes[0], progression["key"])
            fired = {v.rule_id for v in violations}
            errors = {v.rule_id for v in violations if v.severity == Severity.ERROR}
            assert expect <= fired, (name, fired)
            assert errors <= expect, (name, errors)
            if not expect:  # the right filler is the curious-table one
                assert notes[0] == _passing_tone(first.soprano, second.soprano, "a"), name
            continue
        # two in a row (ch. IX §2): over i or VI, a fourth walked by step
        # in one direction, never an augmented second
        assert progression["chords"][0][0] in ("i", "VI"), name
        line = [first.soprano, *notes, second.soprano]
        moves = [semitones_between(a, b) for a, b in zip(line, line[1:])]
        assert all(1 <= abs(m) <= 2 for m in moves), (name, line)
        assert len({m > 0 for m in moves}) == 1, (name, line)
        assert abs(sum(moves)) == 5, (name, line)


def test_scene_shows_both_curious_tones():
    scenes = _scenes()
    good = {
        example["notes"][0]
        for example in scenes.PASSING_EXAMPLES.values()
        if len(example["notes"]) == 1 and not example.get("expect")
    }
    assert good == {"G4", "F#4"}


def test_module09_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_09)
    assert [lesson.scene for lesson in module.lessons] == [
        "MinorSeventhPasses",
        "MajorSixthPasses",
        "TwoInARowMinor",
    ]
    out = build_module(MODULE_09, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 5  # 2 + 1 + 2 seeds
