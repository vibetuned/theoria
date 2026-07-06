"""Seventh-chord realization, rules, and generators."""

import pytest
from music21 import converter

from theoria.core import FourPartChord, Progression
from theoria.core.harmony import chord_tones
from theoria.core.pitches import pitch_class
from theoria.exercises import GENERATORS
from theoria.exercises.realize import realize_phrase
from theoria.rules import Severity, check_progression
from theoria.rules.schoenberg import check_seventh_treatment


def _errors(chords, key="C"):
    return [
        v
        for v in check_progression(Progression(key=key, chords=tuple(chords)))
        if v.severity == Severity.ERROR
    ]


@pytest.mark.parametrize("key", ["C", "G", "E-"])
@pytest.mark.parametrize(
    "plan",
    [
        [1, 4, (5, "7"), 1],
        [1, (2, "7"), 5, 1],
        [1, (2, "6/5"), 5, 1],
        [1, 4, (5, "4/3"), 1],
        [1, 4, (5, "2"), (1, "6"), 5, 1],
        [1, (6, "7"), (2, "7"), (5, "7"), 1],
    ],
)
def test_seventh_plans_realize(key, plan):
    chords = realize_phrase(plan, key)
    assert _errors(chords, key) == []


def test_v2_bass_is_the_seventh_and_falls():
    chords = realize_phrase([1, 4, (5, "2"), (1, "6")], "C")
    v2, i6 = chords[2], chords[3]
    pcs, _ = chord_tones(5, "C", seventh=True)
    assert pitch_class(v2.bass) == pcs[3]  # the seventh lies in the bass
    assert v2.roman == "V2"
    assert i6.roman == "I6"


def test_chain_alternates_complete_and_incomplete():
    chords = realize_phrase([1, (6, "7"), (2, "7"), (5, "7"), 1], "C")
    sevenths = chords[1:4]
    complete = [len({pitch_class(p) for p in c.pitches()}) == 4 for c in sevenths]
    assert not all(complete)  # at least one chord drops its fifth
    assert any(complete)


def test_unprepared_seventh_detected():
    i_chord = FourPartChord("C5", "G4", "E4", "C3", roman="I")
    v7 = FourPartChord("B4", "F4", "D4", "G3", roman="V7")  # F from nowhere
    i2 = FourPartChord("C5", "E4", "C4", "C3", roman="I")
    ids = {
        v.rule_id
        for v in check_seventh_treatment(
            Progression(key="C", chords=(i_chord, v7, i2))
        )
    }
    assert "SCH-7-PREP" in ids


def test_unresolved_seventh_detected():
    iv = FourPartChord("C5", "A4", "F4", "F3", roman="IV")
    v7 = FourPartChord("B4", "F4", "D4", "G3", roman="V7")
    bad = FourPartChord("C5", "G4", "E4", "C3", roman="I")  # F4 -> G4 rises
    ids = {
        v.rule_id
        for v in check_seventh_treatment(Progression(key="C", chords=(iv, v7, bad)))
    }
    assert "SCH-7-RES" in ids


def test_generators_deterministic_and_valid():
    for name, chords_expected in (
        ("seventh-resolution", None),
        ("seventh-inversions", None),
        ("seventh-chains", None),
    ):
        a = GENERATORS[name](key="C", items=2, seed=3)
        b = GENERATORS[name](key="C", items=2, seed=3)
        assert a.answer_musicxml == b.answer_musicxml
        answer = converter.parse(a.answer_musicxml)
        assert len(list(answer.recurse().getElementsByClass("Chord"))) >= 8
