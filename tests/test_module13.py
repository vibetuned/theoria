"""Module 13: borrowed chords and the Neapolitan sixth."""

import pytest
from music21 import converter

from theoria.core import FourPartChord, Progression
from theoria.core.harmony import borrowed_label, borrowed_tones, neapolitan_tones
from theoria.exercises import GENERATORS
from theoria.exercises.realize import item_label, realize_phrase
from theoria.rules import Severity, check_progression
from theoria.rules.schoenberg import check_borrowed, check_neapolitan


def test_borrowed_tones_and_labels():
    pcs, names = borrowed_tones(4, "C")
    assert [names[p] for p in pcs] == ["F", "A-", "C"]
    assert borrowed_label(4, "C") == "iv"
    assert borrowed_label(6, "C") == "♭VI"
    assert item_label(("b", 6), "C") == "♭VI"
    assert item_label("N6", "C") == "♭II6"


def test_neapolitan_tones():
    pcs, names = neapolitan_tones("C")
    assert [names[p] for p in pcs] == ["D-", "F", "A-"]


@pytest.mark.parametrize("key", ["C", "G"])
@pytest.mark.parametrize(
    "plan",
    [
        [1, 4, ("b", 4), 5, 1],
        [1, ("b", 6), ("b", 4), 5, 1],
        [1, ("b", 6), (1, "6/4"), 5, 1],
        [1, "N6", (1, "6/4"), 5, 1],
        [1, "N6", 5, 1],
        [1, ("b", 4), "N6", (1, "6/4"), 5, 1],
    ],
)
def test_borrowed_plans_realize(key, plan):
    chords = realize_phrase(plan, key)
    errors = [
        v
        for v in check_progression(Progression(key=key, chords=tuple(chords)))
        if v.severity == Severity.ERROR
    ]
    assert errors == []


def test_neapolitan_in_minor_realizes():
    chords = realize_phrase([1, "N6", (1, "6/4"), 5, 1], "a")
    assert chords[1].roman == "♭II6"


def test_rising_lowered_sixth_detected():
    iv = FourPartChord("C5", "A-4", "F4", "F3", roman="iv")
    bad = FourPartChord("C5", "A4", "F4", "F3", roman="IV")  # A- rises to A
    ids = {
        v.rule_id for v in check_borrowed(Progression(key="C", chords=(iv, bad)))
    }
    assert "SCH-LOW6" in ids


def test_neapolitan_must_lean_on_cadence():
    i_chord = FourPartChord("C5", "G4", "E4", "C3", roman="I")
    n6 = FourPartChord("D-5", "A-4", "F4", "F2", roman="♭II6")
    wrong = FourPartChord("C5", "A4", "F4", "F3", roman="IV")
    ids = {
        v.rule_id
        for v in check_neapolitan(Progression(key="C", chords=(i_chord, n6, wrong)))
    }
    assert "SCH-NEAP-NEXT" in ids


def test_generators():
    for name, key in (
        ("minor-subdominant", "C"),
        ("neapolitan", "C"),
        ("neapolitan", "a"),
    ):
        a = GENERATORS[name](key=key, items=2, seed=3)
        b = GENERATORS[name](key=key, items=2, seed=3)
        assert a.answer_musicxml == b.answer_musicxml
        answer = converter.parse(a.answer_musicxml)
        assert len(list(answer.recurse().getElementsByClass("Chord"))) >= 8


def test_minor_subdominant_rejects_minor_key():
    with pytest.raises(ValueError):
        GENERATORS["minor-subdominant"](key="a", items=1, seed=1)
