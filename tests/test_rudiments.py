"""Beginner courses rudiments-1 (Gardner) and notation-1 (Gehrkens):
build-type generators, the book plates they cite, and the first modules."""

import pytest
from music21 import interval as m21_interval
from music21 import pitch as m21_pitch
from music21 import scale as m21_scale

from conftest import sonorities
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.rudiments import (
    _CADENCES,
    _CHORD_QUALITIES,
    _MAJOR_TONICS,
    _MINOR_TONICS,
    GARDNER_BOOK,
    _book_pitches,
    _scale_label,
)
from theoria.exercises.slots import count_slots
from theoria.paths import COURSES_DIR

MODULE_R2 = COURSES_DIR / "rudiments-1" / "modules" / "02-major-scales"
MODULE_N4 = COURSES_DIR / "notation-1" / "modules" / "04-scales-and-keys"
BEGINNER_COURSES = (("rudiments-1", 6), ("notation-1", 8))


def _names(pitches):
    return [m21_pitch.Pitch(p).name for p in pitches]


def test_book_assets_are_present():
    assert (GARDNER_BOOK / "scale_of_c.musicxml").exists()
    assert len(list(GARDNER_BOOK.glob("scale_of_*_harmonic.musicxml"))) == 15
    majors = [
        p
        for p in GARDNER_BOOK.glob("scale_of_*.musicxml")
        if not p.stem.endswith("_harmonic")
    ]
    assert len(majors) == 15
    notation_book = COURSES_DIR / "notation-1" / "assets" / "book"
    assert (notation_book / "scales.musicxml").exists()
    assert (notation_book / "minor.musicxml").exists()


def test_scale_labels_read_from_file_names():
    assert _scale_label("scale_of_c") == "C"
    assert _scale_label("scale_of_b_flat") == "Bb"
    assert _scale_label("scale_of_f_sharp") == "F#"
    assert _scale_label("scale_of_e_flat_harmonic") == "Eb"


def _plate_tonic(stem: str) -> str:
    return _scale_label(stem).replace("b", "-") if len(_scale_label(stem)) > 1 else _scale_label(stem)


@pytest.mark.parametrize(
    "plate",
    sorted(p.stem for p in GARDNER_BOOK.glob("scale_of_*.musicxml")),
)
def test_book_scale_plates_agree_with_theory(plate):
    """The plates are the lesson material and the citation; theory is the
    answer key. They must agree note for note (this caught the B-major
    plate's D/A naturals and music21 dropping ♮♯ sharps on the descents)."""
    tonic = _plate_tonic(plate)
    pitches = _book_pitches(plate)
    first = pitches[0]
    top = m21_pitch.Pitch(first).transpose("P8").nameWithOctave
    if plate.endswith("_harmonic"):
        tonic = tonic.lower()
        harmonic = m21_scale.HarmonicMinorScale(tonic).getPitches(first, top)
        melodic = m21_scale.MelodicMinorScale(tonic).getPitches(first, top)
        natural = m21_scale.MinorScale(tonic).getPitches(first, top)[::-1]
        assert _names(pitches[0:8]) == [p.name for p in harmonic]
        assert _names(pitches[8:16]) == [p.name for p in melodic]
        assert _names(pitches[16:24]) == [p.name for p in natural]
    else:
        assert _names(pitches[:8]) == [
            p.name for p in m21_scale.MajorScale(tonic).getPitches(first, top)
        ]


def _lines(answer_xml):
    """The treble-staff notes of a scale sheet, in order."""
    return [p.nameWithOctave for chord in sonorities(answer_xml) for p in chord.pitches]


def test_scale_writing_answers_are_the_major_scales():
    ex = GENERATORS["scale-writing"](items=3, seed=1, tonics=["B", "B-", "F#"])
    assert ex == GENERATORS["scale-writing"](items=3, seed=1, tonics=["B", "B-", "F#"])
    notes = _lines(ex.answer_musicxml)
    assert len(notes) == 24
    for i, tonic in enumerate(ex.params["tonics"]):
        line = notes[i * 8 : i * 8 + 8]
        expected = m21_scale.MajorScale(tonic).getPitches(line[0], line[-1])
        assert line == [p.nameWithOctave for p in expected]
    # B major is B C# D# E F# G# A# B (the plate once said D and A)
    b = ex.params["tonics"].index("B")
    assert _names(notes[b * 8 : b * 8 + 8]) == ["B", "C#", "D#", "E", "F#", "G#", "A#", "B"]


def test_harmonic_scale_writing_is_one_octave_ascending():
    ex = GENERATORS["harmonic-scale-writing"](items=3, seed=1, tonics=["g#", "a#", "d#"])
    notes = _lines(ex.answer_musicxml)
    assert len(notes) == 24  # harmonic form only, as the instructions say
    for i, tonic in enumerate(ex.params["tonics"]):
        line = notes[i * 8 : i * 8 + 8]
        expected = m21_scale.HarmonicMinorScale(tonic).getPitches(line[0], line[-1])
        assert line == [p.nameWithOctave for p in expected]
    assert count_slots(ex.worksheet_musicxml, ex.answer_musicxml) == 21


def test_scale_registers_stay_near_the_treble_staff():
    for tonic in _MAJOR_TONICS:
        ex = GENERATORS["scale-steps"](items=1, seed=1, tonics=[tonic])
        notes = [m21_pitch.Pitch(p) for p in _lines(ex.answer_musicxml)]
        assert m21_pitch.Pitch("B-3").ps <= min(n.ps for n in notes)
        assert max(n.ps for n in notes) <= m21_pitch.Pitch("C6").ps
    for tonic in _MINOR_TONICS:
        ex = GENERATORS["minor-scale-steps"](items=1, seed=1, tonics=[tonic])
        assert len(_lines(ex.answer_musicxml)) == 24  # three forms


@pytest.mark.parametrize("group", ["normal", "minor", "derivative"])
def test_interval_building_answers_are_the_named_intervals(group):
    ex = GENERATORS["interval-building"](items=6, seed=1, group=group)
    assert ex == GENERATORS["interval-building"](items=6, seed=1, group=group)
    answers = sonorities(ex.answer_musicxml)
    assert len(answers) == 6
    for chord, (lower, name, upper) in zip(answers, ex.params["intervals"]):
        low, high = chord.pitches
        assert (low.nameWithOctave, high.nameWithOctave) == (lower, upper)
        assert m21_interval.Interval(low, high).directedName == name
    # one note to play per measure, and every measure is answerable
    assert count_slots(ex.worksheet_musicxml, ex.answer_musicxml) == 6


@pytest.mark.parametrize("group", ["major-minor", "triads", "sevenths"])
def test_chord_building_answers_stack_the_named_thirds(group):
    ex = GENERATORS["chord-building"](items=6, seed=2, group=group)
    answers = sonorities(ex.answer_musicxml)
    for chord, (root, quality, tones) in zip(answers, ex.params["chords"]):
        assert [p.nameWithOctave for p in chord.pitches] == tones
        assert chord.root().nameWithOctave == root
        assert len(tones) == 1 + len(_CHORD_QUALITIES[quality][1])  # no doublings
    assert count_slots(ex.worksheet_musicxml, ex.answer_musicxml) == len(answers)


def test_chord_qualities_are_what_their_labels_say():
    common = {
        "major": "major triad",
        "minor": "minor triad",
        "diminished": "diminished triad",
        "augmented": "augmented triad",
        "dominant-seventh": "dominant seventh chord",
        "minor-seventh": "minor seventh chord",
        "half-diminished-seventh": "half-diminished seventh chord",
        "diminished-seventh": "diminished seventh chord",
    }
    for group in ("triads", "sevenths"):
        ex = GENERATORS["chord-building"](items=8, seed=3, group=group)
        for chord, (_, quality, _) in zip(sonorities(ex.answer_musicxml), ex.params["chords"]):
            assert chord.commonName == common[quality]


def test_cadence_voicings_are_clean():
    """No parallel fifths/octaves in the four cadence templates."""
    for kind, ((_, up1, b1), (_, up2, b2)) in _CADENCES.items():
        first = [m21_pitch.Pitch(p) for p in (b1, *up1)]
        second = [m21_pitch.Pitch(p) for p in (b2, *up2)]
        for i in range(4):
            for j in range(i + 1, 4):
                a = m21_interval.Interval(first[i], first[j]).semitones % 12
                b = m21_interval.Interval(second[i], second[j]).semitones % 12
                moved = first[i] != second[i] or first[j] != second[j]
                assert not (moved and a == b and a in (0, 7)), (kind, i, j)


@pytest.mark.parametrize("key", ["C", "G", "F", "D"])
def test_cadence_bass_asks_for_one_bass_note_per_cadence(key):
    ex = GENERATORS["cadence-bass"](key=key, items=4, seed=1)
    assert {kind for kind, _, _ in ex.params["cadences"]} == set(_CADENCES)
    assert count_slots(ex.worksheet_musicxml, ex.answer_musicxml) == 4
    answers = sonorities(ex.answer_musicxml)
    tonic = m21_pitch.Pitch(key)
    final_roots = {"authentic": 0, "plagal": 0, "half": 7, "deceptive": 9}
    for i, (kind, _, _) in enumerate(ex.params["cadences"]):
        last = answers[2 * i + 1]
        assert (last.bass().pitchClass - tonic.pitchClass) % 12 == final_roots[kind]
        assert last.bass().octave <= 3  # bass staff
        assert min(p.ps for p in last.pitches[1:]) >= m21_pitch.Pitch("C4").ps


def test_beginner_sheets_are_short():
    """A beginner sheet holds at most ~21 notes to enter: the old 315-slot
    minor-scale sheet is what this guards against."""
    for course, _ in BEGINNER_COURSES:
        for module_dir in sorted((COURSES_DIR / course / "modules").iterdir()):
            module = load_module(module_dir)
            for config in module.exercises:
                for seed in config.seeds:
                    ex = GENERATORS[config.type](
                        key=config.key, items=config.items, seed=seed, **config.params
                    )
                    slots = count_slots(ex.worksheet_musicxml, ex.answer_musicxml)
                    assert 1 <= slots <= 21, (module_dir.name, ex.id, slots)


def test_all_modules_of_both_courses_build(tmp_path):
    for course, expected in BEGINNER_COURSES:
        modules = sorted((COURSES_DIR / course / "modules").iterdir())
        assert len(modules) == expected, course
        for module_dir in modules:
            module = load_module(module_dir)
            assert module.lessons, module_dir.name
            out = build_module(module_dir, skip_videos=True, out_root=tmp_path)
            built = sorted((out / "exercises").rglob("exercise.yaml")) if module.exercises else []
            assert len(built) == sum(len(c.seeds) for c in module.exercises), module_dir.name


def test_modules_load_and_build(tmp_path):
    module = load_module(MODULE_R2)
    assert module.course_slug == "rudiments-1"
    out = build_module(MODULE_R2, skip_videos=True, out_root=tmp_path)
    assert len(sorted((out / "exercises").rglob("exercise.yaml"))) == 5
    # a rebuild never leaves artifacts of removed configs behind
    stale = out / "exercises" / "scale-writing" / "stale-id"
    stale.mkdir(parents=True)
    build_module(MODULE_R2, skip_videos=True, out_root=tmp_path)
    assert not stale.exists()

    module = load_module(MODULE_N4)
    assert module.course_slug == "notation-1"
    out = build_module(MODULE_N4, skip_videos=True, out_root=tmp_path)
    assert len(sorted((out / "exercises").rglob("exercise.yaml"))) == 9


def test_scene_plates_engrave():
    from theoria.core.examples import example_measures, load_example
    from theoria.notation import engrave

    xml = load_example(GARDNER_BOOK / "scale_of_c.musicxml")
    svg, timemap = engrave.render_svg(xml)
    assert timemap
    notation_book = COURSES_DIR / "notation-1" / "assets" / "book"
    sliced = example_measures(load_example(notation_book / "scales.musicxml"), 1, 2)
    svg, _ = engrave.render_svg(sliced)
    assert svg
