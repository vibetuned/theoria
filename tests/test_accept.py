"""accepted.json: every legal answer of a four-part exercise, so the app
stops marking correct alternatives wrong (theoria.exercises.accept)."""

import pytest

from theoria.exercises import GENERATORS
from theoria.exercises.accept import _course, _positions, _roman, accepted_answers
from theoria.exercises.slots import app_slots
from theoria.rules import Severity

CASES = [
    ("primary-inner-voices", "C", 6, 2),
    ("cadence-writing", "G", 4, 1),
    ("figured-phrase", "a", 2, 1),
    ("seventh-preparation", "C", 4, 1),
    ("pivot-modulation", "b", 5, 1),
    ("chord-connection", "C", 6, 1),
    ("chorale", "G", 6, 2),
]


def _errors(violations):
    return {v.rule_id for v in violations if v.severity == Severity.ERROR}


@pytest.mark.parametrize("type_,key,items,seed", CASES)
def test_model_is_always_accepted_and_slots_are_the_apps(type_, key, items, seed):
    ex = GENERATORS[type_](key=key, items=items, seed=seed)
    doc = accepted_answers(ex)
    assert doc is not None and doc["version"] == 1
    slots = {s.index: s for s in app_slots(ex.worksheet_musicxml, ex.answer_musicxml)}
    seen = set()
    for group in doc["groups"]:
        assert group["model"] == 0
        model = group["options"][0]
        for index in group["slots"]:
            assert index in slots and index not in seen
            seen.add(index)
            slot = slots[index]
            # the model option reproduces the answer key on every slot
            assert set(model[slot.staff]) == slot.answer
            # and every option keeps what the worksheet gives
            for option in group["options"]:
                assert slot.given <= set(option[slot.staff])
    for link in doc["links"]:
        assert link["to"] == link["from"] + 1
        assert [0, 0] in link["pairs"]


@pytest.mark.parametrize("type_,key,items,seed", CASES[:4])
def test_every_voicing_is_legal_by_the_courses_own_rules(type_, key, items, seed):
    """No accepted voicing breaks a rule the model keeps (chord level)."""
    from theoria.exercises.accept import _chord, _voicings

    ex = GENERATORS[type_](key=key, items=items, seed=seed)
    rules, compass = _course(type_)
    for position in _positions(ex):
        roman = _roman(position.label)
        voicings = _voicings(position, compass, rules)
        assert voicings[0] == [v.name for v in position.voices]  # model first
        tolerated = _errors(rules.check_chord(_chord(voicings[0], roman), position.key))
        for voicing in voicings:
            assert _errors(rules.check_chord(_chord(voicing, roman), position.key)) <= tolerated
            for i, given in enumerate(position.fixed):
                if given:
                    assert voicing[i] == position.voices[i].name


def test_the_audit_example_is_accepted():
    """primary-inner-voices C s2 m1: the key had C3-G3-E4-C5; C3-E4-G4-C5
    is just as legal (the 2026-11 audit's example) and must be accepted."""
    ex = GENERATORS["primary-inner-voices"](key="C", items=6, seed=2)
    first = accepted_answers(ex)["groups"][0]["options"]
    assert {"1": [55, 64, 72], "2": [48]} in first
    assert {"1": [64, 67, 72], "2": [48]} in first


def test_unique_tasks_get_no_file():
    assert accepted_answers(GENERATORS["passing-rewrite"](key="C", items=4, seed=1)) is None
    assert accepted_answers(GENERATORS["scale-writing"](items=3, seed=1, tonics=["C", "G", "F"])) is None
