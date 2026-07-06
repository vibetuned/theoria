"""Module 11: secondary dominants, the diminished seventh, and their rules."""

import pytest
from music21 import converter

from theoria.core import FourPartChord, Progression
from theoria.core.harmony import chord_tones, secondary_dominant_tones
from theoria.exercises import GENERATORS
from theoria.exercises.generators import _SECDOM_TEMPLATES
from theoria.exercises.realize import item_label, realize_phrase
from theoria.rules import Severity, check_progression
from theoria.rules.schoenberg import check_secondary_dominants, check_seventh_treatment


def test_secondary_dominant_tones():
    pcs, names = secondary_dominant_tones(5, "C", seventh=True)
    assert [names[p] for p in pcs] == ["D", "F#", "A", "C"]
    pcs, names = secondary_dominant_tones(4, "C", seventh=True)
    assert [names[p] for p in pcs] == ["C", "E", "G", "B-"]


def test_dim7_tones_and_labels():
    pcs, names = chord_tones(7, "C", seventh=True)
    assert [names[p] for p in pcs] == ["B", "D", "F", "A-"]
    assert item_label((7, "7"), "C") == "vii°7"  # fully diminished
    assert item_label((2, "7"), "a") == "iiø7"  # half-diminished


@pytest.mark.parametrize("key", ["C", "G", "a"])
def test_secdom_templates_realize(key):
    from theoria.core.harmony import is_minor

    for plan in _SECDOM_TEMPLATES[is_minor(key)]:
        chords = realize_phrase(plan, key)
        errors = [
            v
            for v in check_progression(Progression(key=key, chords=tuple(chords)))
            if v.severity == Severity.ERROR
        ]
        assert errors == []


@pytest.mark.parametrize("key", ["C", "a"])
def test_dim7_enters_free_and_resolves(key):
    chords = realize_phrase([1, (7, "7"), 1, 4, 5, 1], key)
    errors = [
        v
        for v in check_progression(Progression(key=key, chords=tuple(chords)))
        if v.severity == Severity.ERROR
    ]
    assert errors == []


def test_unresolved_secondary_dominant_detected():
    i_chord = FourPartChord("C5", "G4", "E4", "C3", roman="I")
    v_of_ii = FourPartChord("C#5", "A4", "E4", "A2", roman="V/ii")
    wrong = FourPartChord("C5", "G4", "E4", "C3", roman="I")  # not ii
    ids = {
        v.rule_id
        for v in check_secondary_dominants(
            Progression(key="C", chords=(i_chord, v_of_ii, wrong))
        )
    }
    assert "SCH-SECDOM-RES" in ids


def test_falling_artificial_leading_tone_detected():
    v_of_v = FourPartChord("C5", "F#4", "D4", "D3", roman="V7/V")
    bad = FourPartChord("B4", "F4", "D4", "G3", roman="V")  # F# falls to F
    ids = {
        v.rule_id
        for v in check_secondary_dominants(Progression(key="C", chords=(v_of_v, bad)))
    }
    assert "SCH-SECDOM-LT" in ids


def test_dim7_seventh_must_still_fall():
    iv = FourPartChord("C5", "A4", "F4", "F3", roman="IV")
    dim7 = FourPartChord("D5", "A-4", "F4", "B2", roman="vii°7")
    bad = FourPartChord("C5", "A4", "F4", "C3", roman="I")  # A- rises to A
    ids = {
        v.rule_id
        for v in check_seventh_treatment(
            Progression(key="C", chords=(iv, dim7, bad))
        )
    }
    assert "SCH-7-RES" in ids
    assert "SCH-7-PREP" not in ids  # entry is free


def test_generators():
    for name, key in (
        ("secondary-dominants", "C"),
        ("secondary-dominants", "a"),
        ("diminished-seventh", "C"),
        ("diminished-seventh", "a"),
    ):
        a = GENERATORS[name](key=key, items=2, seed=4)
        b = GENERATORS[name](key=key, items=2, seed=4)
        assert a.answer_musicxml == b.answer_musicxml
        answer = converter.parse(a.answer_musicxml)
        assert len(list(answer.recurse().getElementsByClass("Chord"))) >= 8
