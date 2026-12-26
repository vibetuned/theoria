"""elementary-1 module 15 (Kitson ch. XV): auxiliary notes."""

import importlib.util

from music21 import pitch as m21_pitch

from conftest import sonorities
from theoria.core import FourPartChord
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_auxiliary, check_chord

MODULE_15 = COURSES_DIR / "elementary-1" / "modules" / "15-auxiliary-notes"


def _scenes():
    spec = importlib.util.spec_from_file_location("kitson15_scenes", MODULE_15 / "scenes.py")
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    return scenes


def _chord(entry):
    label, (bass, tenor, alto, soprano) = entry
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


def test_upper_auxiliary_must_be_diatonic():
    i = FourPartChord("G4", "E4", "C4", "C3", roman="I")
    assert not [
        v
        for v in check_auxiliary(i, "soprano", "A4", "C")
        if v.severity == Severity.ERROR
    ]
    chromatic = check_auxiliary(i, "soprano", "A-4", "C")
    assert any(v.rule_id == "KIT-AUX-UP" for v in chromatic)


def test_lower_auxiliary_distances():
    i = FourPartChord("G4", "E4", "C4", "C3", roman="I")
    # a semitone below the fifth: right
    assert not [
        v
        for v in check_auxiliary(i, "soprano", "F#4", "C")
        if v.severity == Severity.ERROR
    ]
    # a whole tone below the fifth of a major-third chord: wrong
    tone_below = check_auxiliary(i, "soprano", "F4", "C")
    assert any(v.rule_id == "KIT-AUX-LOW" for v in tone_below)
    # below the root, only the semitone serves
    root_top = FourPartChord("C5", "G4", "E4", "C3", roman="I")
    assert not [
        v
        for v in check_auxiliary(root_top, "soprano", "B4", "C")
        if v.severity == Severity.ERROR
    ]
    assert any(
        v.rule_id == "KIT-AUX-LOW"
        for v in check_auxiliary(root_top, "soprano", "B-4", "C")
    )


def test_minor_upper_auxiliary_avoids_the_augmented_second():
    iv = FourPartChord("F4", "D4", "A3", "D3", roman="iv")
    # G natural (the minor seventh) waves above F — G# would gape
    assert not [
        v
        for v in check_auxiliary(iv, "soprano", "G4", "a")
        if v.severity == Severity.ERROR
    ]
    gapes = check_auxiliary(iv, "soprano", "G#4", "a")
    assert any(v.rule_id == "KIT-AUG2" for v in gapes)


def test_auxiliary_generator_shapes():
    exercise = GENERATORS["auxiliary-decoration"](key="C", items=4, seed=1)
    given = sonorities(exercise.worksheet_musicxml)
    answers = sonorities(exercise.answer_musicxml)
    assert len(given) == 4
    assert len(answers) == 12  # tone, wave, return per item
    for i in range(4):
        tone, wave, back = answers[3 * i : 3 * i + 3]
        assert tone.pitches[-1].nameWithOctave == back.pitches[-1].nameWithOctave
        step = abs(wave.pitches[-1].ps - tone.pitches[-1].ps)
        assert 1 <= step <= 2
    again = GENERATORS["auxiliary-decoration"](key="C", items=4, seed=1)
    assert again.answer_musicxml == exercise.answer_musicxml
    directions = [direction for _, direction, _ in exercise.params["plans"]]
    assert set(directions) == {"upper", "lower"}


def test_lesson_auxiliaries_follow_chapter_xv():
    """Every auxiliary a video shows (scenes.AUX_EXAMPLES) is checked like
    the chords in tests/test_scene_examples.py: a good one fires nothing; a
    deliberately wrong one fires exactly the rule it exists to show. The
    chords themselves sit in CHORD_EXAMPLES, warning-free."""
    scenes = _scenes()
    for name, example in scenes.AUX_EXAMPLES.items():
        chord = _chord(example["chord"])
        found = {v.rule_id for v in check_auxiliary(chord, example["voice"], example["aux"], example["key"])}
        assert found == set(example.get("expect", ())), (name, found)
        # the auxiliary is a step from the note it decorates
        tone = dict(zip(("bass", "tenor", "alto", "soprano"), example["chord"][1]))[example["voice"]]
        assert 1 <= abs(m21_pitch.Pitch(example["aux"]).ps - m21_pitch.Pitch(tone).ps) <= 3, name
    for name, example in scenes.CHORD_EXAMPLES.items():
        for label, voices in example["chords"]:
            assert check_chord(_chord((label, voices)), example["key"]) == [], (name, label)


def test_module15_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_15)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheAuxiliaryNote",
        "UpperAuxiliaries",
        "UpperAuxiliariesInMinor",
        "BelowTheRoot",
        "BelowTheThird",
        "BelowTheFifth",
        "TheAppoggiatura",
    ]
    out = build_module(MODULE_15, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 5  # 2 + 2 + 1 seeds
