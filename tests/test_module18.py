"""Module 18: schematic presentations — book examples, alterations, turning chords."""

from pathlib import Path

import pytest
from music21 import converter

from theoria.core.examples import example_events, example_measures, load_example
from theoria.exercises import GENERATORS

EXAMPLES = (
    Path(__file__).parent.parent
    / "courses/harmony-1/modules/18-schematics/examples"
)


def test_book_example_loads_and_plays():
    xml = load_example(EXAMPLES / "ex287.musicxml")
    events = example_events(xml)
    assert len(events) == 12  # the twelve altered dominant sevenths
    start, pitches, duration = events[0]
    assert start == 0.0
    assert set(pitches) == {"G4", "B4", "D#5", "F5"}  # raised fifth first


def test_example_measures_slices():
    xml = load_example(EXAMPLES / "table-triads.musicxml")
    full = example_events(xml)
    sliced = example_events(example_measures(xml, 1, 8))
    assert 0 < len(sliced) < len(full)


def test_all_shipped_examples_parse():
    files = sorted(EXAMPLES.glob("*.musicxml"))
    assert len(files) == 14
    for path in files:
        events = example_events(load_example(path))
        assert events, f"{path.name} has no playable events"


def test_altered_dominant_spellings():
    exercise = GENERATORS["altered-dominant"](key="C", items=2, seed=1)
    assert sorted(exercise.params["forms"]) == ["V7#5", "V7b5"]
    answer = converter.parse(exercise.answer_musicxml)
    chords = list(answer.recurse().notes)
    spellings = [tuple(p.nameWithOctave for p in c.pitches) for c in chords]
    assert ("G2", "B3", "F4", "D#5") in spellings
    assert ("G2", "B3", "F4", "D-5") in spellings


def test_altered_dominant_minor_uses_flat_five_only():
    exercise = GENERATORS["altered-dominant"](key="a", items=2, seed=1)
    assert set(exercise.params["forms"]) == {"V7b5"}
    answer = converter.parse(exercise.answer_musicxml)
    first = list(answer.recurse().notes)[0]
    assert tuple(p.nameWithOctave for p in first.pitches) == (
        "E2", "G#3", "D4", "B-4",
    )


def test_turning_chord_pun_is_real():
    """The V7 of the home key and the German sixth of the target are the
    same pitch classes — that is the whole drill."""
    exercise = GENERATORS["turning-chord"](key="C", items=1, seed=1)
    assert exercise.params["target"] == "b"
    answer = converter.parse(exercise.answer_musicxml)
    chords = list(answer.recurse().notes)
    assert len(chords) == 13  # 7 home + 6 turned
    v7 = {p.pitchClass for p in chords[2].pitches}
    german = {p.pitchClass for p in chords[9].pitches}
    assert german == {7, 11, 2, 5}  # G, B, D, E# — the G7 sonority respelled
    assert v7 <= german  # the realized V7 may omit its fifth


def test_turning_chord_deterministic_and_major_only():
    a = GENERATORS["turning-chord"](key="G", items=1, seed=2)
    b = GENERATORS["turning-chord"](key="G", items=1, seed=2)
    assert a.answer_musicxml == b.answer_musicxml
    with pytest.raises(ValueError):
        GENERATORS["turning-chord"](key="a", items=1, seed=1)
