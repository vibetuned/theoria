"""Module 17: 'non-harmonic' tones (suspension) and ninth chords."""

from music21 import converter

from theoria.core.harmony import dominant_ninth_tones
from theoria.exercises import GENERATORS


def test_dominant_ninth_spellings():
    pcs, names = dominant_ninth_tones("C")
    assert [names[p] for p in pcs] == ["G", "B", "D", "F", "A"]
    pcs, names = dominant_ninth_tones("a")
    assert [names[p] for p in pcs] == ["E", "G#", "B", "D", "F"]
    pcs, names = dominant_ninth_tones("C", minor_ninth=True)
    assert [names[p] for p in pcs] == ["G", "B", "D", "F", "A-"]


def test_suspension_answer_holds_then_resolves():
    exercise = GENERATORS["suspension"](key="C", items=2, seed=1)
    answer = converter.parse(exercise.answer_musicxml)
    halves = [
        n for n in answer.recurse().notes if n.duration.quarterLength == 2.0
    ]
    assert len(halves) == 4  # two per close
    for held, resolved in zip(halves[::2], halves[1::2]):
        held_names = [p.nameWithOctave for p in held.pitches]
        resolved_names = [p.nameWithOctave for p in resolved.pitches]
        moved = [
            (a, b) for a, b in zip(held_names, resolved_names) if a != b
        ]
        assert len(moved) == 1  # exactly one voice resolves
        a, b = moved[0]
        interval = abs(held.pitches[held_names.index(a)].ps
                       - resolved.pitches[resolved_names.index(b)].ps)
        assert interval in (1.0, 2.0)  # by step


def test_suspension_is_prepared():
    exercise = GENERATORS["suspension"](key="G", items=2, seed=1)
    answer = converter.parse(exercise.answer_musicxml)
    notes = list(answer.recurse().notes)
    for i, n in enumerate(notes):
        if n.duration.quarterLength == 2.0 and i > 0:
            prev = notes[i - 1]
            if prev.duration.quarterLength == 4.0:
                held = set(p.nameWithOctave for p in n.pitches)
                before = set(p.nameWithOctave for p in prev.pitches)
                # the suspended tone stood in the previous chord (same voice)
                assert held & before


def test_suspension_deterministic():
    a = GENERATORS["suspension"](key="a", items=2, seed=2)
    b = GENERATORS["suspension"](key="a", items=2, seed=2)
    assert a.answer_musicxml == b.answer_musicxml


def test_dominant_ninth_generator_resolves_by_the_law():
    exercise = GENERATORS["dominant-ninth"](key="C", items=2, seed=1)
    answer = converter.parse(exercise.answer_musicxml)
    chords = list(answer.recurse().notes)
    assert [p.nameWithOctave for p in chords[0].pitches] in (
        ["G2", "B3", "F4", "A4"],
        ["G2", "B3", "F4", "A-4"],
    )
    assert [p.nameWithOctave for p in chords[1].pitches] == [
        "C3", "C4", "E4", "G4",
    ]
    forms = exercise.params["forms"]
    assert sorted(forms) == ["V9", "Vb9"]  # both dresses in a major key


def test_dominant_ninth_transposes_with_spelling():
    exercise = GENERATORS["dominant-ninth"](key="E-", items=2, seed=1)
    answer = converter.parse(exercise.answer_musicxml)
    first = list(answer.recurse().notes)[0]
    assert first.pitches[0].nameWithOctave == "B-2"
    exercise = GENERATORS["dominant-ninth"](key="a", items=2, seed=1)
    answer = converter.parse(exercise.answer_musicxml)
    first = list(answer.recurse().notes)[0]
    assert [p.nameWithOctave for p in first.pitches] == [
        "E2", "G#3", "D4", "F4",
    ]
