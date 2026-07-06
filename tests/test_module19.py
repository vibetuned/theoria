"""Module 19: the whole-tone scale, its chords, and the fourth chords."""

from pathlib import Path

from music21 import converter

from theoria.core.examples import example_events, load_example
from theoria.exercises import GENERATORS

EXAMPLES = (
    Path(__file__).parent.parent
    / "courses/harmony-1/modules/19-whole-tone/examples"
)

WHOLE_TONE_PCS = {7, 9, 11, 1, 3, 5}  # the scale on G


def test_whole_tone_dominant_has_all_six_tones():
    exercise = GENERATORS["whole-tone-dominant"](key="C", items=2, seed=1)
    answer = converter.parse(exercise.answer_musicxml)
    chords = list(answer.recurse().notes)
    wt = {p.pitchClass for p in chords[0].pitches}
    assert wt == WHOLE_TONE_PCS
    assert sorted(exercise.params["forms"]) == ["to I", "to i"]


def test_whole_tone_dominant_resolves_strictly():
    exercise = GENERATORS["whole-tone-dominant"](key="C", items=2, seed=1)
    answer = converter.parse(exercise.answer_musicxml)
    chords = list(answer.recurse().notes)
    wt, tonic = chords[0], chords[1]
    steps = [
        abs(a.ps - b.ps) for a, b in zip(wt.pitches[1:], tonic.pitches[1:])
    ]
    assert all(step <= 2 for step in steps)  # semitone steps or holds
    assert abs(wt.pitches[0].ps - tonic.pitches[0].ps) == 7  # the bass's fifth


def test_whole_tone_dominant_minor_keys_transpose():
    exercise = GENERATORS["whole-tone-dominant"](key="a", items=1, seed=1)
    answer = converter.parse(exercise.answer_musicxml)
    chords = list(answer.recurse().notes)
    assert chords[0].pitches[0].name == "E"  # dominant of a
    assert chords[1].pitches[0].nameWithOctave == "A2"


def test_quartal_stacks_are_perfect_fourths():
    exercise = GENERATORS["quartal-spelling"](key="C", items=6, seed=1)
    answer = converter.parse(exercise.answer_musicxml)
    sizes = []
    for chord in answer.recurse().notes:
        pitches = sorted(chord.pitches, key=lambda p: p.ps)
        sizes.append(len(pitches))
        for low, high in zip(pitches, pitches[1:]):
            assert high.ps - low.ps == 5  # a perfect fourth
    assert sorted(set(sizes)) == [3, 4, 5, 6]
    again = GENERATORS["quartal-spelling"](key="C", items=6, seed=1)
    assert again.answer_musicxml == exercise.answer_musicxml


def test_shipped_examples_play():
    files = sorted(EXAMPLES.glob("*.musicxml"))
    assert len(files) == 11
    for path in files:
        assert example_events(load_example(path)), f"{path.name} silent"
