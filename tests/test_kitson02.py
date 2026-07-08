"""elementary-1 module 02 (Kitson ch. II): rules (a)-(i), realizer, build."""

import importlib.util

import pytest

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson import _primary_voicings, _realize_primary
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_chord, check_connection, check_progression

MODULE_02 = COURSES_DIR / "elementary-1" / "modules" / "02-primary-triads"


def _ids(violations):
    return {v.rule_id for v in violations}


def test_doubled_leading_note_and_major_third():
    doubled_ln = FourPartChord("B4", "D4", "B3", "G2", roman="V")
    assert "KIT-DBL-LN" in _ids(check_chord(doubled_ln, "C"))
    doubled_third = FourPartChord("E5", "G4", "E4", "C3", roman="I")
    violations = check_chord(doubled_third, "C")
    assert "KIT-DBL-3RD" in _ids(violations)
    assert all(v.severity == Severity.WARNING for v in violations)


def test_spacing_and_crossing():
    spread = FourPartChord("G5", "E5", "C4", "C3", roman="I")
    assert "KIT-SPACING" in _ids(check_chord(spread, "C"))
    crossed = FourPartChord("E4", "G4", "C4", "C3", roman="I")
    assert "KIT-CROSS" in _ids(check_chord(crossed, "C"))


def test_parallel_fifths_and_octaves():
    first = FourPartChord("C5", "E4", "G3", "C3", roman="I")
    second = FourPartChord("D5", "F4", "A3", "D3", roman="ii")
    ids = _ids(check_connection(first, second, "C"))
    assert "KIT-PAR-5" in ids  # bass-tenor C3-G3 -> D3-A3
    assert "KIT-PAR-8" in ids  # bass-soprano C3-C5 -> D3-D5


def test_leading_note_must_rise():
    v_chord = FourPartChord("G4", "D4", "B3", "G2", roman="V")
    bad_i = FourPartChord("C5", "E4", "G3", "C3", roman="I")
    assert "KIT-LN-RISE" in _ids(check_connection(v_chord, bad_i, "C"))
    good_i = FourPartChord("G4", "E4", "C4", "C3", roman="I")
    assert "KIT-LN-RISE" not in _ids(check_connection(v_chord, good_i, "C"))


def test_augmented_fourth_leap_and_exposed_octave():
    before = FourPartChord("F4", "C4", "A3", "F3")
    after = FourPartChord("B4", "D4", "G3", "G2")
    assert "KIT-AUG4" in _ids(check_connection(before, after, "C"))  # soprano F->B

    quiet = FourPartChord("E5", "E4", "G3", "C3")
    exposed = FourPartChord("G5", "B4", "D4", "G3")
    assert "KIT-EXPOSED" in _ids(check_connection(quiet, exposed, "C"))


def test_overlap_flagged_except_same_chord():
    first = FourPartChord("C5", "E4", "G3", "C3", roman="I")
    # soprano D4 arrives below where the alto stood (E4)
    overlapping = FourPartChord("D4", "C4", "A3", "F3", roman="IV")
    assert "KIT-OVERLAP" in _ids(check_connection(first, overlapping, "C"))
    # the same drop between two positions of one chord is exempt
    repositioned = FourPartChord("C4", "G3", "E3", "C3", roman="I")
    assert "KIT-OVERLAP" not in _ids(check_connection(first, repositioned, "C"))


def test_primary_voicings_are_legal():
    for degree in (1, 4, 5):
        voicings = _primary_voicings(degree, "C")
        assert voicings
        for chord in voicings:
            errors = [
                v
                for v in check_chord(chord, "C")
                if v.severity == Severity.ERROR
            ]
            assert errors == []


def test_realizer_produces_rule_clean_cadences():
    import random

    for plan in ([5, 1], [4, 1], [1, 5], [4, 5], [1, 4, 5, 1]):
        chords = _realize_primary(plan, "C", random.Random(1))
        progression = Progression(key="C", chords=tuple(chords))
        errors = [
            v
            for v in check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (plan, errors)


def test_generators_deterministic():
    for name in ("primary-arrangement", "primary-inner-voices", "cadence-writing"):
        a = GENERATORS[name](key="C", items=4, seed=3)
        b = GENERATORS[name](key="C", items=4, seed=3)
        assert a.answer_musicxml == b.answer_musicxml, name


def test_primary_arrangement_two_ways_over_one_bass():
    exercise = GENERATORS["primary-arrangement"](key="C", items=4, seed=1)
    given = sonorities(exercise.worksheet_musicxml)
    answers = sonorities(exercise.answer_musicxml)
    assert len(given) == 8 and len(answers) == 8
    for first, second in zip(answers[::2], answers[1::2]):
        assert len(first.pitches) == 4 and len(second.pitches) == 4
        # same bass, different soprano
        assert first.pitches[0] == second.pitches[0]
        assert first.pitches[-1] != second.pitches[-1]
    assert all(len(g.pitches) == 1 for g in given)


def test_inner_voices_worksheet_gives_soprano_and_bass():
    exercise = GENERATORS["primary-inner-voices"](key="C", items=6, seed=1)
    given = sonorities(exercise.worksheet_musicxml)
    answers = sonorities(exercise.answer_musicxml)
    assert len(given) == len(answers) == 6
    for g, a in zip(given, answers):
        assert len(g.pitches) == 2
        assert len(a.pitches) == 4
        assert g.pitches[0] == a.pitches[0]  # bass kept
        assert g.pitches[-1] == a.pitches[-1]  # soprano kept


def test_cadence_writing_covers_the_catalogue():
    exercise = GENERATORS["cadence-writing"](key="G", items=4, seed=1)
    assert sorted(set(exercise.params["cadences"])) == ["imperfect", "perfect", "plagal"]
    given = sonorities(exercise.worksheet_musicxml)
    assert given == []  # nothing given: write the cadence from scratch
    answers = sonorities(exercise.answer_musicxml)
    assert len(answers) == 8
    assert all(len(chord.pitches) == 4 for chord in answers)


def test_scene_constants_pass_the_rules():
    spec = importlib.util.spec_from_file_location(
        "kitson02_scenes", MODULE_02 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    for label, chord in [("I", c) for c in scenes.GOOD_ARRANGEMENTS]:
        bass, tenor, alto, soprano = chord
        parsed = FourPartChord(soprano, alto, tenor, bass, roman=label)
        assert [
            v for v in check_chord(parsed, "C") if v.severity == Severity.ERROR
        ] == []

    for _, _, (first_label, first), (second_label, second) in scenes.CADENCES:
        a = FourPartChord(first[3], first[2], first[1], first[0], roman=first_label)
        b = FourPartChord(
            second[3], second[2], second[1], second[0], roman=second_label
        )
        progression = Progression(key="C", chords=(a, b))
        errors = [
            v
            for v in check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (first_label, second_label, errors)

    bad = scenes.BAD_DOUBLED_THIRD
    parsed = FourPartChord(bad[3], bad[2], bad[1], bad[0], roman="I")
    assert "KIT-DBL-3RD" in {v.rule_id for v in check_chord(parsed, "C")}


def test_module02_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_02)
    assert module.course_slug == "elementary-1"
    assert [lesson.scene for lesson in module.lessons] == [
        "ThePrimaryTriads",
        "FourVoicesSATB",
        "TheThreeCadences",
    ]
    out = build_module(MODULE_02, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 6  # 2 + 2 + 1 + 1 seeds across the configs
    for manifest in manifests:
        assert (manifest.parent / "worksheet.musicxml").exists()
        assert (manifest.parent / "answer.musicxml").exists()
