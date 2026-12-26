"""Seeded exercise generators for the beginner courses rudiments-1
(Gardner, Essentials of Music Theory) and notation-1 (Gehrkens, Music
Notation and Terminology).

These courses come BEFORE elementary-1: no voice-leading rule engine at
all. Every task is a BUILD task — the student plays notes, because the
practice app checks played pitches and has no text entry (a "name this
interval" worksheet has nothing to fill in). Answers are computed by
music21 theory, so they are correct by construction; the book's own plates
(`courses/rudiments-1/assets/book/`) stay the citation and the lesson
material, and tests check that plates and theory agree.

Sizing rule for beginners: one worksheet = a few items (about 20 notes to
enter at most), each item closed by a double barline so independent items
never read as one continuous passage. Curriculum parameters (which keys,
which interval or chord set) come from module.yaml `params`.
"""

from __future__ import annotations

import random

from music21 import bar as m21_bar
from music21 import chord as m21_chord
from music21 import expressions as m21_expressions
from music21 import interval as m21_interval
from music21 import note as m21_note
from music21 import pitch as m21_pitch
from music21 import scale as m21_scale
from music21 import stream as m21_stream

from theoria.core.examples import example_pitches, load_example
from theoria.exercises.generators import _key_name, _measure_pair, _score
from theoria.exercises.model import Exercise, SourceRef
from theoria.paths import COURSES_DIR
from theoria.rules.model import ESSENTIALS_1912, NOTATION_1914

GARDNER_BOOK = COURSES_DIR / "rudiments-1" / "assets" / "book"
GEHRKENS_BOOK = COURSES_DIR / "notation-1" / "assets" / "book"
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
    """The pitches of a Gardner plate, in order (single line assumed)."""
    return example_pitches(load_example(GARDNER_BOOK / f"{name}.musicxml"))


def _slug(names: list[str]) -> str:
    """'C', 'F#', 'B-' -> 'c-fs-bb' (exercise ids are lowercased paths)."""
    return "-".join(n.replace("#", "s").replace("-", "b").lower() for n in names)


def _pick(rng: random.Random, pool: list, items: int) -> list:
    """`items` distinct entries of `pool` in seeded order (all if fewer)."""
    return rng.sample(pool, k=min(items, len(pool)))


def _close_item(measures: list) -> None:
    """Double barline after an item: items are independent tasks."""
    for measure in measures[-1]:
        measure.rightBarline = m21_bar.Barline("light-light")


def _melody_measures(number: int, label: str, pitches, key: str, given: int = 0):
    """Consecutive 4/4 measures of quarter notes for a melodic line (a
    scale): pitches None-padded to a multiple of 4; `given` leading notes
    are written, the rest rest (worksheet form uses given < len, the answer
    given = len). The line always sits on the treble staff. Returns
    (measure pairs, next measure number)."""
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
    _close_item(measures)
    return measures, number


def _treble_measure(number: int, label: str, pitches: list[str], key: str = "C"):
    """One labelled measure: a whole-note chord (or single note) on the
    treble staff, the bass staff resting — interval and chord building
    keep the whole sonority on one staff, as the book writes it."""
    treble, bass = _measure_pair(number, key)
    if label:
        treble.insert(0, m21_expressions.TextExpression(label))
    if len(pitches) > 1:
        treble.append(m21_chord.Chord(pitches, quarterLength=4.0))
    else:
        treble.append(m21_note.Note(pitches[0], quarterLength=4.0))
    bass.append(m21_note.Rest(quarterLength=4.0))
    return treble, bass


def _no_double_accidentals(pitches: list[str]) -> bool:
    return all(
        abs(m21_pitch.Pitch(p).alter) <= 1 for p in pitches
    )


# ---------------------------------------------------------------------------
# Scales (Gardner ch. II; Gehrkens chs. VII-VIII)

_MAJOR_TONICS = (
    "C", "G", "D", "A", "E", "B", "F#", "C#",
    "F", "B-", "E-", "A-", "D-", "G-", "C-",
)
_MINOR_TONICS = (
    "a", "e", "b", "f#", "c#", "g#", "d#", "a#",
    "d", "g", "c", "f", "b-", "e-", "a-",
)


def _scale_octave(tonic: str) -> int:
    """The book's register: every scale starts in octave 4 except B and
    B-flat, which start just below middle C — no scale needs more than one
    ledger line on the treble staff."""
    return 3 if tonic[0].upper() == "B" else 4


def _scale_pitches(tonic: str, scale_class) -> list[str]:
    """One octave ascending of `scale_class` on `tonic` ('F#', 'b-')."""
    name = tonic[0].upper() + tonic[1:]
    octave = _scale_octave(name)
    return [
        p.nameWithOctave
        for p in scale_class(name).getPitches(f"{name}{octave}", f"{name}{octave + 1}")
    ]


def _scale_label(name: str) -> str:
    """Gardner plate file name -> tonic label: 'scale_of_b_flat' -> 'Bb'."""
    tonic = (
        name.removeprefix("scale_of_")
        .removesuffix("_harmonic")
        .replace("_flat", "b")
        .replace("_sharp", "#")
    )
    return tonic[0].upper() + tonic[1:]


def _scale_exercise(
    *,
    type_name: str,
    title: str,
    instructions: str,
    lines: list[tuple[str, list[str]]],
    key: str,
    seed: int,
    params: dict,
    sources: list[SourceRef],
    exercise_id: str,
) -> Exercise:
    """Scale drills share one layout: per line, the first note given, the
    rest to write; each line closed by a double barline."""
    worksheet, answer, number = [], [], 1
    for label, pitches in lines:
        given, _ = _melody_measures(number, label, pitches, "C", given=1)
        full, number = _melody_measures(number, label, pitches, "C", given=len(pitches))
        worksheet += given
        answer += full
    return Exercise(
        id=exercise_id,
        type=type_name,
        title=title,
        instructions=instructions,
        key=key,
        seed=seed,
        params=params,
        sources=sources,
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def scale_writing(
    key: str = "C", items: int = 3, seed: int = 1, tonics: list[str] | None = None
) -> Exercise:
    """Write major scales, one octave ascending (Gardner ch. II). `tonics`
    is the module's key set for this sheet (easy keys first)."""
    rng = random.Random(seed)
    picks = _pick(rng, list(tonics or _MAJOR_TONICS), items)
    lines = [
        (_key_name(t), _scale_pitches(t, m21_scale.MajorScale)) for t in picks
    ]
    return _scale_exercise(
        type_name="scale-writing",
        title="Write the major scales",
        instructions=(
            "The first note of each scale is given. Play the other seven, "
            "one octave up: whole steps everywhere, except half steps from "
            "3 to 4 and from 7 to 8. Every letter is used once."
        ),
        lines=lines,
        key=key,
        seed=seed,
        params={"items": items, "tonics": picks},
        sources=[
            _gardner_source("21-36", "The theory of scales, ch. II (the book's scale plates)"),
        ],
        exercise_id=f"scale-writing-{_slug(picks)}-s{seed}",
    )


def harmonic_scale_writing(
    key: str = "C", items: int = 3, seed: int = 1, tonics: list[str] | None = None
) -> Exercise:
    """Write harmonic minor scales, one octave ascending (Gardner ch. II)."""
    rng = random.Random(seed)
    picks = _pick(rng, list(tonics or _MINOR_TONICS), items)
    lines = [
        (f"{_key_name(t)} (harmonic)", _scale_pitches(t, m21_scale.HarmonicMinorScale))
        for t in picks
    ]
    return _scale_exercise(
        type_name="harmonic-scale-writing",
        title="Write the harmonic minor scales",
        instructions=(
            "The first note of each scale is given. Play the harmonic minor "
            "scale one octave up: the 3rd and 6th are a half step lower than "
            "in major, and the 7th is raised — so from 6 to 7 there is a step "
            "and a half."
        ),
        lines=lines,
        key=key,
        seed=seed,
        params={"items": items, "tonics": picks},
        sources=[
            _gardner_source("21-36", "The theory of scales, ch. II (the book's harmonic-minor plates)"),
        ],
        exercise_id=f"harmonic-scale-writing-{_slug(picks)}-s{seed}",
    )


def scale_steps(
    key: str = "C", items: int = 3, seed: int = 1, tonics: list[str] | None = None
) -> Exercise:
    """Write major scales from a given tonic (Gehrkens chs. VII-VIII)."""
    rng = random.Random(seed)
    picks = _pick(rng, list(tonics or _MAJOR_TONICS), items)
    lines = [
        (_key_name(t), _scale_pitches(t, m21_scale.MajorScale)) for t in picks
    ]
    return _scale_exercise(
        type_name="scale-steps",
        title="Major scales and their half steps",
        instructions=(
            "The first note is given. Play the major scale one octave up, "
            "using each letter once. The half steps are between 3 and 4 and "
            "between 7 and 8; every other step is a whole step."
        ),
        lines=lines,
        key=key,
        seed=seed,
        params={"items": items, "tonics": picks},
        sources=[_gehrkens_source("58-73", "Scales, chs. VII-VIII")],
        exercise_id=f"scale-steps-{_slug(picks)}-s{seed}",
    )


_MINOR_FORMS = (
    ("natural", m21_scale.MinorScale),
    ("harmonic", m21_scale.HarmonicMinorScale),
    ("melodic", m21_scale.MelodicMinorScale),
)


def minor_scale_steps(
    key: str = "C", items: int = 1, seed: int = 1, tonics: list[str] | None = None
) -> Exercise:
    """The minor scale in its three forms (Gehrkens ch. VIII): per tonic,
    natural, harmonic and melodic (ascending) — 21 notes to write."""
    rng = random.Random(seed)
    picks = _pick(rng, list(tonics or _MINOR_TONICS), items)
    lines = [
        (f"{_key_name(t)}, {form}", _scale_pitches(t, cls))
        for t in picks
        for form, cls in _MINOR_FORMS
    ]
    return _scale_exercise(
        type_name="minor-scale-steps",
        title="Minor scales in their three forms",
        instructions=(
            "The first note is given; play each form one octave up. "
            "Natural: the key signature alone. Harmonic: raise the 7th. "
            "Melodic (going up): raise the 6th and the 7th."
        ),
        lines=lines,
        key=key,
        seed=seed,
        params={"items": items, "tonics": picks},
        sources=[_gehrkens_source("33-41", "Scales, continued: the minor forms, ch. VIII")],
        exercise_id=f"minor-scale-steps-{_slug(picks)}-s{seed}",
    )


# ---------------------------------------------------------------------------
# Intervals (Gardner ch. III): build the upper note above a given one

# Gardner's two families: the NORMAL intervals (the major scale above its
# tonic) and the DERIVATIVES (altered by a half step). Sets grow in order.
_INTERVAL_SETS = {
    "normal": ("M2", "M3", "P4", "P5", "M6", "M7", "P8"),
    "minor": ("m2", "m3", "m6", "m7", "M2", "M3", "M6", "M7"),
    "derivative": ("A4", "d5", "A2", "A5", "d7", "m3", "M6", "P4", "P5"),
}
_INTERVAL_LOWERS = ("C4", "D4", "E4", "F4", "G4", "A4", "B-3", "E-4", "B3")
_ORDINALS = {
    1: "unison", 2: "2nd", 3: "3rd", 4: "4th", 5: "5th", 6: "6th", 7: "7th", 8: "octave",
}
_QUALITIES = {"P": "perfect", "M": "major", "m": "minor", "A": "augmented", "d": "diminished"}


def _interval_label(name: str) -> str:
    """'M3' -> 'major 3rd'; 'P8' -> 'octave' (perfect is implied)."""
    quality, number = name[0], int(name[1:])
    if number == 8 and quality == "P":
        return "octave"
    return f"{_QUALITIES[quality]} {_ORDINALS[number]}"


def interval_building(
    key: str = "C", items: int = 6, seed: int = 1, group: str = "normal"
) -> Exercise:
    """Play the upper note of a named interval above a given note (Gardner
    ch. III). One note to enter per measure; the upper note is unique."""
    rng = random.Random(seed)
    names = _INTERVAL_SETS[group]
    chosen: list[tuple[str, str, str]] = []
    used: set[tuple[str, str]] = set()
    attempts = 0
    while len(chosen) < items and attempts < 500:
        attempts += 1
        lower = rng.choice(_INTERVAL_LOWERS)
        name = names[len(chosen) % len(names)] if len(chosen) < len(names) else rng.choice(names)
        if (lower, name) in used:
            continue
        upper = m21_interval.Interval(name).transposePitch(m21_pitch.Pitch(lower))
        if not _no_double_accidentals([upper.nameWithOctave]) or upper.ps > m21_pitch.Pitch("A5").ps:
            continue
        used.add((lower, name))
        chosen.append((lower, name, upper.nameWithOctave))
    rng.shuffle(chosen)

    worksheet, answer = [], []
    for number, (lower, name, upper) in enumerate(chosen, start=1):
        label = f"{_interval_label(name)} above"
        worksheet.append(_treble_measure(number, label, [lower]))
        answer.append(_treble_measure(number, label, [lower, upper]))
    return Exercise(
        id=f"interval-building-{group}-s{seed}",
        type="interval-building",
        title="Build the intervals",
        instructions=(
            "Each measure gives the lower note and names an interval. Play "
            "the upper note. Count letters for the number (C up to E is a "
            "3rd), then count half steps for the quality."
        ),
        key=key,
        seed=seed,
        params={
            "items": items,
            "group": group,
            "intervals": [[lower, name, upper] for lower, name, upper in chosen],
        },
        sources=[
            _gardner_source("37-49", "Intervals, ch. III: normal intervals and their derivatives"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# Chords (Gardner ch. III): build the chord named above a given root

# quality -> (label, intervals above the root)
_CHORD_QUALITIES = {
    "major": ("major triad", ("M3", "P5")),
    "minor": ("minor triad", ("m3", "P5")),
    "diminished": ("diminished triad", ("m3", "d5")),
    "augmented": ("augmented triad", ("M3", "A5")),
    "dominant-seventh": ("dominant 7th", ("M3", "P5", "m7")),
    "minor-seventh": ("minor 7th", ("m3", "P5", "m7")),
    "half-diminished-seventh": ("half-diminished 7th", ("m3", "d5", "m7")),
    "diminished-seventh": ("diminished 7th", ("m3", "d5", "d7")),
}
_CHORD_SETS = {
    "major-minor": ("major", "minor"),
    "triads": ("major", "minor", "diminished", "augmented"),
    "sevenths": ("dominant-seventh", "minor-seventh", "half-diminished-seventh", "diminished-seventh"),
}
_CHORD_ROOTS = ("C4", "D4", "E4", "F4", "G4", "A4", "B-3", "E-4", "B3", "F#4")


def chord_building(
    key: str = "C", items: int = 6, seed: int = 1, group: str = "major-minor"
) -> Exercise:
    """Build the chord named above a given root, in close root position
    (Gardner ch. III). Answers stack the named thirds exactly once — no
    doublings, so the answer is unique."""
    rng = random.Random(seed)
    qualities = _CHORD_SETS[group]
    chosen: list[tuple[str, str, list[str]]] = []
    used: set[tuple[str, str]] = set()
    attempts = 0
    while len(chosen) < items and attempts < 500:
        attempts += 1
        quality = qualities[len(chosen) % len(qualities)]
        root = rng.choice(_CHORD_ROOTS)
        if (root, quality) in used:
            continue
        root_pitch = m21_pitch.Pitch(root)
        tones = [root] + [
            m21_interval.Interval(name).transposePitch(root_pitch).nameWithOctave
            for name in _CHORD_QUALITIES[quality][1]
        ]
        if not _no_double_accidentals(tones) or m21_pitch.Pitch(tones[-1]).ps > m21_pitch.Pitch("A5").ps:
            continue
        used.add((root, quality))
        chosen.append((root, quality, tones))
    rng.shuffle(chosen)

    worksheet, answer = [], []
    for number, (root, quality, tones) in enumerate(chosen, start=1):
        label = _CHORD_QUALITIES[quality][0]
        worksheet.append(_treble_measure(number, label, [root]))
        answer.append(_treble_measure(number, label, tones))
    return Exercise(
        id=f"chord-building-{group}-s{seed}",
        type="chord-building",
        title="Build the chords",
        instructions=(
            "The root is given. Play the chord named above it, stacking "
            "thirds straight up from the root: major = major 3rd + minor 3rd, "
            "minor = minor 3rd + major 3rd, diminished = two minor 3rds, "
            "augmented = two major 3rds. A 7th chord adds one more 3rd."
        ),
        key=key,
        seed=seed,
        params={
            "items": items,
            "group": group,
            "chords": [[root, quality, tones] for root, quality, tones in chosen],
        },
        sources=[
            _gardner_source("50-61", "Chord building, ch. III (the pp. 60-61 chord plates)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# Cadences (Gehrkens ch. XVIII): supply the missing bass

# In C major: (chord label, upper voices close, bass) for each of the two
# chords. Every bass move is a fourth or less, so "the nearest note of that
# name" pins the octave; the voicings were checked for parallels by hand
# and by test (contrary or held motion into every perfect interval).
_CADENCES = {
    "authentic": (("V", ("D4", "G4", "B4"), "G2"), ("I", ("E4", "G4", "C5"), "C3")),
    "plagal": (("IV", ("C4", "F4", "A4"), "F3"), ("I", ("C4", "E4", "G4"), "C3")),
    "half": (("I", ("E4", "G4", "C5"), "C3"), ("V", ("D4", "G4", "B4"), "G2")),
    "deceptive": (("V", ("D4", "G4", "B4"), "G2"), ("vi", ("C4", "E4", "A4"), "A2")),
}
# public: notation-1's cadence videos draw these exact voicings, so the
# lessons and the cadence-bass worksheets always agree
CADENCE_VOICINGS = _CADENCES

_CADENCE_LABELS = {
    "authentic": "authentic cadence",
    "plagal": "plagal cadence",
    "half": "half cadence",
    "deceptive": "deceptive cadence",
}
# transposition from C that keeps the upper voices on the treble staff
_CADENCE_KEYS = {"C": "P1", "G": "P5", "F": "P4", "D": "M2"}


def _cadence_measure(number: int, label: str, upper, bass, key: str):
    treble, bass_measure = _measure_pair(number, key)
    if label:
        treble.insert(0, m21_expressions.TextExpression(label))
    treble.append(m21_chord.Chord(list(upper), quarterLength=4.0))
    if bass is None:
        bass_measure.append(m21_note.Rest(quarterLength=4.0))
    else:
        bass_measure.append(m21_note.Note(bass, quarterLength=4.0))
    return treble, bass_measure


def cadence_bass(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Each cadence is named and written out, with one bass note missing:
    play it (Gehrkens ch. XVIII). Tests the one thing a cadence name
    promises — which chord comes last (or which chord leads in)."""
    rng = random.Random(seed)
    interval = m21_interval.Interval(_CADENCE_KEYS[key])
    kinds = [list(_CADENCES)[i % len(_CADENCES)] for i in range(items)]
    rng.shuffle(kinds)

    def moved(p: str) -> str:
        return interval.transposePitch(m21_pitch.Pitch(p)).nameWithOctave

    worksheet, answer, number, record = [], [], 1, []
    for kind in kinds:
        missing = rng.choice((0, 1))
        pair_w, pair_a = [], []
        for position, (roman, upper, bass) in enumerate(_CADENCES[kind]):
            upper_k = [moved(p) for p in upper]
            bass_k = moved(bass)
            label = _CADENCE_LABELS[kind] if position == 0 else ""
            pair_w.append(
                _cadence_measure(number, label, upper_k, None if position == missing else bass_k, key)
            )
            pair_a.append(_cadence_measure(number, label, upper_k, bass_k, key))
            number += 1
        _close_item(pair_w)
        _close_item(pair_a)
        worksheet += pair_w
        answer += pair_a
        record.append([kind, missing + 1, moved(_CADENCES[kind][missing][2])])
    return Exercise(
        id=f"cadence-bass-{key.lower()}-s{seed}",
        type="cadence-bass",
        title=f"Cadences in {_key_name(key)}: the missing bass",
        instructions=(
            "Each pair of chords is the cadence named above it, with one "
            "bass note missing. Play it: the root of that chord, a 4th or "
            "less from the other bass note. Authentic ends V to I, plagal "
            "IV to I, half ends on V, deceptive goes V to vi."
        ),
        key=key,
        seed=seed,
        params={"items": items, "cadences": record},
        sources=[
            _gehrkens_source("87-94", "Chords and cadences, ch. XVIII: the four cadences"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


RUDIMENTS_GENERATORS = {
    "scale-writing": scale_writing,
    "harmonic-scale-writing": harmonic_scale_writing,
    "interval-building": interval_building,
    "chord-building": chord_building,
    "scale-steps": scale_steps,
    "minor-scale-steps": minor_scale_steps,
    "cadence-bass": cadence_bass,
}
