"""Module 10: key relations, neutral chords, modulation realization."""

import pytest
from music21 import converter

from theoria.core.harmony import (
    key_down_fifth,
    key_up_fifth,
    neutral_degrees,
    pivot_degree,
    relative_key,
)
from theoria.exercises import GENERATORS
from theoria.exercises.generators import _MODULATION_TEMPLATES, _TARGET_OF
from theoria.exercises.realize import realize_modulation


def test_key_relations():
    assert key_up_fifth("C") == "G" and key_up_fifth("a") == "e"
    assert key_down_fifth("C") == "F" and key_down_fifth("a") == "d"
    assert relative_key("C") == "a" and relative_key("a") == "C"
    assert relative_key("G") == "e" and relative_key("e") == "G"


def test_neutral_degrees_match_the_book():
    # p. 191: for C->G, iii and V are neutral; ii, IV, vii must stay away
    assert neutral_degrees("C", "G") == [1, 3, 5, 6]
    assert pivot_degree(6, "C", "G") == 2  # vi of C = ii of G
    assert pivot_degree(6, "C", "a") == 1  # vi of C = i of a
    assert pivot_degree(2, "C", "G") is None  # ii of C is foreign to G


@pytest.mark.parametrize("direction", ["up", "down", "relative"])
@pytest.mark.parametrize("key", ["C", "G", "a"])
def test_all_modulation_templates_realize(direction, key):
    from theoria.core.harmony import is_minor

    to_key = _TARGET_OF[direction](key)
    for old_items, new_items in _MODULATION_TEMPLATES[(direction, is_minor(key))]:
        chords = realize_modulation([(key, old_items), (to_key, new_items)])
        assert len(chords) == len(old_items) + len(new_items)


def test_modulation_generator():
    exercise = GENERATORS["modulation-up"](key="C", items=2, seed=1)
    assert exercise.params["to_key"] == "G"
    assert all(p is not None for p in exercise.params["pivots"])
    again = GENERATORS["modulation-up"](key="C", items=2, seed=1)
    assert exercise.answer_musicxml == again.answer_musicxml
    # the pivot chord carries both names; the new key is announced
    worksheet = converter.parse(exercise.worksheet_musicxml)
    texts = [
        te.content for te in worksheet.recurse().getElementsByClass("TextExpression")
    ]
    assert any("=" in t for t in texts)
    assert any("G major:" in t for t in texts)


def test_relative_modulation_generator_minor_start():
    exercise = GENERATORS["modulation-relative"](key="a", items=1, seed=1)
    assert exercise.params["to_key"] == "C"
    answer = converter.parse(exercise.answer_musicxml)
    assert len(list(answer.recurse().getElementsByClass("Chord"))) >= 7
