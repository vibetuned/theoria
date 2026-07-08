"""elementary-1 module 13 (Kitson ch. XIII): diminished and augmented triads."""

import importlib.util

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson import _augmented_mediant_options
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_chord, check_connection, check_progression

MODULE_13 = COURSES_DIR / "elementary-1" / "modules" / "13-diminished-augmented"


def _chord(entry):
    label, (bass, tenor, alto, soprano) = entry
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


def test_unprepared_diminished_fifth_is_flagged():
    i = FourPartChord("E4", "C4", "G3", "C3", roman="I")
    viio = FourPartChord("F4", "D4", "D4", "B2", roman="vii°")
    ids = {v.rule_id for v in check_connection(i, viio, "C")}
    assert "KIT-DIM5-PREP" in ids  # F was nowhere in the tonic chord


def test_diminished_fifth_must_fall_and_never_double():
    viio = FourPartChord("F4", "D4", "D4", "B2", roman="vii°")
    stuck = FourPartChord("F4", "E4", "C4", "C3", roman="I")
    assert any(
        v.rule_id == "KIT-DIM5-RES" for v in check_connection(viio, stuck, "C")
    )
    doubled = FourPartChord("F4", "F3", "D4", "B2", roman="vii°")
    assert any(v.rule_id == "KIT-DIM5-DBL" for v in check_chord(doubled, "C"))


def test_augmented_fifth_rises():
    aug = FourPartChord("C5", "E4", "G#3", "C3", roman="III+")
    falling = FourPartChord("C5", "E4", "G3", "C3", roman="III")
    assert any(
        v.rule_id == "KIT-AUG5-RES" for v in check_connection(aug, falling, "a")
    )
    rising = FourPartChord("C5", "F4", "A3", "F3", roman="VI")
    assert not any(
        v.rule_id == "KIT-AUG5-RES" for v in check_connection(aug, rising, "a")
    )


def test_augmented_mediant_carries_the_raised_seventh():
    from music21 import pitch as m21_pitch

    voicings = _augmented_mediant_options("a")
    assert voicings
    for chord in voicings:
        names = {m21_pitch.Pitch(p).name for p in chord.pitches()}
        assert "G#" in names and "G" not in names


def test_discord_generator_covers_the_minor_cells():
    exercise = GENERATORS["discord-triads"](key="a", items=5, seed=1)
    names = {name for name, _ in exercise.params["picks"]}
    assert names == {"vii° prepared", "ii° prepared", "III+ prepared"}
    answers = sonorities(exercise.answer_musicxml)
    assert len(answers) == 15
    again = GENERATORS["discord-triads"](key="a", items=5, seed=1)
    assert again.answer_musicxml == exercise.answer_musicxml


def test_scene_constants_pass_the_rules():
    spec = importlib.util.spec_from_file_location(
        "kitson13_scenes", MODULE_13 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    for key, sequence in (("C", scenes.DIMINISHED), ("a", scenes.AUGMENTED)):
        progression = Progression(
            key=key, chords=tuple(_chord(entry) for entry in sequence)
        )
        errors = [
            v
            for v in check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (key, errors)
    # the lessons' highlights are real: F prepared then falling; G# held then rising
    assert scenes.DIMINISHED[0][1][3] == scenes.DIMINISHED[1][1][3] == "F5"
    assert scenes.AUGMENTED[0][1][1] == scenes.AUGMENTED[1][1][1] == "G#3"
    assert scenes.AUGMENTED[2][1][1] == "A3"


def test_module13_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_13)
    assert [lesson.scene for lesson in module.lessons] == [
        "ThePreparedDiscord",
        "TheAugmentedMediant",
    ]
    out = build_module(MODULE_13, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 5  # 2 + 2 + 1 seeds
