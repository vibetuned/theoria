"""Module 08: contrary-motion rule, step-progression realization, plan design."""

import pytest
from music21 import converter

from theoria.core import FourPartChord, Progression
from theoria.exercises import GENERATORS
from theoria.exercises.realize import realize_phrase
from theoria.rules import Severity, check_connection, check_progression, classify_root_progression


I_C = FourPartChord("C5", "G4", "E4", "C3", roman="I")


def test_contrary_motion_required_without_common_tone():
    # I -> ii with every voice climbing: parallel motion, flagged
    parallel = FourPartChord("D5", "A4", "F4", "D3", roman="ii")
    ids = {v.rule_id for v in check_connection(I_C, parallel, "C")}
    assert "SCH-CONTRARY" in ids
    # proper contrary version: bass up, uppers down
    contrary = FourPartChord("A4", "F4", "D4", "D3", roman="ii")
    ids = {v.rule_id for v in check_connection(I_C, contrary, "C")}
    assert "SCH-CONTRARY" not in ids


def test_contrary_not_applied_when_band_exists():
    iv = FourPartChord("C5", "A4", "F4", "F3", roman="IV")  # C held: band
    ids = {v.rule_id for v in check_connection(I_C, iv, "C")}
    assert "SCH-CONTRARY" not in ids


def test_deceptive_v_vi_minor_leading_tone_exempt():
    chords = realize_phrase([1, 4, 5, 6, 4, 5, 1], "a")
    errors = [
        v
        for v in check_progression(Progression(key="a", chords=tuple(chords)))
        if v.severity == Severity.ERROR
    ]
    assert errors == []
    vi = chords[3]
    # the deceptive resolution doubles the third of VI
    from theoria.core.harmony import chord_tones
    from theoria.core.pitches import pitch_class

    (_, third, _), _ = chord_tones(6, "a")
    assert sum(1 for p in vi.pitches() if pitch_class(p) == third) == 2


@pytest.mark.parametrize("key", ["C", "G", "a"])
def test_step_plans_realize(key):
    for plan in ([1, 4, 5, 1], [1, 5, 6, 4, 5, 1], [1, 2, 5, 1]):
        chords = realize_phrase(plan, key)
        errors = [
            v
            for v in check_progression(Progression(key=key, chords=tuple(chords)))
            if v.severity == Severity.ERROR
        ]
        assert errors == []


def test_plan_design_constraints():
    exercise = GENERATORS["plan-design"](key="C", items=8, seed=5)
    plan = exercise.params["model_plan"]
    transitions = exercise.params["model_transitions"]
    assert len(plan) == 8
    assert plan[0] == 1 and plan[-1] == 1 and plan[-2] in (4, 5)
    assert "step" in transitions
    assert not any(
        a == b == "descending" for a, b in zip(transitions, transitions[1:])
    )
    assert transitions == [
        classify_root_progression(a, b) for a, b in zip(plan, plan[1:])
    ]


def test_plan_design_worksheet_hides_the_plan():
    exercise = GENERATORS["plan-design"](key="C", items=8, seed=1)
    worksheet = converter.parse(exercise.worksheet_musicxml)
    texts = [
        te.content
        for te in worksheet.recurse().getElementsByClass("TextExpression")
    ]
    assert texts.count("?") == 6  # all middle measures unlabeled
    assert texts[0] == "I" and texts[-1] == "I"


def test_plan_design_deterministic():
    a = GENERATORS["plan-design"](key="C", items=8, seed=2)
    b = GENERATORS["plan-design"](key="C", items=8, seed=2)
    assert a.answer_musicxml == b.answer_musicxml
