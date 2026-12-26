"""Module 19: the whole-tone scale, its chords, and the fourth chords."""

import importlib.util
from pathlib import Path

from conftest import sonorities
from theoria.core.examples import example_events, load_example
from theoria.core.spelling import midi_number
from theoria.exercises import GENERATORS

MODULE = Path(__file__).parent.parent / "courses/harmony-1/modules/19-whole-tone"
EXAMPLES = MODULE / "examples"

WHOLE_TONE_PCS = {7, 9, 11, 1, 3, 5}  # the scale on G


def test_whole_tone_dominant_has_all_six_tones():
    exercise = GENERATORS["whole-tone-dominant"](key="C", items=2, seed=1)
    chords = sonorities(exercise.answer_musicxml)
    wt = {p.pitchClass for p in chords[0].pitches}
    assert wt == WHOLE_TONE_PCS
    assert sorted(exercise.params["forms"]) == ["to I", "to i"]


def test_whole_tone_dominant_resolves_strictly():
    exercise = GENERATORS["whole-tone-dominant"](key="C", items=2, seed=1)
    chords = sonorities(exercise.answer_musicxml)
    wt, tonic = chords[0], chords[1]
    steps = [
        abs(a.ps - b.ps) for a, b in zip(wt.pitches[1:], tonic.pitches[1:])
    ]
    assert all(step <= 2 for step in steps)  # semitone steps or holds
    assert abs(wt.pitches[0].ps - tonic.pitches[0].ps) == 7  # the bass's fifth


def test_whole_tone_dominant_minor_keys_transpose():
    exercise = GENERATORS["whole-tone-dominant"](key="a", items=1, seed=1)
    chords = sonorities(exercise.answer_musicxml)
    assert chords[0].pitches[0].name == "E"  # dominant of a
    assert chords[1].pitches[0].nameWithOctave == "A2"


def test_quartal_stacks_are_perfect_fourths():
    exercise = GENERATORS["quartal-spelling"](key="C", items=6, seed=1)
    sizes = []
    for chord in sonorities(exercise.answer_musicxml):
        pitches = sorted(chord.pitches, key=lambda p: p.ps)
        sizes.append(len(pitches))
        for low, high in zip(pitches, pitches[1:]):
            assert high.ps - low.ps == 5  # a perfect fourth
    assert sorted(set(sizes)) == [3, 4, 5, 6]
    again = GENERATORS["quartal-spelling"](key="C", items=6, seed=1)
    assert again.answer_musicxml == exercise.answer_musicxml


def test_shipped_examples_play():
    files = sorted(EXAMPLES.glob("*.musicxml"))
    # the 11 OMR files + ex328-pastoral, a hand transcription checked
    # against the scan (the OMR horns.musicxml garbles bar 4)
    assert len(files) == 12
    for path in files:
        assert example_events(load_example(path)), f"{path.name} silent"


# --- the lesson videos' material (five-, six- and twelve-tone chords are
# beyond the four-part checker of tests/test_scene_examples.py) ----------


def _scenes():
    spec = importlib.util.spec_from_file_location("scenes_19_whole_tone", MODULE / "scenes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _pcs(pitches):
    return {midi_number(p) % 12 for p in pitches}


def _steps(pitches):
    midis = [midi_number(p) for p in pitches]
    return [b - a for a, b in zip(midis, midis[1:])]


WT_C = {0, 2, 4, 6, 8, 10}
WT_G = {7, 9, 11, 1, 3, 5}


def test_whole_tone_scales_are_whole_steps():
    m = _scenes()
    for scale in (m.WHOLE_TONE_C, m.SCALE_ON_D, m.SCALE_ON_EB, m.SCALE_ON_E, m.WHOLE_TONE_G):
        assert set(_steps(scale)) == {2}
    assert _pcs(m.WHOLE_TONE_C) == _pcs(m.SCALE_ON_D) == _pcs(m.SCALE_ON_E) == WT_C
    assert _pcs(m.SCALE_ON_EB) == set(range(12)) - WT_C  # the other scale


def test_augmented_triad_halved_by_passing_tones():
    m = _scenes()
    assert _steps(m.AUG_TRIAD) == [4, 4]
    assert set(_steps(m.AUG_MELODY)) == {2}
    chord_tones = [p for i, p in enumerate(m.AUG_MELODY) if i not in m.PASSING]
    assert _pcs(chord_tones) == _pcs(m.AUG_TRIAD)


def test_five_part_chord_is_five_of_six_whole_tones():
    m = _scenes()
    assert _pcs(m.FIVE_PART) < WT_G and len(_pcs(m.FIVE_PART)) == 5
    assert WT_G - _pcs(m.FIVE_PART) == {1}  # C sharp, the missing tone
    assert m.WHOLE_TONE_G[m.MISSING] == "C#5"
    assert _pcs(m.WHOLE_TONE_G) == WT_G


def test_like_to_like_keeps_the_same_tones():
    m = _scenes()
    figures = [p for p in m.FIGURES if p]
    assert _pcs(figures) == _pcs(m.CLOSE_SCALE) == _pcs(m.CLUSTER) == WT_C


def test_six_part_chord_alters_the_fifth_both_ways_and_resolves_strictly():
    m = _scenes()
    changed = [(a, b) for a, b in zip(m.NINTH_DOUBLED, m.SIX_PART) if a != b]
    assert changed == [("D4", "D-4"), ("D5", "D#5")]
    assert _pcs(m.SIX_PART) == WT_G
    moves = [midi_number(b) - midi_number(a) for a, b in zip(m.SIX_PART, m.SIX_RESOLUTION)]
    assert moves[0] == -7  # the bass: root to tonic
    assert all(-2 <= d <= 1 for d in moves[1:])
    assert _pcs(m.SIX_RESOLUTION) == {0, 4, 7}


def test_six_doors_are_one_chord_six_resolutions():
    m = _scenes()
    targets = set()
    for root, chord, resolution, _ in m.SIX_DOORS:
        assert _pcs(chord) == WT_G
        assert midi_number(chord[0]) % 12 == midi_number(root + "4") % 12
        moves = [midi_number(b) - midi_number(a) for a, b in zip(chord, resolution)]
        assert moves[0] in (-7, 5)
        assert all(-2 <= d <= 1 for d in moves[1:])
        tonic = midi_number(resolution[0]) % 12
        assert _pcs(resolution) == {tonic, (tonic + 4) % 12, (tonic + 7) % 12}  # major
        assert tonic == (midi_number(chord[0]) + 5) % 12
        targets.add(tonic)
    assert len(targets) == 6


def test_fourth_stacks_are_perfect_fourths():
    m = _scenes()
    for stack in m.QUARTAL_STACKS:
        assert set(_steps(stack)) == {5}
    assert [len(s) for s in m.QUARTAL_STACKS] == [3, 4, 5, 6]
    assert midi_number(m.QUARTAL[-1]) - midi_number(m.QUARTAL[0]) == 25  # minor ninth (+2 octaves)
    assert set(_steps(m.TWELVE_FOURTHS)) == {5}
    assert _pcs(m.TWELVE_FOURTHS) == set(range(12)) == _pcs(m.CHROMATIC_CLUSTER)


def test_pastoral_events_match_the_transcription():
    m = _scenes()
    xml = load_example(EXAMPLES / m.PASTORAL_XML)
    melody = [p for _, p, _ in m.PASTORAL_MELODY]
    tops = []
    for start, pitches, _ in example_events(xml):
        treble = [p for p in pitches if midi_number(p) >= 60]
        tops.append(tuple(treble) if len(treble) > 1 else treble[0])
    assert tops == [tuple(p) if isinstance(p, tuple) else p for p in melody]
