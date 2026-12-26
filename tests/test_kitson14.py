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
from theoria.rules.kitson import check_chord, check_connection, check_progression

MODULE_14 = COURSES_DIR / "elementary-1" / "modules" / "14-mediant-triad"


def _scenes():
    spec = importlib.util.spec_from_file_location("kitson14_scenes", MODULE_14 / "scenes.py")
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    return scenes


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


# warnings a good lesson example carries on purpose (see scenes.py):
# consecutive sixths need no common tone (ch. XIV §2a); iii6 read as V lets
# its bass move like a dominant root (§3) and its falling sixth cannot hold
# the common tone
ALLOWED_WARNINGS = {
    "sixths": {"KIT-COMMON-TONE"},
    "veiled-perfect": {"KIT-COMMON-TONE", "KIT-6-LEAP"},
    "veiled-false": {"KIT-COMMON-TONE"},
}


def test_lesson_examples_are_clean_and_show_their_point():
    """tests/test_scene_examples.py fails any unintended ERROR; here the
    good examples must be warning-free too (bar the idioms' own), and the
    lessons' highlights must be real."""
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

    # the soprano really walks 8-7-6-5 over I iii IV I
    sopranos = [voices[3] for _, voices in scenes.CHORD_EXAMPLES["falling-scale"]["chords"]]
    assert [m21_pitch.Pitch(p).name for p in sopranos] == ["C", "B", "A", "G"]
    # iii6 is V with E where D would be: the displaced note is the one shown
    v, veiled = (voices for _, voices in scenes.CHORD_EXAMPLES["v-and-iii6"]["chords"])
    assert [(a, b) for a, b in zip(v, veiled) if a != b] == [("D5", "E5")]
    # ... and in both cadences that sixth falls a step or a third
    for name in ("veiled-perfect", "veiled-false"):
        _, (_, mediant), (_, arrival) = scenes.CHORD_EXAMPLES[name]["chords"]
        fall = m21_pitch.Pitch(arrival[3]).ps - m21_pitch.Pitch(mediant[3]).ps
        assert m21_pitch.Pitch(mediant[3]).name == "E" and -4 <= fall <= -1, name


def test_module14_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_14)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheMediantTriad",
        "CommonTones",
        "TheFallingScale",
        "TheMediantSixth",
        "TheVeiledDominant",
    ]
    out = build_module(MODULE_14, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 4  # 2 + 1 + 1 seeds
