"""Module 14: augmented triad, augmented sixths, vagrant connections."""

import pytest
from music21 import converter

from theoria.core import FourPartChord, Progression
from theoria.core.harmony import augmented_sixth_tones, augmented_triad_tones
from theoria.exercises import GENERATORS
from theoria.exercises.realize import item_label, realize_phrase
from theoria.rules import Severity, check_progression
from theoria.rules.schoenberg import check_augmented_sixth


def test_tones():
    pcs, names = augmented_sixth_tones("aug6", "C")
    assert [names[p] for p in pcs] == ["A-", "C", "F#"]
    pcs, names = augmented_sixth_tones("aug6/5", "C")
    assert [names[p] for p in pcs] == ["A-", "C", "E-", "F#"]
    pcs, names = augmented_sixth_tones("aug4/3", "a")
    assert [names[p] for p in pcs] == ["F", "A", "B", "D#"]
    pcs, names = augmented_triad_tones("a")
    assert [names[p] for p in pcs] == ["C", "E", "G#"]
    assert item_label("aug6/5", "C") == "aug6/5"
    assert item_label("III+", "a") == "III+"


def test_augmented_triad_major_rejected():
    with pytest.raises(ValueError):
        augmented_triad_tones("C")


@pytest.mark.parametrize("key", ["C", "a"])
@pytest.mark.parametrize(
    "plan",
    [
        [1, "aug6", 5, 1],
        [1, "aug6/5", (1, "6/4"), 5, 1],
        [1, "aug4/3", 5, 1],
    ],
)
def test_aug6_plans_realize(key, plan):
    chords = realize_phrase(plan, key)
    errors = [
        v
        for v in check_progression(Progression(key=key, chords=tuple(chords)))
        if v.severity == Severity.ERROR
    ]
    assert errors == []


def test_aug_triad_plan_realizes():
    chords = realize_phrase([1, "III+", 6, 4, 5, 1], "a")
    errors = [
        v
        for v in check_progression(Progression(key="a", chords=tuple(chords)))
        if v.severity == Severity.ERROR
    ]
    assert errors == []
    assert chords[1].roman == "III+"


def test_german_must_pass_through_six_four():
    i_chord = FourPartChord("C5", "G4", "E4", "C3", roman="I")
    german = FourPartChord("C5", "F#4", "E-4", "A-2", roman="aug6/5")
    direct_v = FourPartChord("D5", "G4", "B3", "G2", roman="V")
    ids = {
        v.rule_id
        for v in check_augmented_sixth(
            Progression(key="C", chords=(i_chord, german, direct_v))
        )
    }
    assert "SCH-AUG6-NEXT" in ids


def test_aug6_bass_must_fall_semitone():
    i_chord = FourPartChord("C5", "G4", "E4", "C3", roman="I")
    italian = FourPartChord("C5", "F#4", "C4", "A-2", roman="aug6")
    wrong = FourPartChord("C5", "G4", "E4", "C3", roman="I")  # bass leaps
    ids = {
        v.rule_id
        for v in check_augmented_sixth(
            Progression(key="C", chords=(i_chord, italian, wrong))
        )
    }
    assert "SCH-AUG6-BASS" in ids


def test_generators():
    for name, key in (
        ("augmented-sixth", "C"),
        ("augmented-sixth", "a"),
        ("augmented-triad", "a"),
    ):
        a = GENERATORS[name](key=key, items=2, seed=5)
        b = GENERATORS[name](key=key, items=2, seed=5)
        assert a.answer_musicxml == b.answer_musicxml
        answer = converter.parse(a.answer_musicxml)
        assert len(list(answer.recurse().getElementsByClass("Chord"))) >= 8


def test_augmented_triad_rejects_major():
    with pytest.raises(ValueError):
        GENERATORS["augmented-triad"](key="C", items=1, seed=1)
