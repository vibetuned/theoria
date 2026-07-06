"""The realizer must produce rule-abiding connections for every common-tone
pair of diatonic degrees, in several keys."""

import pytest

from theoria.core.pitches import pitch_class
from theoria.exercises.realize import (
    connect,
    realize_first_chord,
    triad_tones,
)
from theoria.rules import Severity, check_connection
from theoria.rules.schoenberg import check_chord

COMMON_TONE_PAIRS = [
    (a, b)
    for a in range(1, 7)
    for b in range(1, 7)
    if a != b and (b - a) % 7 in {2, 3, 4, 5}
]


@pytest.mark.parametrize("key", ["C", "G", "E-", "A"])
@pytest.mark.parametrize("pair", COMMON_TONE_PAIRS)
def test_connections_are_rule_abiding(key, pair):
    first = realize_first_chord(pair[0], key)
    second = connect(first, pair[1], key)
    violations = check_chord(second, key) + check_connection(first, second, key)
    errors = [v for v in violations if v.severity == Severity.ERROR]
    assert errors == []
    # root position; root doubled (or the third, the permitted fallback)
    (root, third, _), _ = triad_tones(pair[1], key)
    assert pitch_class(second.bass) == root
    counts = {
        pc: sum(1 for p in second.pitches() if pitch_class(p) == pc)
        for pc in (root, third)
    }
    assert counts[root] == 2 or counts[third] == 2


@pytest.mark.parametrize("key", ["C", "A"])
def test_first_chord_is_valid(key):
    chord = realize_first_chord(1, key)
    assert check_chord(chord, key) == []
    assert pitch_class(chord.bass) == pitch_class(key[0].upper() + key[1:])
