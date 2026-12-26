"""Module 17: 'non-harmonic' tones (suspension) and ninth chords."""

from conftest import sonorities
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
    halves = [
        c
        for c in sonorities(exercise.answer_musicxml)
        if c.duration.quarterLength == 2.0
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
    notes = sonorities(exercise.answer_musicxml)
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
    chords = sonorities(exercise.answer_musicxml)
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
    first = sonorities(exercise.answer_musicxml)[0]
    assert first.pitches[0].nameWithOctave == "B-2"
    exercise = GENERATORS["dominant-ninth"](key="a", items=2, seed=1)
    first = sonorities(exercise.answer_musicxml)[0]
    assert [p.nameWithOctave for p in first.pitches] == [
        "E2", "G#3", "D4", "F4",
    ]


# --- the lesson videos' examples (scenes.py) --------------------------------
# Four-part chords are checked by tests/test_scene_examples.py; what the
# Schoenberg checker has no rule for is checked here.

import importlib.util  # noqa: E402
from pathlib import Path  # noqa: E402

from theoria.core.pitches import pitch_class, semitones_between  # noqa: E402

_MODULE = Path(__file__).parent.parent / "courses/harmony-1/modules/17-nonharmonic-tones"
_VOICES = ("bass", "tenor", "alto", "soprano")


def _scenes():
    spec = importlib.util.spec_from_file_location("scenes_module17", _MODULE / "scenes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_lesson_suspensions_are_prepared_and_resolve_by_step():
    for name, (prep, res, voices, pitches) in _scenes().SUSPENSIONS.items():
        for voice, pitch in zip(voices, pitches):
            k = _VOICES.index(voice)
            assert prep[k] == pitch, f"{name}: {voice} not prepared"
            assert 1 <= abs(semitones_between(pitch, res[k])) <= 2, f"{name}: {voice} does not resolve by step"


def test_lesson_suspensions_keep_the_law_of_the_resolution_tone():
    """p. 404: the tone of resolution must not sound together with the
    suspension (the bass excepted, ex. 241); the wrong example breaks it."""
    scenes = _scenes()
    for name, (prep, res, voices, pitches) in scenes.SUSPENSIONS.items():
        late = [_VOICES.index(v) for v in voices]
        struck = scenes.held_over(res, voices, pitches)
        targets = {pitch_class(res[k]) for k in late}
        clash = any(pitch_class(p) in targets for k, p in enumerate(struck) if k not in late and k != 0)
        assert clash == (name == "struck-against"), name


def test_lesson_ninth_chord_is_a_stack_of_thirds():
    scenes = _scenes()
    stack = scenes.NINTH_STACK
    steps = [semitones_between(a, b) % 12 for a, b in zip(stack, stack[1:])]
    assert all(step in (3, 4) for step in steps)  # third over third over G
    assert pitch_class(stack[0]) == pitch_class("G")
    # the four-part form leaves out the fifth and keeps everything else
    fifth = pitch_class(stack[2])
    assert {pitch_class(p) for p in scenes.V9} == {pitch_class(p) for p in stack} - {fifth}
