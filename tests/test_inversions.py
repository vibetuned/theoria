"""Inversion-aware realization and the six-four conventions."""

import pytest
from music21 import converter

from theoria.core import FourPartChord, Progression
from theoria.core.pitches import pitch_class
from theoria.exercises import GENERATORS
from theoria.exercises.realize import realize_phrase, triad_tones
from theoria.rules import Severity, check_progression
from theoria.rules.schoenberg import check_six_four


def _errors(progression):
    return [v for v in check_progression(progression) if v.severity == Severity.ERROR]


@pytest.mark.parametrize("key", ["C", "G", "E-"])
def test_sixth_chord_realization(key):
    chords = realize_phrase([1, (5, 1), 1], key)
    assert _errors(Progression(key=key, chords=tuple(chords))) == []
    v6 = chords[1]
    (root, third, fifth), _ = triad_tones(5, key)
    assert pitch_class(v6.bass) == third  # third in the bass
    assert v6.roman == "V6"
    # bass tone never doubled; root or fifth doubled
    assert sum(1 for p in v6.pitches() if pitch_class(p) == third) == 1
    doubled = {
        pc: sum(1 for p in v6.pitches() if pitch_class(p) == pc)
        for pc in (root, fifth)
    }
    assert sorted(doubled.values()) == [1, 2]


@pytest.mark.parametrize("key", ["C", "G"])
@pytest.mark.parametrize("prep", [4, 6])
def test_cadential_six_four_realization(key, prep):
    chords = realize_phrase([1, prep, (1, 2), 5, 1], key)
    assert _errors(Progression(key=key, chords=tuple(chords))) == []
    six_four, five = chords[2], chords[3]
    (_, _, fifth), _ = triad_tones(1, key)
    assert pitch_class(six_four.bass) == fifth
    assert six_four.roman == "I6/4"
    assert sum(1 for p in six_four.pitches() if pitch_class(p) == fifth) == 2
    assert pitch_class(five.bass) == fifth  # the bass stands still


def test_realize_phrase_rejects_final_six_four():
    with pytest.raises(ValueError):
        realize_phrase([1, 4, (1, 2)], "C")


def test_six_four_rules_golden():
    iv = FourPartChord("C5", "F4", "A3", "F3", roman="IV")
    good = FourPartChord("C5", "G4", "E4", "G3", roman="I6/4")
    v = FourPartChord("B4", "G4", "D4", "G3", roman="V")
    assert check_six_four(Progression(key="C", chords=(iv, good, v))) == []

    # bass not doubled
    undoubled = FourPartChord("C5", "E4", "C4", "G3", roman="I6/4")
    ids = {v_.rule_id for v_ in check_six_four(Progression(key="C", chords=(iv, undoubled, v)))}
    assert "SCH-64-DBL" in ids

    # approached by leap from an unrelated bass
    iii = FourPartChord("B4", "G4", "E4", "E3", roman="III")
    ids = {v_.rule_id for v_ in check_six_four(Progression(key="C", chords=(iii, good, v)))}
    assert "SCH-64-PREP" in ids

    # next chord abandons the bass
    vi = FourPartChord("C5", "A4", "E4", "A2", roman="VI")
    ids = {v_.rule_id for v_ in check_six_four(Progression(key="C", chords=(iv, good, vi)))}
    assert "SCH-64-NEXT" in ids


def test_sixth_chords_generator():
    a = GENERATORS["sixth-chords"](key="C", items=6, seed=2)
    b = GENERATORS["sixth-chords"](key="C", items=6, seed=2)
    assert a.answer_musicxml == b.answer_musicxml
    plan = a.params["plan"]
    assert len(plan) == 6
    inverted = [p for p in plan if isinstance(p, list)]
    assert 1 <= len(inverted) <= 2
    answer = converter.parse(a.answer_musicxml)
    assert len(list(answer.recurse().getElementsByClass("Chord"))) == 6


def test_cadential_six_four_generator():
    exercise = GENERATORS["cadential-six-four"](key="C", items=2, seed=1)
    for plan in exercise.params["plans"]:
        assert plan[2] == [1, 2] and plan[3] == 5
    answer = converter.parse(exercise.answer_musicxml)
    assert len(list(answer.recurse().getElementsByClass("Chord"))) == 10
