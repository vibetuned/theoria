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


def _scenes():
    spec = importlib.util.spec_from_file_location("kitson13_scenes", MODULE_13 / "scenes.py")
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    return scenes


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


# warnings a good lesson example carries on purpose: the displaced sixth of
# III+6 must fall (ch. XIII §5, read with ch. XIV §3), so the common tone
# cannot be held into the tonic
ALLOWED_WARNINGS = {"augmented-cadence": {"KIT-COMMON-TONE"}}


def test_lesson_examples_are_clean_and_show_their_point():
    """tests/test_scene_examples.py fails any unintended ERROR; here the
    good examples must be warning-free too, and the lessons' highlights
    must be real."""
    scenes = _scenes()
    for name, example in scenes.CHORD_EXAMPLES.items():
        if example.get("expect"):
            continue
        chords = [_chord(entry) for entry in example["chords"]]
        if example.get("connect", True) and len(chords) > 1:
            found = check_progression(Progression(key=example["key"], chords=tuple(chords)))
        else:
            found = [v for c in chords for v in check_chord(c, example["key"])]
        assert {v.rule_id for v in found} <= ALLOWED_WARNINGS.get(name, set()), (name, found)
        assert all(v.severity == Severity.WARNING for v in found), name
    # preparation: F stands in the same part before vii° and falls after it
    iv, vii, i = (voices for _, voices in scenes.CHORD_EXAMPLES["prepared"]["chords"])
    assert iv[2] == vii[2] == "F4" and i[2] == "E4"
    # III+: the leading note is held over from V and rises to A
    v, aug, tonic = (voices for _, voices in scenes.CHORD_EXAMPLES["augmented-to-i"]["chords"])
    assert v[2] == aug[2] == "G#4" and tonic[2] == "A4"
    # III+6 is V with C where B would be — one voice differs
    v, aug6 = (voices for _, voices in scenes.CHORD_EXAMPLES["v-and-iii6"]["chords"])
    assert [(a, b) for a, b in zip(v, aug6) if a != b] == [("B3", "C4")]


def test_module13_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_13)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheDiminishedTriads",
        "PreparingTheDiscord",
        "ResolvingTheDiscord",
        "NeverDoubled",
        "TheAugmentedTriad",
        "AugmentedDominant",
    ]
    out = build_module(MODULE_13, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 5  # 2 + 2 + 1 seeds
