"""Module 09: cadence and freer-vii generators."""

import pytest
from music21 import converter

from theoria.core import Progression
from theoria.exercises import GENERATORS
from theoria.exercises.generators import _CADENCE_PLANS
from theoria.exercises.realize import realize_phrase
from theoria.rules import Severity, check_progression


@pytest.mark.parametrize("key", ["C", "a"])
@pytest.mark.parametrize("kind", sorted(_CADENCE_PLANS))
def test_all_cadence_templates_realize(key, kind):
    for plan in _CADENCE_PLANS[kind]:
        chords = realize_phrase(plan, key)
        errors = [
            v
            for v in check_progression(Progression(key=key, chords=tuple(chords)))
            if v.severity == Severity.ERROR
        ]
        assert errors == []


def test_half_close_ends_on_v():
    for plan in _CADENCE_PLANS["half"]:
        assert plan[-1] == 5


def test_cadences_generator_records_types():
    exercise = GENERATORS["cadences"](key="C", items=3, seed=7)
    assert len(exercise.params["cadence_types"]) == 3
    assert all(kind in _CADENCE_PLANS for kind in exercise.params["cadence_types"])
    a = GENERATORS["cadences"](key="C", items=3, seed=7)
    assert exercise.answer_musicxml == a.answer_musicxml


@pytest.mark.parametrize("key", ["C", "a"])
def test_freer_vii_generator(key):
    exercise = GENERATORS["freer-vii"](key=key, items=2, seed=1)
    answer = converter.parse(exercise.answer_musicxml)
    chords = list(answer.recurse().getElementsByClass("Chord"))
    assert len(chords) >= 10
    # the vii°6 appears with its label
    texts = [
        te.content for te in answer.recurse().getElementsByClass("TextExpression")
    ]
    assert any("vii°6" in t for t in texts)
