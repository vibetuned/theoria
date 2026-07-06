"""Module 16: chorale harmonization (melody-first) and the closes."""

import pytest
from music21 import converter

from theoria.core import Progression
from theoria.exercises import GENERATORS
from theoria.exercises.realize import harmonize_melody, realize_phrase
from theoria.rules import Severity, check_progression


@pytest.mark.parametrize("key", ["C", "G", "a"])
def test_harmonize_melody_keeps_the_soprano(key):
    plan = [1, 6, 4, 5, 1, 4, 2, 5, 1] if key != "a" else [1, 6, 4, 5, 1]
    melody = [c.pitches()[3] for c in realize_phrase(plan, key)]
    chords = harmonize_melody(melody, key)
    assert [c.pitches()[3] for c in chords] == melody


def test_harmonize_melody_is_rule_abiding():
    melody = [c.pitches()[3] for c in realize_phrase([1, 6, 4, 5, 1, 4, 2, 5, 1], "C")]
    chords = harmonize_melody(melody, "C")
    progression = Progression(key="C", chords=tuple(chords))
    errors = [v for v in check_progression(progression) if v.severity == Severity.ERROR]
    assert errors == []


def test_harmonize_melody_opens_and_closes_on_the_tonic():
    melody = [c.pitches()[3] for c in realize_phrase([1, 4, 2, 5, 1], "C")]
    chords = harmonize_melody(melody, "C")
    assert chords[0].roman == "I"
    assert chords[-1].roman == "I"


def test_harmonize_melody_rejects_a_foreign_close():
    # a melody ending outside the tonic triad has no legal close on I
    with pytest.raises(ValueError):
        harmonize_melody(["C5", "D5"], "C")


def test_chorale_generator_deterministic():
    a = GENERATORS["chorale"](key="C", items=8, seed=3)
    b = GENERATORS["chorale"](key="C", items=8, seed=3)
    assert a.worksheet_musicxml == b.worksheet_musicxml
    assert a.answer_musicxml == b.answer_musicxml


def test_chorale_worksheet_is_melody_alone():
    exercise = GENERATORS["chorale"](key="C", items=8, seed=1)
    worksheet = converter.parse(exercise.worksheet_musicxml)
    notes = list(worksheet.recurse().notes)
    assert len(notes) == 8
    assert all(len(n.pitches) == 1 for n in notes)
    answer = converter.parse(exercise.answer_musicxml)
    chords = list(answer.recurse().notes)
    assert all(len(c.pitches) == 4 for c in chords)
    # the given melody is the answer's soprano
    assert [n.pitches[0].nameWithOctave.replace("-", "b") for n in notes] == [
        c.pitches[-1].nameWithOctave.replace("-", "b") for c in chords
    ]


def test_chorale_close_has_a_fermata():
    exercise = GENERATORS["chorale"](key="G", items=8, seed=1)
    worksheet = converter.parse(exercise.worksheet_musicxml)
    notes = list(worksheet.recurse().notes)
    assert any(e.classes[0] == "Fermata" for e in notes[-1].expressions)
    assert all(not n.expressions for n in notes[:-1])


def test_chorale_model_answer_is_rule_abiding():
    from theoria.core.harmony import degree_label

    exercise = GENERATORS["chorale"](key="a", items=8, seed=1)
    degrees = exercise.params["model_degrees"]
    assert degrees[0] == degree_label(1, "a")
    assert degrees[-1] == degree_label(1, "a")
