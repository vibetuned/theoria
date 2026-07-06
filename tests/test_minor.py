"""Minor mode: chord qualities, Wendepunkte rules, realization, generators."""

import pytest
from music21 import converter

from theoria.core import FourPartChord, Progression
from theoria.core.harmony import chord_tones, is_minor
from theoria.exercises import GENERATORS
from theoria.exercises.realize import realize_phrase
from theoria.rules import Severity, check_progression
from theoria.rules.schoenberg import check_wendepunkte


def test_minor_chord_qualities():
    # V and VII carry the raised leading tone in A minor
    for degree, expected in ((5, {"E", "G#", "B"}), (7, {"G#", "B", "D"})):
        _, names = chord_tones(degree, "a")
        assert set(names.values()) == expected
    _, names = chord_tones(2, "a", seventh=True)
    assert set(names.values()) == {"B", "D", "F", "A"}  # half-diminished


def test_is_minor():
    assert is_minor("a") and is_minor("e-") and not is_minor("C")


def _wend(chords):
    return {v.rule_id for v in check_wendepunkte(Progression(key="a", chords=chords))}


def test_raised_seventh_must_ascend():
    v = FourPartChord("E5", "B4", "G#4", "E3", roman="V")
    bad = FourPartChord("E5", "C5", "G4", "C3", roman="III")  # G#4 falls to G4
    assert "SCH-WEND-RAISED" in _wend((v, bad))


def test_natural_sixth_must_not_ascend():
    vi = FourPartChord("C5", "A4", "F4", "F3", roman="VI")
    bad = FourPartChord("B4", "G#4", "F#4", "E3", roman="V")  # F4 rises to F#4
    ids = _wend((vi, bad))
    assert "SCH-WEND-NATURAL" in ids


def test_augmented_second_detected():
    iv = FourPartChord("D5", "A4", "F4", "D3", roman="IV")
    v = FourPartChord("E5", "B4", "G#4", "E3", roman="V")  # F4 -> G#4 in alto
    assert "SCH-AUG2" in _wend((iv, v))


def test_wendepunkte_noop_in_major():
    a = FourPartChord("C5", "G4", "E4", "C3", roman="I")
    b = FourPartChord("C5", "A4", "F4", "F3", roman="IV")
    assert check_wendepunkte(Progression(key="C", chords=(a, b))) == []


@pytest.mark.parametrize("key", ["a", "e", "d"])
@pytest.mark.parametrize(
    "plan",
    [
        [1, 4, 5, 1],
        [1, 6, 4, 5, 1],
        [1, (4, "6"), 5, 1],
        [1, 4, (1, "6/4"), 5, 1],
        [1, (2, "7"), (5, "7"), 1],
    ],
)
def test_minor_plans_realize(key, plan):
    chords = realize_phrase(plan, key)
    errors = [
        v
        for v in check_progression(Progression(key=key, chords=tuple(chords)))
        if v.severity == Severity.ERROR
    ]
    assert errors == []


def test_minor_scale_forms_generator():
    exercise = GENERATORS["minor-scale-forms"](key="a", seed=1)
    notes = [
        n.pitch.nameWithOctave
        for n in converter.parse(exercise.answer_musicxml).recurse().notes
    ]
    assert notes[:8] == ["A4", "B4", "C5", "D5", "E5", "F#5", "G#5", "A5"]
    assert notes[8:] == ["A5", "G5", "F5", "E5", "D5", "C5", "B4", "A4"]


def test_minor_generators_valid():
    for name in ("chord-connection", "saetzchen", "seventh-resolution"):
        exercise = GENERATORS[name](key="a", items=6 if name != "seventh-resolution" else 2, seed=1)
        assert "minor" in exercise.title
