"""Seventh-degree rules (SCH-DIM5-*), the backtracking phrase realizer, and
the vii-resolution generator."""

import pytest
from music21 import converter

from theoria.core import FourPartChord, Progression
from theoria.core.pitches import pitch_class
from theoria.exercises import GENERATORS
from theoria.exercises.realize import realize_phrase
from theoria.rules import Severity, check_progression
from theoria.rules.schoenberg import check_dim5_treatment


def _prog(*chords):
    return Progression(key="C", chords=chords)


def _ids(violations):
    return {v.rule_id for v in violations}


GOOD_IV = FourPartChord("C5", "F4", "A3", "F3", roman="IV")
GOOD_VII = FourPartChord("D5", "F4", "D4", "B2", roman="VII")
GOOD_III = FourPartChord("G5", "E4", "B3", "E3", roman="III")


def test_clean_vii_treatment():
    assert check_dim5_treatment(_prog(GOOD_IV, GOOD_VII, GOOD_III)) == []


def test_unprepared_dim5_detected():
    i_chord = FourPartChord("C5", "G4", "E4", "C3", roman="I")  # no F anywhere
    ids = _ids(check_dim5_treatment(_prog(i_chord, GOOD_VII, GOOD_III)))
    assert "SCH-DIM5-PREP" in ids


def test_unresolved_dim5_detected():
    # after VII, the F-voice (alto) rises instead of falling
    bad_next = FourPartChord("D5", "G4", "D4", "G3", roman="V")
    ids = _ids(check_dim5_treatment(_prog(GOOD_IV, GOOD_VII, bad_next)))
    assert "SCH-DIM5-RES" in ids


def test_vii_at_phrase_end_is_unresolved():
    ids = _ids(check_dim5_treatment(_prog(GOOD_IV, GOOD_VII)))
    assert "SCH-DIM5-RES" in ids


def test_doubled_dim5_detected():
    doubled = FourPartChord("F5", "F4", "D4", "B2", roman="VII")
    ids = _ids(check_dim5_treatment(_prog(GOOD_IV, doubled, GOOD_III)))
    assert "SCH-DIM5-DBL" in ids


@pytest.mark.parametrize("key", ["C", "G", "E-"])
@pytest.mark.parametrize("prep", [2, 4])
def test_realize_phrase_through_vii(key, prep):
    chords = realize_phrase([1, prep, 7, 3, 1], key)
    progression = Progression(key=key, chords=tuple(chords))
    errors = [
        v for v in check_progression(progression) if v.severity == Severity.ERROR
    ]
    assert errors == []
    vii = chords[2]
    # third of VII doubled, root (leading tone) present once
    tonic_pc = pitch_class(key[0].upper() + key[1:])
    leading_pc = (tonic_pc - 1) % 12
    assert sum(1 for p in vii.pitches() if pitch_class(p) == leading_pc) == 1


def test_realize_phrase_rejects_final_vii():
    with pytest.raises(ValueError):
        realize_phrase([1, 4, 7], "C")


def test_vii_resolution_generator():
    a = GENERATORS["vii-resolution"](key="C", items=2, seed=1)
    b = GENERATORS["vii-resolution"](key="C", items=2, seed=1)
    assert a.answer_musicxml == b.answer_musicxml
    answer = converter.parse(a.answer_musicxml)
    chords = list(answer.recurse().getElementsByClass("Chord"))
    assert len(chords) == 10  # 2 phrases x 5 chords
    for plan in a.params["plans"]:
        assert plan[0] == 1 and plan[-1] == 1
        assert plan[2] == 7 and plan[1] in (2, 4) and plan[3] == 3
