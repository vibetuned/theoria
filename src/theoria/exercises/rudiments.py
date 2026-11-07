"""Seeded exercise generators for the beginner courses rudiments-1
(Gardner, Essentials of Music Theory) and notation-1 (Gehrkens, Music
Notation and Terminology).

These courses come BEFORE elementary-1: no voice-leading rule engine at
all. The Gardner generators are file-driven — the book ships its examples
as curated MusicXML under `courses/rudiments-1/assets/book/`, so the
answer keys ARE the book's own notes (every scale, interval, and triad).
The Gehrkens generators build the little they need from music21 scales.
"""

from __future__ import annotations

import random
import re
from pathlib import Path

from music21 import converter
from music21 import expressions as m21_expressions
from music21 import note as m21_note
from music21 import pitch as m21_pitch
from music21 import scale as m21_scale
from music21 import stream as m21_stream

from theoria.exercises.generators import _key_name, _measure, _measure_pair, _score
from theoria.exercises.model import Exercise, SourceRef
from theoria.paths import COURSES_DIR
from theoria.rules.model import ESSENTIALS_1912, NOTATION_1914

GARDNER_BOOK = COURSES_DIR / "rudiments-1" / "assets" / "book"
GARDNER_SCAN_URL = "https://archive.org/details/essentialsofmusi00gard"
GEHRKENS_SCAN_URL = "https://archive.org/details/musicnotationter00gehr"


def _gardner_source(pages: str, note: str) -> SourceRef:
    return SourceRef(
        work=ESSENTIALS_1912, pages=pages, url=GARDNER_SCAN_URL, note=note
    )


def _gehrkens_source(pages: str, note: str) -> SourceRef:
    return SourceRef(
        work=NOTATION_1914, pages=pages, url=GEHRKENS_SCAN_URL, note=note
    )


def _book_pitches(name: str) -> list[str]:
    """The pitches of a book file, in order (single line assumed)."""
    score = converter.parse(GARDNER_BOOK / f"{name}.musicxml")
    return [
        p.nameWithOctave
        for element in score.chordify().flatten().notes
        for p in element.pitches
    ]


def _melody_measures(number: int, label: str, pitches, key: str, given: int = 0):
    """Consecutive 4/4 measures of quarter notes for a melodic line (a
    scale, an interval pair): pitches None-padded to a multiple of 4;
    `given` leading notes are written, the rest rest (worksheet form uses
    given < len, the answer given = len). Returns a list of measure
    pairs."""
    measures = []
    chunk = 4
    total = ((len(pitches) + chunk - 1) // chunk) * chunk
    for start in range(0, total, chunk):
        treble, bass = _measure_pair(number, key)
        if start == 0:
            treble.insert(0, m21_expressions.TextExpression(label))
        line = m21_stream.Voice()
        for i in range(start, start + chunk):
            if i < len(pitches) and i < given:
                line.append(m21_note.Note(pitches[i], quarterLength=1.0))
            else:
                line.append(m21_note.Rest(quarterLength=1.0))
        treble.insert(0, line)
        bass.append(m21_note.Rest(quarterLength=4.0))
        measures.append((treble, bass))
        number += 1
    return measures, number


# ---------------------------------------------------------------------------
# Gardner ch. II: the theory of scales — answers straight from the book


def _scale_files(harmonic: bool) -> list[str]:
    pattern = "scale_of_*_harmonic" if harmonic else "scale_of_*"
    names = sorted(p.stem for p in GARDNER_BOOK.glob(f"{pattern}.musicxml"))
    if not harmonic:
        names = [n for n in names if not n.endswith("_harmonic")]
    return names


def _scale_label(name: str) -> str:
    tonic = (
        name.removeprefix("scale_of_")
        .removesuffix("_harmonic")
        .replace("_flat", "b")
        .replace("_sharp", "#")
        .upper()
        .replace("B", "b")  # fix case: 'a_flat' -> 'Ab'
    )
    # the tonic letter itself must stay upper-case
    tonic = tonic[0].upper() + tonic[1:]
    return tonic


def scale_writing(key: str = "C", items: int = 6, seed: int = 1) -> Exercise:
    """Write the major scales, one octave ascending (Gardner ch. II) —
    the answer key is the book's own plate for each key."""
    rng = random.Random(seed)
    names = _scale_files(harmonic=False)
    picks = rng.sample(names, k=min(items, len(names)))
    worksheet, answer, number = [], [], 1
    chosen = []
    for name in picks:
        pitches = _book_pitches(name)
        chosen.append(name)
        label = f"{_scale_label(name)} major"
        given, number_w = _melody_measures(number, label, pitches, "C", given=1)
        full, number = _melody_measures(number, label, pitches, "C", given=len(pitches))
        worksheet += given
        answer += full
    return Exercise(
        id=f"scale-writing-s{seed}-n{items}",
        type="scale-writing",
        title="Write the major scales",
        instructions=(
            "The tonic is given. Write the rest of the scale, one octave "
            "ascending, adding the accidentals the key demands: whole "
            "steps everywhere except the half steps from the third to the "
            "fourth degree and from the seventh to the eighth."
        ),
        key=key,
        seed=seed,
        params={"items": items, "scales": chosen},
        sources=[
            _gardner_source("21-36", "The theory of scales, ch. II — the book's own scale plates"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def harmonic_scale_writing(key: str = "C", items: int = 6, seed: int = 1) -> Exercise:
    """Write the harmonic minor scales (Gardner ch. II) — the answer key is
    the book's own plate for each key."""
    rng = random.Random(seed)
    names = _scale_files(harmonic=True)
    picks = rng.sample(names, k=min(items, len(names)))
    worksheet, answer, number = [], [], 1
    chosen = []
    for name in picks:
        pitches = _book_pitches(name)
        chosen.append(name)
        label = f"{_scale_label(name)} minor (harmonic)"
        given, _ = _melody_measures(number, label, pitches, "C", given=1)
        full, number = _melody_measures(number, label, pitches, "C", given=len(pitches))
        worksheet += given
        answer += full
    return Exercise(
        id=f"harmonic-scale-writing-s{seed}-n{items}",
        type="harmonic-scale-writing",
        title="Write the harmonic minor scales",
        instructions=(
            "The tonic is given. Write the harmonic minor scale, one octave "
            "ascending: the third and sixth degrees a half step lower than "
            "the major, the seventh raised — leaving the step and a half "
            "between six and seven that gives the scale its colour."
        ),
        key=key,
        seed=seed,
        params={"items": items, "scales": chosen},
        sources=[
            _gardner_source("21-36", "The theory of scales, ch. II — the book's own scale plates"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# Gardner ch. III: intervals and chord building — from the book's plates

# named single-interval files and the quality their names encode
_INTERVAL_FILES = {
    "augmented_fourth": "augmented fourth",
    "the_augmented_second": "augmented second",
    "the_augmented_fifth": "augmented fifth",
    "the_diminished_fourth": "diminished fourth",
    "the_diminished_fifth": "diminished fifth",
    "the_diminished_seventh": "diminished seventh",
    "five_perfect_fourth": "perfect fourth",
    "four_perfect_fifth": "perfect fifth",
    "six_perfect_octave": "perfect octave",
    "seven_minor_third": "minor third",
    "eight_major_third": "major third",
    "eight_major_sixth": "major sixth",
    "nine_minor_sixth": "minor sixth",
    "ten_major_sixth": "major sixth",
    "ten_the_major_third": "major third",
    "eleven_minor_third": "minor third",
    "nine_the_minor_sixth": "minor sixth",
}


def interval_naming(key: str = "C", items: int = 6, seed: int = 1) -> Exercise:
    """Name the interval (Gardner ch. III): each item shows one of the
    book's own interval plates; name its number and quality."""
    rng = random.Random(seed)
    names = sorted(
        n for n in _INTERVAL_FILES if (GARDNER_BOOK / f"{n}.musicxml").exists()
    )
    picks = rng.sample(names, k=min(items, len(names)))
    worksheet, answer, number = [], [], 1
    chosen = []
    for name in picks:
        pitches = _book_pitches(name)[:2]
        chosen.append([name, _INTERVAL_FILES[name]])
        worksheet.append(_measure(number, "?", pitches, key))
        answer.append(_measure(number, _INTERVAL_FILES[name], pitches, key))
        number += 1
    return Exercise(
        id=f"interval-naming-s{seed}-n{items}",
        type="interval-naming",
        title="Name the intervals",
        instructions=(
            "Each measure shows one interval from the book's plates. Name "
            "its number (counting both notes) and its quality — perfect, "
            "major, minor, augmented, or diminished — before you play it."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _gardner_source("37-49", "Intervals, ch. III — the book's own interval plates"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# the chord plates of pp. 60-61: file stem -> display label
_CHORD_FILES = {
    "p_60_major_triad": "major triad",
    "p_60_minor_triad": "minor triad",
    "p_60_augmented_triad": "augmented triad",
    "p_60_diminished_triad": "diminished triad",
    "p_60_dominant_seventh": "dominant seventh",
    "p_61_diminished_seventh": "diminished seventh",
    "p_61_supertonic_seventh": "supertonic seventh",
    "p_61_subtonic_seventh": "subtonic seventh",
}


def chord_building(key: str = "C", items: int = 5, seed: int = 1) -> Exercise:
    """Build the chord named (Gardner ch. III, the pp. 60-61 plates): the
    root is given; stack the thirds the name demands."""
    rng = random.Random(seed)
    names = sorted(
        n for n in _CHORD_FILES if (GARDNER_BOOK / f"{n}.musicxml").exists()
    )
    picks = rng.sample(names, k=min(items, len(names)))
    worksheet, answer, number = [], [], 1
    chosen = []
    for name in picks:
        score = converter.parse(GARDNER_BOOK / f"{name}.musicxml")
        sonorities = [
            sorted(
                (p.nameWithOctave for p in element.pitches),
                key=lambda q: m21_pitch.Pitch(q).ps,
            )
            for element in score.chordify().flatten().notes
        ]
        first = sonorities[0]
        chosen.append([name, _CHORD_FILES[name]])
        label = _CHORD_FILES[name]
        worksheet.append(_measure(number, label, [first[0]], key))
        answer.append(_measure(number, label, first, key))
        number += 1
    return Exercise(
        id=f"chord-building-s{seed}-n{items}",
        type="chord-building",
        title="Build the chords",
        instructions=(
            "The root is given; build the chord named above it, stacking "
            "thirds: major triad (major third, then minor), minor (minor "
            "then major), diminished (two minor), augmented (two major); "
            "the sevenths add one third more. The answer shows the book's "
            "own plate."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _gardner_source("50-61", "Chord building, ch. III — the pp. 60-61 plates"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# Gehrkens chs. VII-VIII: scales (the notation course's one drill family)


def _major_scale_pitches(tonic: str) -> list[str]:
    octave = 4 if tonic[0] in "CDEFG" else 3
    return [
        p.nameWithOctave
        for p in m21_scale.MajorScale(tonic).getPitches(
            f"{tonic}{octave}", f"{tonic}{octave + 1}"
        )
    ]


# Gehrkens' fifteen positions of the one major scale (ch. VII)
_GEHRKENS_TONICS = (
    "C", "G", "D", "A", "E", "B", "F#", "C#",
    "F", "B-", "E-", "A-", "D-", "G-", "C-",
)
# and their relative minors (ch. VIII)
_GEHRKENS_MINORS = (
    "a", "e", "b", "f#", "c#", "g#", "d#", "a#",
    "d", "g", "c", "f", "b-", "e-", "a-",
)

_MINOR_FORMS = (
    ("natural", m21_scale.MinorScale),
    ("harmonic", m21_scale.HarmonicMinorScale),
    ("melodic", m21_scale.MelodicMinorScale),
)


def _minor_scale_pitches(tonic_lower: str, form_class) -> list[str]:
    tonic = tonic_lower[0].upper() + tonic_lower[1:]
    octave = 4 if tonic[0] in "CDEFG" else 3
    return [
        p.nameWithOctave
        for p in form_class(tonic).getPitches(
            f"{tonic}{octave}", f"{tonic}{octave + 1}"
        )
    ]


def scale_steps(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Mark the half steps (Gehrkens chs. VII-VIII): the major scale is
    written out; say between which degrees the half steps fall — then
    write the same scale from a new tonic."""
    rng = random.Random(seed)
    tonics = list(_GEHRKENS_TONICS)
    rng.shuffle(tonics)
    picks = tonics[: min(items, len(tonics))]
    worksheet, answer, number = [], [], 1
    for tonic in picks:
        pitches = _major_scale_pitches(tonic)
        label = f"{_key_name(tonic)}"
        given, _ = _melody_measures(number, label, pitches, "C", given=1)
        full, number = _melody_measures(
            number, f"{label} — half steps 3-4 and 7-8", pitches, "C", given=len(pitches)
        )
        worksheet += given
        answer += full
    return Exercise(
        id=f"scale-steps-s{seed}-n{items}",
        type="scale-steps",
        title="Major scales and their half steps",
        instructions=(
            "The tonic is given. Write the major scale one octave up, "
            "spelling every degree with its own letter, and remember where "
            "the half steps live: between three and four, and between "
            "seven and eight. Everything else is a whole step."
        ),
        key=key,
        seed=seed,
        params={"items": items, "tonics": picks},
        sources=[
            _gehrkens_source("58-73", "Scales, chs. VII-VIII"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def minor_scale_steps(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Write the minor scale in its three forms (Gehrkens ch. VIII): the
    tonic is given; write the natural (primitive) form, then the harmonic
    with its raised seventh, then the melodic ascent with six and seven
    both raised — every alteration an accidental, never the signature."""
    rng = random.Random(seed)
    tonics = list(_GEHRKENS_MINORS)
    rng.shuffle(tonics)
    picks = tonics[: min(items, len(tonics))]
    worksheet, answer, number = [], [], 1
    for tonic in picks:
        for form_name, form_class in _MINOR_FORMS:
            pitches = _minor_scale_pitches(tonic, form_class)
            label = f"{_key_name(tonic)} — {form_name}"
            given, _ = _melody_measures(number, label, pitches, "C", given=1)
            full, number = _melody_measures(
                number, label, pitches, "C", given=len(pitches)
            )
            worksheet += given
            answer += full
    return Exercise(
        id=f"minor-scale-steps-s{seed}-n{items}",
        type="minor-scale-steps",
        title="Minor scales in their three forms",
        instructions=(
            "The tonic is given; write each form one octave up. The "
            "natural form is the signature alone; the harmonic raises the "
            "seventh (leaving the step and a half from six to seven); the "
            "melodic ascent raises six and seven both. Every raised tone "
            "is written as an accidental — the signature never changes."
        ),
        key=key,
        seed=seed,
        params={"items": items, "tonics": picks},
        sources=[
            _gehrkens_source("33-41", "Scales, continued: the minor forms, ch. VIII"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# Gehrkens ch. XVIII: the cadence figures (notation-1 module 08)

GEHRKENS_BOOK = COURSES_DIR / "notation-1" / "assets" / "book"

# figure file -> the cadence it demonstrates (ch. XVIII, figs. 68-71)
_CADENCE_FIGURES = {
    "fig68": "authentic cadence (V to I)",
    "fig69": "plagal cadence (IV to I)",
    "fig70": "half-cadence (phrase ends on V)",
    "fig71": "deceptive cadence (V to vi)",
}


def cadence_naming(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Name the cadence (Gehrkens ch. XVIII): each item shows the closing
    two sonorities of one of the book's own cadence figures — say which
    close it is before playing it."""
    rng = random.Random(seed)
    names = sorted(
        n for n in _CADENCE_FIGURES if (GEHRKENS_BOOK / f"{n}.musicxml").exists()
    )
    picks = [names[i % len(names)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name in picks:
        score = converter.parse(GEHRKENS_BOOK / f"{name}.musicxml")
        sonorities = [
            sorted(
                (p.nameWithOctave for p in element.pitches),
                key=lambda q: m21_pitch.Pitch(q).ps,
            )
            for element in score.chordify().flatten().notes
        ]
        closing = sonorities[-2:]
        chosen.append([name, _CADENCE_FIGURES[name]])
        for position, pitches in enumerate(closing):
            label = "?" if position == 0 else f"→ {_CADENCE_FIGURES[name]}"
            worksheet.append(_measure(number, "?" if position == 0 else "", pitches, key))
            answer.append(_measure(number, label if position == 0 else _CADENCE_FIGURES[name], pitches, key))
            number += 1
    return Exercise(
        id=f"cadence-naming-s{seed}-n{items}",
        type="cadence-naming",
        title="Name the cadences",
        instructions=(
            "Each pair of chords closes a phrase, taken from the book's "
            "own figures. Name the cadence before you play it: authentic "
            "(V to I), plagal (IV to I), half (the phrase rests on V), or "
            "deceptive (V turns aside, most often to vi)."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _gehrkens_source("87-94", "Chords and cadences, ch. XVIII, figs. 68-71"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


RUDIMENTS_GENERATORS = {
    "scale-writing": scale_writing,
    "harmonic-scale-writing": harmonic_scale_writing,
    "interval-naming": interval_naming,
    "chord-building": chord_building,
    "scale-steps": scale_steps,
    "minor-scale-steps": minor_scale_steps,
    "cadence-naming": cadence_naming,
}
