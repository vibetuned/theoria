"""Seeded exercise generators for elementary-1 (Kitson, Elementary Harmony I).

Kitson's first chapter is ear-first: know the scale degrees by name, know the
quality of every interval the scale contains, and take phrases down from
dictation. The dictation answer key doubles as the phrase the piano practice
app plays — "the student must never be allowed to put down on paper what he
does not hear" (p. 7).

Worksheets follow the grand-staff conventions of `theoria.exercises.generators`
(same `_measure`/`_score` helpers, same determinism contract).
"""

from __future__ import annotations

import random
from itertools import permutations

from music21 import chord as m21_chord
from music21 import expressions as m21_expressions
from music21 import interval as m21_interval
from music21 import note as m21_note
from music21 import pitch as m21_pitch
from music21 import scale as m21_scale
from music21 import stream as m21_stream

from theoria.core import FourPartChord, Progression
from theoria.core.harmony import chord_tones, degree_label, is_minor
from theoria.core.pitches import semitones_between
from theoria.exercises.generators import _key_name, _measure, _measure_pair, _score
from theoria.exercises.model import Exercise, SourceRef
from theoria.rules import Severity
from theoria.rules.kitson import VOICE_COMPASS, _generic_leap
from theoria.rules.kitson import check_chord as _kitson_chord
from theoria.rules.kitson import check_connection as _kitson_connection
from theoria.rules.kitson import check_passing_note as _kitson_passing
from theoria.rules.kitson import check_progression as _kitson_progression
from theoria.rules.model import ELEMENTARY_HARMONY_1920

KITSON_SCAN_URL = "https://archive.org/details/elementaryharmon01kits"

# Kitson labels scale degrees with plain upper-case romans; I' is the octave
# above I (p. 11 introduces the tick notation).
DEGREE_ROMAN = ("I", "II", "III", "IV", "V", "VI", "VII", "I'")
DEGREE_NAME = (
    "Tonic",
    "Supertonic",
    "Mediant",
    "Subdominant",
    "Dominant",
    "Submediant",
    "Leading Note",
    "Tonic",
)


def _kitson_source(pages: str, note: str) -> SourceRef:
    return SourceRef(
        work=ELEMENTARY_HARMONY_1920,
        pages=pages,
        url=KITSON_SCAN_URL,
        note=note,
    )


def _scale_pitches(key: str) -> list[str]:
    """I..I' as nameWithOctave, tonic in octave 4 (everything sits at or
    above middle C, so melodies stay whole on the treble staff)."""
    tonic = key[0].upper() + key[1:]
    return [
        p.nameWithOctave
        for p in m21_scale.MajorScale(tonic).getPitches(f"{tonic}4", f"{tonic}5")
    ]


def interval_spelling(key: str = "C", items: int = 6, seed: int = 1) -> Exercise:
    """Write the upper note of an interval between two scale degrees and name
    its quality — Kitson's drill of stating 'accurately any intervals played
    from I', then from every other degree (pp. 8-10)."""
    rng = random.Random(seed)
    pitches = _scale_pitches(key)
    all_pairs = [(low, high) for low in range(1, 8) for high in range(low + 1, 9)]
    if items <= len(all_pairs):
        pairs = rng.sample(all_pairs, k=items)  # no drill repeats itself
    else:
        pairs = [rng.choice(all_pairs) for _ in range(items)]

    worksheet, answer, number = [], [], 1
    interval_names = []
    for low, high in pairs:
        low_pitch, high_pitch = pitches[low - 1], pitches[high - 1]
        name = m21_interval.Interval(
            m21_pitch.Pitch(low_pitch), m21_pitch.Pitch(high_pitch)
        ).niceName.lower()
        interval_names.append(name)
        worksheet.append(_measure(number, DEGREE_ROMAN[low - 1], [low_pitch], key))
        answer.append(_measure(number, DEGREE_ROMAN[low - 1], [low_pitch], key))
        number += 1
        worksheet.append(_measure(number, f"→ {DEGREE_ROMAN[high - 1]}", None, key))
        answer.append(
            _measure(
                number, f"→ {DEGREE_ROMAN[high - 1]}: {name}", [high_pitch], key
            )
        )
        number += 1
    return Exercise(
        id=f"interval-spelling-{key.lower()}-s{seed}-n{items}",
        type="interval-spelling",
        title=f"Intervals between the degrees of {_key_name(key)}",
        instructions=(
            "Each pair names two degrees of the scale; the first note is "
            "given. Write the second note, reckoning the interval upwards, "
            "and name its number and quality (e.g. minor third) before you "
            "play it. All intervals lie within one octave."
        ),
        key=key,
        seed=seed,
        params={"items": items, "pairs": [list(p) for p in pairs], "intervals": interval_names},
        sources=[
            _kitson_source("7-11", "Ear-training in the diatonic major scale, §§2-7"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def _dictation_walk(rng: random.Random, length: int) -> list[int]:
    """A singable degree line (1-based positions 1..8): starts on I, ends on
    I or I', moves by step or by a leap no wider than a fifth, and never
    treads water (no immediate repeats or A-B-A oscillation). Retries until
    the walk lands home."""
    for _ in range(200):
        walk = [1]
        for _ in range(length - 2):
            current = walk[-1]
            choices = [
                p
                for p in range(1, 9)
                if p != current
                and abs(p - current) <= 4
                and (len(walk) < 2 or p != walk[-2])
            ]
            steps = [p for p in choices if abs(p - current) == 1]
            walk.append(rng.choice(steps * 2 + choices))  # steps 3x as likely
        current = walk[-1]
        close = min((1, 8), key=lambda home: abs(home - current))
        if current != close and abs(close - current) <= 4:
            walk.append(close)
            return walk
    raise RuntimeError("Could not build a dictation phrase")


def ear_test(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Melodic dictation inside one octave of the major scale (p. 11): the
    tonic is given beforehand; the master plays the phrase; the student
    takes it down. The answer key is the played phrase."""
    rng = random.Random(seed)
    walks = [_dictation_walk(rng, 8) for _ in range(items)]
    pitches = _scale_pitches(key)

    worksheet, answer, number = [], [], 1
    for walk in walks:
        for position, degree in enumerate(walk):
            pitch = pitches[degree - 1]
            roman = DEGREE_ROMAN[degree - 1]
            given = position == 0
            worksheet.append(
                _measure(number, roman if given else "?", [pitch] if given else None, key)
            )
            answer.append(_measure(number, roman, [pitch], key))
            number += 1
    return Exercise(
        id=f"ear-test-{key.lower()}-s{seed}-n{items}",
        type="ear-test",
        title=f"Ear-tests in {_key_name(key)}",
        instructions=(
            "Each phrase stays inside one octave of the major scale. The "
            "tonic is given and sounded first; hear the phrase played, sing "
            "it back on degree names, then write it down. Do not write what "
            "you cannot hear."
        ),
        key=key,
        seed=seed,
        params={"items": items, "walks": [list(w) for w in walks]},
        sources=[
            _kitson_source("7-11", "Ear-tests (Ex. 9); 'the master can devise similar tests in all the major keys'"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. II: primary triads in root position (module 02)


def _compass_pitches(tone: str, voice: str) -> list[str]:
    """Octave placements of a tone inside the voice's compass, low to high."""
    low, high = VOICE_COMPASS[voice]
    span = semitones_between(low, high)
    return [
        f"{tone}{octave}"
        for octave in range(2, 7)
        if 0 <= semitones_between(low, f"{tone}{octave}") <= span
    ]


def _voicings_from_tones(
    root: str,
    third: str,
    fifth: str,
    label: str,
    allow_third_doubling: bool = False,
) -> list[FourPartChord]:
    """Kitson-legal SATB voicings of a root-position triad: complete chord,
    root in the bass, root or fifth doubled (§5), voices in compass,
    adjacent upper parts within an octave, no crossing (unisons allowed).
    With `allow_third_doubling`, third-doubled voicings join the pool — the
    checker's warnings rank them last, but the false cadence NEEDS them
    (ch. IV §12: from Va to VIa the third of VIa must be doubled).
    Deterministically ordered."""
    upper_sets = {(root, third, fifth), (third, fifth, fifth)}
    if allow_third_doubling:
        upper_sets.add((third, third, fifth))
    upper_orders = sorted(
        {order for tones in upper_sets for order in permutations(tones)}
    )
    voicings = []
    for tenor_tone, alto_tone, soprano_tone in upper_orders:
        for bass in _compass_pitches(root, "bass"):
            for tenor in _compass_pitches(tenor_tone, "tenor"):
                if semitones_between(bass, tenor) < 0:
                    continue
                for alto in _compass_pitches(alto_tone, "alto"):
                    if not 0 <= semitones_between(tenor, alto) <= 12:
                        continue
                    for soprano in _compass_pitches(soprano_tone, "soprano"):
                        if not 0 <= semitones_between(alto, soprano) <= 12:
                            continue
                        voicings.append(
                            FourPartChord(soprano, alto, tenor, bass, roman=label)
                        )
    return voicings


def _primary_voicings(degree: int, key: str) -> list[FourPartChord]:
    """Root-position voicings with the strict doubling (root or fifth only)."""
    pcs, names = chord_tones(degree, key)
    root, third, fifth = (names[pc] for pc in pcs)
    return _voicings_from_tones(root, third, fifth, degree_label(degree, key))


def _degree_options(degree: int, key: str) -> list[FourPartChord]:
    """Voicing pool for the realizer: doubled thirds allowed but ranked last
    by the warning-aware search."""
    pcs, names = chord_tones(degree, key)
    root, third, fifth = (names[pc] for pc in pcs)
    return _voicings_from_tones(
        root, third, fifth, degree_label(degree, key), allow_third_doubling=True
    )


def _sixth_voicings(degree: int, key: str) -> list[FourPartChord]:
    """First-inversion voicings (ch. V): the chord's third in the bass, the
    doubling principle unchanged — the uppers complete the chord and double
    the root, the fifth, or (ranked last by its warning) the bass tone."""
    pcs, names = chord_tones(degree, key)
    root, third, fifth = (names[pc] for pc in pcs)
    return _sixth_voicings_from_tones(
        root, third, fifth, f"{degree_label(degree, key)}6"
    )


def _sixth_voicings_from_tones(
    root: str, third: str, fifth: str, label: str
) -> list[FourPartChord]:
    upper_orders = sorted(
        {
            order
            for tones in (
                (root, root, fifth),
                (root, fifth, fifth),
                (root, third, fifth),
            )
            for order in permutations(tones)
        }
    )
    voicings = []
    for tenor_tone, alto_tone, soprano_tone in upper_orders:
        for bass in _compass_pitches(third, "bass"):
            for tenor in _compass_pitches(tenor_tone, "tenor"):
                if semitones_between(bass, tenor) < 0:
                    continue
                for alto in _compass_pitches(alto_tone, "alto"):
                    if not 0 <= semitones_between(tenor, alto) <= 12:
                        continue
                    for soprano in _compass_pitches(soprano_tone, "soprano"):
                        if not 0 <= semitones_between(alto, soprano) <= 12:
                            continue
                        voicings.append(
                            FourPartChord(soprano, alto, tenor, bass, roman=label)
                        )
    return voicings


def _six_four_voicings(degree: int, key: str) -> list[FourPartChord]:
    """Second-inversion voicings (ch. X): the chord's fifth in the bass and
    the bass note doubled — one upper voice carries it again, the other two
    complete the chord."""
    pcs, names = chord_tones(degree, key)
    root, third, fifth = (names[pc] for pc in pcs)
    label = f"{degree_label(degree, key)}6/4"
    upper_orders = sorted(set(permutations((root, third, fifth))))
    voicings = []
    for tenor_tone, alto_tone, soprano_tone in upper_orders:
        for bass in _compass_pitches(fifth, "bass"):
            for tenor in _compass_pitches(tenor_tone, "tenor"):
                if semitones_between(bass, tenor) < 0:
                    continue
                for alto in _compass_pitches(alto_tone, "alto"):
                    if not 0 <= semitones_between(tenor, alto) <= 12:
                        continue
                    for soprano in _compass_pitches(soprano_tone, "soprano"):
                        if not 0 <= semitones_between(alto, soprano) <= 12:
                            continue
                        voicings.append(
                            FourPartChord(soprano, alto, tenor, bass, roman=label)
                        )
    return voicings


def _seventh_voicings(degree: int, key: str, figure: str) -> list[FourPartChord]:
    """Dominant-seventh voicings (ch. XII): four distinct tones, the bass
    fixed by the figure (7 = root, 6/5 = third, 4/3 = fifth, 2 = seventh).
    In root position the fifth may be omitted and the root doubled (§3)."""
    pcs, names = chord_tones(degree, key, seventh=True)
    root, third, fifth, seventh = (names[pc] for pc in pcs)
    bass_tone = {"7": root, "6/5": third, "4/3": fifth, "2": seventh}[figure]
    upper_sets = {
        tuple(tone for tone in (root, third, fifth, seventh) if tone != bass_tone)
    }
    if figure == "7":
        upper_sets.add((root, third, seventh))  # fifth omitted, root doubled
    label = f"{degree_label(degree, key)}{figure}"
    upper_orders = sorted(
        {order for tones in upper_sets for order in permutations(tones)}
    )
    voicings = []
    for tenor_tone, alto_tone, soprano_tone in upper_orders:
        for bass in _compass_pitches(bass_tone, "bass"):
            for tenor in _compass_pitches(tenor_tone, "tenor"):
                if semitones_between(bass, tenor) < 0:
                    continue
                for alto in _compass_pitches(alto_tone, "alto"):
                    if not 0 <= semitones_between(tenor, alto) <= 12:
                        continue
                    for soprano in _compass_pitches(soprano_tone, "soprano"):
                        if not 0 <= semitones_between(alto, soprano) <= 12:
                            continue
                        voicings.append(
                            FourPartChord(soprano, alto, tenor, bass, roman=label)
                        )
    return voicings


def _item_options(item, key: str) -> list[FourPartChord]:
    """Voicing pool for a plan item: a degree int (root position), or a
    (degree, figure) tuple — "" root, "6" first inversion, "6/4" second,
    and the seventh-chord figures "7", "6/5", "4/3", "2"."""
    if isinstance(item, tuple):
        degree, figure = item
        if figure == "":
            return _degree_options(degree, key)
        if figure == "+":
            return _augmented_mediant_options(key)
        if figure == "6":
            return _sixth_voicings(degree, key)
        if figure == "6/4":
            return _six_four_voicings(degree, key)
        if figure in ("7", "6/5", "4/3", "2"):
            return _seventh_voicings(degree, key, figure)
        raise ValueError(f"Unsupported figure {figure!r} for the Kitson course")
    return _degree_options(item, key)


def _augmented_mediant_options(key: str) -> list[FourPartChord]:
    """The augmented triad on III of the minor key (ch. XIII §4): the third
    degree carrying the RAISED seventh as its fifth — outside the diatonic
    chord table, so its tones are built directly."""
    tonic = key[0].upper() + key[1:]
    scale = m21_scale.MinorScale(tonic)

    def tone(degree: int) -> str:
        return scale.pitchFromDegree(degree).name

    raised_seventh = m21_pitch.Pitch(tone(7)).transpose("A1").name
    return _voicings_from_tones(
        tone(3), tone(5), raised_seventh, "III+", allow_third_doubling=True
    )


def _item_label(item, key: str) -> str:
    if isinstance(item, tuple):
        return f"{degree_label(item[0], key)}{item[1]}"
    return degree_label(item, key)


def _picardy_voicings(key: str) -> list[FourPartChord]:
    """The Tierce de Picardie (ch. III §4): the final tonic of a minor key
    with its third sharpened — a major chord, labelled I."""
    pcs, names = chord_tones(1, key)
    root, third, fifth = (names[pc] for pc in pcs)
    raised = m21_pitch.Pitch(third).transpose("A1").name
    return _voicings_from_tones(root, raised, fifth, "I")


def _realize_options(
    option_lists: list[list[FourPartChord]],
    key: str,
    rng: random.Random,
    *,
    check_chord=None,
    check_connection=None,
    check_progression=None,
) -> list[FourPartChord]:
    """DFS over per-position voicing pools: rule errors prune, then fewest
    warnings, then the smallest total motion in the upper parts (hold the
    common tone, move to the nearest note); the rng breaks ties, so
    different seeds give different but equally smooth answers. Retries with
    fresh tie-breaks if a finished path trips a whole-phrase (context)
    rule. The checkers default to the Part I rule set; Part II generators
    pass their own (`theoria.rules.kitson2`)."""
    _check_chord = check_chord or _kitson_chord
    _check_connection = check_connection or _kitson_connection
    _check_progression = check_progression or _kitson_progression

    def upper_motion(a: FourPartChord, b: FourPartChord) -> int:
        return sum(
            abs(semitones_between(x, y))
            for x, y in zip(a.pitches()[1:], b.pitches()[1:])
        )

    def warnings_of(chord: FourPartChord) -> int:
        return len(_check_chord(chord, key))

    # voicings that break a chord-level rule outright (e.g. a doubled
    # leading note in a vii°6 pool) never enter the search
    option_lists = [
        [
            v
            for v in pool
            if not any(
                violation.severity == Severity.ERROR
                for violation in _check_chord(v, key)
            )
        ]
        for pool in option_lists
    ]

    def extend(path: list[FourPartChord], remaining: list[list[FourPartChord]]):
        if not remaining:
            return path
        previous = path[-2] if len(path) >= 2 else None
        scored = []
        for candidate in remaining[0]:
            connection = _check_connection(path[-1], candidate, key, previous=previous)
            if any(v.severity == Severity.ERROR for v in connection):
                continue
            warnings = len(connection) + warnings_of(candidate)
            scored.append(
                (warnings, upper_motion(path[-1], candidate), rng.random(), candidate)
            )
        for *_, candidate in sorted(scored, key=lambda item: item[:3]):
            result = extend(path + [candidate], remaining[1:])
            if result is not None:
                return result
        return None

    for _ in range(20):
        first_options = sorted(
            option_lists[0], key=lambda v: (warnings_of(v), rng.random())
        )
        for first in first_options:
            path = extend([first], option_lists[1:])
            if path is None:
                continue
            progression = Progression(key=key, chords=tuple(path))
            if any(
                v.severity == Severity.ERROR for v in _check_progression(progression)
            ):
                break  # a context rule (three-chord shape) failed: reshuffle
            return path
    raise ValueError(f"No Kitson-legal realization found in {key}")


def _realize_primary(
    degrees: list[int], key: str, rng: random.Random
) -> list[FourPartChord]:
    return _realize_options([_degree_options(d, key) for d in degrees], key, rng)


def _validated(chords: list[FourPartChord], key: str) -> list[FourPartChord]:
    """Re-check a finished answer against the full rule set; a generator that
    would ship a rule-breaking answer raises instead."""
    progression = Progression(key=key, chords=tuple(chords))
    errors = [
        v for v in _kitson_progression(progression) if v.severity == Severity.ERROR
    ]
    if errors:
        raise RuntimeError(f"Generated answer violates Kitson's rules: {errors}")
    return chords


def primary_arrangement(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Arrange a primary triad for SATB over its given bass note, two ways
    (§8: 'Give at least two arrangements of each')."""
    rng = random.Random(seed)
    degrees = [rng.choice((1, 4, 5)) for _ in range(items)]
    worksheet, answer, number = [], [], 1
    for degree in degrees:
        voicings = _primary_voicings(degree, key)
        by_bass: dict[str, list[FourPartChord]] = {}
        for voicing in voicings:
            by_bass.setdefault(voicing.bass, []).append(voicing)
        # a bass note that admits arrangements with different soprano tones
        eligible = sorted(
            bass
            for bass, group in by_bass.items()
            if len({v.soprano for v in group}) >= 2
        )
        bass = eligible[rng.randrange(len(eligible))]
        group = by_bass[bass]
        first = group[rng.randrange(len(group))]
        second = rng.choice([v for v in group if v.soprano != first.soprano])
        label = degree_label(degree, key)
        for variant, chord in enumerate((first, second), start=1):
            _validated([chord], key)
            measure_label = f"{label} ({variant})"
            worksheet.append(_measure(number, measure_label, [bass], key))
            answer.append(_measure(number, measure_label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"primary-arrangement-{key.lower()}-s{seed}-n{items}",
        type="primary-arrangement",
        title=f"Arrange the primary triads in {_key_name(key)}",
        instructions=(
            "The bass note (the root) is given twice for each chord. Add "
            "soprano, alto, and tenor, making two different arrangements: "
            "complete chord, root or fifth doubled — not the major third, "
            "never the leading note. Keep adjacent upper parts within an "
            "octave. (The book labels root position Ia, IVa, Va; we write "
            "I, IV, V.)"
        ),
        key=key,
        seed=seed,
        params={"items": items, "degrees": degrees},
        sources=[
            _kitson_source("15-18", "Primary triads arranged for four voices, §§4-8"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def _primary_plan(rng: random.Random, items: int) -> list[int]:
    """A degree plan over I, IV, V: starts and ends on I, no chord repeats
    from one measure to the next."""
    if items < 3:
        raise ValueError("A primary-triad phrase needs at least 3 chords")
    plan = [1]
    while len(plan) < items - 1:
        plan.append(rng.choice([d for d in (1, 4, 5) if d != plan[-1]]))
    if plan[-1] == 1:
        plan[-1] = rng.choice([d for d in (4, 5) if d != plan[-2]] or [4, 5])
    plan.append(1)
    return plan


def primary_inner_voices(key: str = "C", items: int = 6, seed: int = 1) -> Exercise:
    """Add alto and tenor to a given soprano and bass, all primary triads
    (Exercises (1), p. 24)."""
    rng = random.Random(seed)
    degrees = _primary_plan(rng, items)
    chords = _validated(_realize_primary(degrees, key, rng), key)
    worksheet, answer = [], []
    for number, (degree, chord) in enumerate(zip(degrees, chords), start=1):
        label = degree_label(degree, key)
        worksheet.append(_measure(number, label, [chord.bass, chord.soprano], key))
        answer.append(_measure(number, label, list(chord.pitches()), key))
    return Exercise(
        id=f"primary-inner-voices-{key.lower()}-s{seed}-n{items}",
        type="primary-inner-voices",
        title=f"Add the inner parts in {_key_name(key)}",
        instructions=(
            "Soprano and bass are given; add alto and tenor, forming primary "
            "triads in root position. Keep the common tone in the same part, "
            "move to the nearest note, no consecutive fifths or octaves, and "
            "let the leading note rise."
        ),
        key=key,
        seed=seed,
        params={"items": items, "degrees": degrees},
        sources=[
            _kitson_source("19-24", "Consecutive use of the primary triads, §11, and Exercises (1)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def picardy_close(key: str = "a", items: int = 2, seed: int = 1) -> Exercise:
    """Close a minor-key cadence on the Tierce de Picardie (ch. III §4): the
    final tonic takes a sharpened third — sixteenth-century writers never
    ended with a minor chord."""
    from theoria.core.harmony import is_minor

    if not is_minor(key):
        raise ValueError("The Tierce de Picardie belongs to the minor key")
    rng = random.Random(seed)
    plans = [((5, 1) if i % 2 == 0 else (4, 1)) for i in range(items)]
    rng.shuffle(plans)
    worksheet, answer, number = [], [], 1
    for plan in plans:
        options = [_degree_options(plan[0], key), _picardy_voicings(key)]
        chords = _validated(_realize_options(options, key, rng), key)
        first_label = degree_label(plan[0], key)
        for label, chord, given in (
            (first_label, chords[0], False),
            ("I — Tierce de Picardie", chords[1], False),
        ):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"picardy-close-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="picardy-close",
        title=f"The Tierce de Picardie in {_key_name(key)}",
        instructions=(
            "Write each close for four voices, sharpening the third of the "
            "final tonic chord (Tierce de Picardie) — the phrase ends major "
            "in a minor key. Watch the leading note (it still rises) and "
            "never move by an augmented second."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": [list(p) for p in plans]},
        sources=[
            _kitson_source("27", "Tierce de Picardie, ch. III §4"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# the book's cadence catalogue (§12): name → degree plan
_CADENCES = (
    ("perfect", (5, 1)),
    ("plagal", (4, 1)),
    ("imperfect", (1, 5)),
    ("imperfect", (4, 5)),
)


def cadence_writing(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Write the named cadences for SATB (§12; Exercises (3), p. 24: perfect,
    imperfect, and plagal cadences in given keys)."""
    rng = random.Random(seed)
    picks = [_CADENCES[i % len(_CADENCES)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    names = []
    for name, plan in picks:
        names.append(name)
        chords = _validated(_realize_primary(list(plan), key, rng), key)
        labels = [degree_label(d, key) for d in plan]
        first_label = f"{name} cadence: {labels[0]}"
        second_label = f"→ {labels[1]}"
        worksheet.append(_measure(number, first_label, None, key))
        answer.append(_measure(number, first_label, list(chords[0].pitches()), key))
        number += 1
        worksheet.append(_measure(number, second_label, None, key))
        answer.append(_measure(number, second_label, list(chords[1].pitches()), key))
        number += 1
    return Exercise(
        id=f"cadence-writing-{key.lower()}-s{seed}-n{items}",
        type="cadence-writing",
        title=f"Write the cadences in {_key_name(key)}",
        instructions=(
            "Write each named cadence for four voices, root position, the "
            "final chord on the strong accent: perfect V–I, plagal IV–I, "
            "imperfect (half-close) ending on V. All the connection rules "
            "hold; the leading note rises at the perfect cadence."
        ),
        key=key,
        seed=seed,
        params={"items": items, "cadences": names},
        sources=[
            _kitson_source("21-24", "The cadences, §12, and Exercises (3)-(4)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. IV: IIa and VIa (module 04)

# the book's approach formulas (§§7-9 major; §§16-17 minor, where the
# supertonic triad is diminished and therefore still out of bounds)
_APPROACHES_MAJOR = {
    "full close": ((2, 5, 1), (4, 5, 1), (6, 5, 1)),
    "false close": ((2, 5, 6), (4, 5, 6), (1, 5, 6)),
    "half close": ((1, 4, 5), (1, 2, 5), (1, 6, 5), (4, 2, 5), (6, 4, 5)),
}
_APPROACHES_MINOR = {
    "full close": ((4, 5, 1), (6, 5, 1)),
    "false close": ((4, 5, 6), (1, 5, 6)),
    "half close": ((1, 4, 5), (1, 6, 5), (6, 4, 5)),
}


def close_approach(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Three-chord approaches to the full, false, and half closes
    (ch. IV §§7-9; §§16-17 in minor). The false close V–VI doubles the
    third of VI — the realizer is forced into it by the leading note and
    the parallels."""
    from theoria.core.harmony import is_minor

    catalogue = _APPROACHES_MINOR if is_minor(key) else _APPROACHES_MAJOR
    rng = random.Random(seed)
    names = sorted(catalogue)
    picks = [
        (name, rng.choice(catalogue[name]))
        for name in (names[i % len(names)] for i in range(items))
    ]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name, plan in picks:
        chosen.append([name, list(plan)])
        chords = _validated(_realize_primary(list(plan), key, rng), key)
        labels = [degree_label(d, key) for d in plan]
        labels[0] = f"{name}: {labels[0]}"
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"close-approach-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="close-approach",
        title=f"Approaching the closes in {_key_name(key)}",
        instructions=(
            "Write each three-chord formula for four voices. At the false "
            "close (V to VI) the leading note rises and the third of VI is "
            "doubled; avoid IIa to Ia everywhere; upper parts against the "
            "bass wherever the roots move by step."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _kitson_source("31-37", "Approaches to the closes, ch. IV §§7-9, 16-18"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def _secondary_plan(rng: random.Random, items: int, minor: bool) -> list[int]:
    """A degree plan admitting the ch. IV vocabulary: I, IV, V, VI (+II in
    major), starting on I, closing through an approach chord into V-I,
    never repeating a chord and never moving IIa to Ia."""
    if items < 4:
        raise ValueError("A phrase with secondary triads needs at least 4 chords")
    pool = (1, 4, 5, 6) if minor else (1, 2, 4, 5, 6)
    approaches = (4, 6) if minor else (2, 4, 6)
    for _ in range(200):
        plan = [1]
        while len(plan) < items - 3:
            choices = [
                d
                for d in pool
                if d != plan[-1] and not (plan[-1] == 2 and d == 1)
            ]
            plan.append(rng.choice(choices))
        if plan[-1] == 5:
            continue  # V just before the approach chord reads as a stall
        approach = rng.choice([a for a in approaches if a != plan[-1]])
        plan += [approach, 5, 1]
        if not {2, 6} & set(plan):
            continue  # the chapter's whole point is II and VI — require one
        return plan
    raise RuntimeError("Could not build a secondary-triad plan")


def secondary_inner_voices(key: str = "C", items: int = 6, seed: int = 1) -> Exercise:
    """Add alto and tenor to a given soprano and bass, now with IIa and VIa
    in the vocabulary (ch. IV, Exercises (1))."""
    from theoria.core.harmony import is_minor

    rng = random.Random(seed)
    degrees = _secondary_plan(rng, items, is_minor(key))
    chords = _validated(_realize_primary(degrees, key, rng), key)
    worksheet, answer = [], []
    for number, (degree, chord) in enumerate(zip(degrees, chords), start=1):
        label = degree_label(degree, key)
        worksheet.append(_measure(number, label, [chord.bass, chord.soprano], key))
        answer.append(_measure(number, label, list(chord.pitches()), key))
    return Exercise(
        id=f"secondary-inner-voices-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="secondary-inner-voices",
        title=f"Add the inner parts (with II and VI) in {_key_name(key)}",
        instructions=(
            "Soprano and bass are given; add alto and tenor. The vocabulary "
            "now includes the supertonic and submediant triads: same habits "
            "as before, plus — never IIa to Ia, and at V to VI double the "
            "third of VI."
        ),
        key=key,
        seed=seed,
        params={"items": items, "degrees": degrees},
        sources=[
            _kitson_source("28-39", "IIa and VIa; Exercises (1), ch. IV"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. V-VI: first inversions (modules 05 and 06)

# available first inversions: IIIb stays omitted, VIIb "is very common"
_SIXTH_DEGREES = (1, 2, 4, 5, 6, 7)


def sixth_arrangement(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Arrange a first inversion over its given bass note (the chord's
    third), two ways (ch. V Ex. 88 (1); ch. VI Ex. 102 (1))."""
    rng = random.Random(seed)
    degrees = [rng.choice(_SIXTH_DEGREES) for _ in range(items)]
    worksheet, answer, number = [], [], 1
    for degree in degrees:
        voicings = _sixth_voicings(degree, key)
        by_bass: dict[str, list[FourPartChord]] = {}
        # the instructions say "double the root or the fifth": warning-free
        # voicings only (a doubled bass = doubled third is a warning, and
        # 15 of 32 answer chords used to double it)
        for voicing in voicings:
            if _kitson_chord(voicing, key):
                continue
            by_bass.setdefault(voicing.bass, []).append(voicing)
        eligible = sorted(
            bass
            for bass, group in by_bass.items()
            if len({v.soprano for v in group}) >= 2
        )
        bass = eligible[rng.randrange(len(eligible))]
        group = by_bass[bass]
        first = group[rng.randrange(len(group))]
        second = rng.choice([v for v in group if v.soprano != first.soprano])
        label = _item_label((degree, "6"), key)
        for variant, chord in enumerate((first, second), start=1):
            _validated([chord], key)
            measure_label = f"{label} ({variant})"
            worksheet.append(_measure(number, measure_label, [bass], key))
            answer.append(_measure(number, measure_label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"sixth-arrangement-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="sixth-arrangement",
        title=f"Arrange the first inversions in {_key_name(key)}",
        instructions=(
            "Each given bass note is the THIRD of its chord — the figure 6 "
            "beneath a bass means a first inversion (6/3). Add soprano, "
            "alto, and tenor two different ways: complete the chord and "
            "double the root or the fifth (never the leading note)."
        ),
        key=key,
        seed=seed,
        params={"items": items, "degrees": degrees},
        sources=[
            _kitson_source("39-43", "First inversions and their figuring, ch. V §§1-5"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# short phrases exercising the chapter's idioms: the passing VIIb between
# Ia and Ib (§6), 5/3 to 6/3 on one bass (§7), a sixth reached from a
# third-fall (§17) — each closing properly
_FIGURED_TEMPLATES = (
    (1, (7, "6"), (1, "6"), 4, 5, 1),
    (1, (1, "6"), 4, (2, "6"), 5, 1),
    (1, 6, (2, "6"), 5, 1),
    (1, (4, "6"), 5, 6, 4, 1),
)


def figured_phrase(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Phrases mixing 5/3 and 6/3 positions: soprano and bass given, add
    alto and tenor (ch. V Ex. 88 (3); ch. VI Ex. 102 (3)). `items` is the
    number of phrases."""
    rng = random.Random(seed)
    templates = [
        _FIGURED_TEMPLATES[i % len(_FIGURED_TEMPLATES)] for i in range(items)
    ]
    rng.shuffle(templates)
    worksheet, answer, number = [], [], 1
    plans = []
    for plan in templates:
        plans.append([list(p) if isinstance(p, tuple) else p for p in plan])
        options = [_item_options(item, key) for item in plan]
        chords = _validated(_realize_options(options, key, rng), key)
        for item, chord in zip(plan, chords):
            label = _item_label(item, key)
            worksheet.append(
                _measure(number, label, [chord.bass, chord.soprano], key)
            )
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"figured-phrase-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="figured-phrase",
        title=f"Root positions and first inversions in {_key_name(key)}",
        instructions=(
            "Soprano and bass are given; add alto and tenor. A label with 6 "
            "marks a first inversion — the bass carries the chord's third. "
            "Doubling follows the root-position principle; never VIIb to "
            "Va; watch the fifths where VIIb is involved."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson_source("43-47", "Uses of the first inversions, ch. V §§6-17"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# new cadence approaches with first inversions (ch. V §§18-21, ch. VI §4)
_APPROACHES_6 = {
    "full close": (((2, "6"), 5, 1), ((4, "6"), 5, 1)),
    "false close": (((2, "6"), 5, 6), ((4, "6"), 5, 6)),
    "half close": ((1, (2, "6"), 5), (1, (4, "6"), 5), (4, (1, "6"), 5)),
    "plagal close": (((1, "6"), 4, 1),),
}


def cadence_approach_6(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Cadences approached through a first inversion (ch. V §§18-21)."""
    rng = random.Random(seed)
    names = sorted(_APPROACHES_6)
    picks = [
        (name, rng.choice(_APPROACHES_6[name]))
        for name in (names[i % len(names)] for i in range(items))
    ]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name, plan in picks:
        chosen.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in plan]]
        )
        options = [_item_options(item, key) for item in plan]
        chords = _validated(_realize_options(options, key, rng), key)
        labels = [_item_label(item, key) for item in plan]
        labels[0] = f"{name}: {labels[0]}"
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"cadence-approach-6-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="cadence-approach-6",
        title=f"Cadences through first inversions in {_key_name(key)}",
        instructions=(
            "Write each formula for four voices; the chord marked 6 stands "
            "in first inversion, its bass carrying the third. The stepwise "
            "bass into the cadence is the point — smoother than root "
            "positions alone."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _kitson_source("47-48", "New approaches to the cadences, ch. V §§18-21"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. VII: the melodic minor scale (module 07)


def _melodic_chords(key: str):
    """The ch. VII vocabulary: the raised sixth harmonized as II with a
    perfect fifth or as IV with a raised third; the flattened (natural)
    seventh as III, v, or VII. Returns ({label: (root, third, fifth)},
    raised sixth name, flattened seventh name)."""
    tonic = key[0].upper() + key[1:]
    scale = m21_scale.MinorScale(tonic)  # natural minor: 7 = flattened seventh

    def tone(degree: int) -> str:
        return scale.pitchFromDegree(degree).name

    raised_sixth = m21_pitch.Pitch(tone(6)).transpose("A1").name
    chords = {
        "ii": (tone(2), tone(4), raised_sixth),
        "IV": (tone(4), raised_sixth, tone(1)),
        "III": (tone(3), tone(5), tone(7)),
        "v": (tone(5), tone(7), tone(2)),
        "VII": (tone(7), tone(2), tone(4)),
    }
    return chords, raised_sixth, tone(7)


def _melodic_options(label: str, key: str) -> list[FourPartChord]:
    """Voicings of a ch. VII chord; the raised sixth is never doubled.
    "ii6" is the supertonic in first inversion — with the soprano carrying
    the rising line, root position would drag the outer voices in parallel
    fifths."""
    chords, raised_sixth, _ = _melodic_chords(key)
    root, third, fifth = chords[label.removesuffix("6")]
    if label.endswith("6"):
        pool = _sixth_voicings_from_tones(root, third, fifth, label)
    else:
        pool = _voicings_from_tones(root, third, fifth, label)
    raised_pc = m21_pitch.Pitch(raised_sixth).pitchClass
    return [
        chord
        for chord in pool
        if sum(
            1
            for p in chord.pitches()
            if m21_pitch.Pitch(p).pitchClass == raised_pc
        )
        <= 1
    ]


def _line_pitches(key: str) -> dict[str, str]:
    """Soprano pitches of the ch. VII figures — one contiguous octave of
    the scale, placed so the line's top stays inside the soprano compass:
    5, #6, #7, 8 ascending; 8, b7, 6, 5 descending."""
    tonic = key[0].upper() + key[1:]
    octave = 3 if tonic[0] in ("A", "B") else 4
    scale = m21_scale.MinorScale(tonic).getPitches(
        f"{tonic}{octave}", f"{tonic}{octave + 1}"
    )
    return {
        "5": scale[4].nameWithOctave,
        "6": scale[5].nameWithOctave,
        "b7": scale[6].nameWithOctave,
        "8": scale[7].nameWithOctave,
        "#6": scale[5].transpose("A1").nameWithOctave,
        "#7": scale[6].transpose("A1").nameWithOctave,
    }


# (direction, soprano degrees, chord plan) — the harmonization slot marked
# None is drawn from the book's choices at generation time
_ASCENDING_LINE = ("ascending", ("5", "#6", "#7", "8"), ("i", None, "V", "i"))
_DESCENDING_LINE = ("descending", ("8", "b7", "6", "5", "5"), ("i", None, None, "V", "i"))
_RAISED_SIXTH_CHOICES = ("ii6", "IV")
_FLAT_SEVENTH_CHOICES = ("III", "v", "VII")
_SIXTH_DEGREE_CHOICES = (4, 6)  # iv or VI carries the plain sixth going down


def melodic_minor_line(key: str = "a", items: int = 2, seed: int = 1) -> Exercise:
    """Harmonize the melodic-minor figures (ch. VII): the soprano climbs
    5-#6-#7-8 or falls 8-b7-6-5; the raised sixth is harmonized as II or
    IV, the flattened seventh as III, v, or VII, and the true leading note
    returns a chord later."""
    from theoria.core.harmony import is_minor

    if not is_minor(key):
        raise ValueError("The melodic minor belongs to the minor key")
    rng = random.Random(seed)
    line = _line_pitches(key)
    worksheet, answer, number = [], [], 1
    plans = []
    for i in range(items):
        direction, degrees, plan = (
            _ASCENDING_LINE if i % 2 == 0 else _DESCENDING_LINE
        )
        # not every draw of harmonization choices can be realized under the
        # rules — re-draw until one can (deterministic: the rng advances)
        for attempt in range(20):
            labels, option_lists = [], []
            for slot_index, slot in enumerate(plan):
                if slot is not None:
                    label = degree_label(1, key) if slot == "i" else slot
                    if slot in ("i", "V"):
                        pool = _degree_options(1 if slot == "i" else 5, key)
                    else:
                        pool = _melodic_options(slot, key)
                elif direction == "ascending":
                    label = rng.choice(_RAISED_SIXTH_CHOICES)
                    pool = _melodic_options(label, key)
                elif degrees[slot_index] == "b7":
                    label = rng.choice(_FLAT_SEVENTH_CHOICES)
                    pool = _melodic_options(label, key)
                else:
                    degree = rng.choice(_SIXTH_DEGREE_CHOICES)
                    label = degree_label(degree, key)
                    pool = _degree_options(degree, key)
                soprano = line[degrees[slot_index]]
                pool = [v for v in pool if v.soprano == soprano]
                labels.append(label)
                option_lists.append(pool)
            try:
                chords = _validated(_realize_options(option_lists, key, rng), key)
                break
            except ValueError:
                continue
        else:
            raise RuntimeError(
                f"No realizable {direction} melodic-minor line in {key} (seed {seed})"
            )
        plans.append([direction, labels])
        for slot_index, (label, chord) in enumerate(zip(labels, chords)):
            given = slot_index == 0
            worksheet.append(
                _measure(
                    number,
                    label if given else "?",
                    list(chord.pitches()) if given else [chord.soprano],
                    key,
                )
            )
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"melodic-minor-line-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="melodic-minor-line",
        title=f"Harmonize the melodic minor in {_key_name(key)}",
        instructions=(
            "The soprano is given; harmonize it in four voices. Going up, "
            "the raised sixth avoids the augmented second — harmonize it as "
            "II (with its perfect fifth) or IV (with its raised third), and "
            "never double it. Coming down, the flattened seventh serves III, "
            "v, or VII; the true leading note returns a chord later. The two "
            "forms of a degree never meet in consecutive chords."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson_source("56-59", "The melodic minor scale, ch. VII"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. VIII-IX: unaccented diatonic passing notes (modules 08 and 09)


def _passing_tone(from_pitch: str, to_pitch: str, key: str) -> str:
    """The diatonic tone filling a third, spelled so that neither step is an
    augmented second — which reproduces the ch. IX table: G natural between
    F and A, F sharp between E and G sharp (in A minor)."""
    tonic = key[0].upper() + key[1:]
    scale = (
        m21_scale.MinorScale(tonic) if is_minor(key) else m21_scale.MajorScale(tonic)
    )
    low, high = sorted(
        (m21_pitch.Pitch(from_pitch), m21_pitch.Pitch(to_pitch)),
        key=lambda p: p.ps,
    )
    middle_letter = "CDEFGAB"[("CDEFGAB".index(low.step) + 1) % 7]
    base = next(p.name for p in scale.getPitches("C4", "B4") if p.step == middle_letter)
    for name in (base, m21_pitch.Pitch(base).transpose("A1").name):
        candidate = m21_pitch.Pitch(f"{name}{low.octave}")
        if candidate.ps <= low.ps:
            candidate.octave += 1
        steps = (
            m21_interval.Interval(low, candidate).simpleName,
            m21_interval.Interval(candidate, high).simpleName,
        )
        if all(s in ("m2", "M2") for s in steps):
            return candidate.nameWithOctave
    raise ValueError(f"No diatonic passing tone between {from_pitch} and {to_pitch}")


def _passing_measures(
    number: int,
    label: str,
    chord: FourPartChord,
    passing: str,
    key: str,
    given: tuple[str, ...] = ("soprano", "alto", "tenor", "bass"),
):
    """A measure pair where the soprano walks harmony-tone-then-passing-tone
    in halves while the written lower voices hold whole notes. `given`
    selects the voices to write (worksheet variants); the rest rest."""
    treble, bass = _measure_pair(number, key)
    treble.insert(0, m21_expressions.TextExpression(label))
    if "soprano" in given:
        line = m21_stream.Voice()
        line.append(m21_note.Note(chord.soprano, quarterLength=2.0))
        line.append(m21_note.Note(passing, quarterLength=2.0))
        treble.insert(0, line)
    held = [
        pitch
        for voice, pitch in (("tenor", chord.tenor), ("alto", chord.alto))
        if voice in given
    ]
    if held:
        others = m21_stream.Voice()
        others.append(m21_chord.Chord(held, quarterLength=4.0))
        treble.insert(0, others)
    if "soprano" not in given and not held:
        treble.append(m21_note.Rest(quarterLength=4.0))
    if "bass" in given:
        bass.append(m21_chord.Chord([chord.bass], quarterLength=4.0))
    else:
        bass.append(m21_note.Rest(quarterLength=4.0))
    return treble, bass


# chord pairs whose soprano can walk a third: the book's stock progressions,
# plus the ch. IX specials (iv-VI with G natural, V repositioned with F#)
_PASSING_PAIRS_MAJOR = ((1, 5), (5, 1), (4, 1), (1, 4), (2, 5), (6, 5))
_PASSING_PAIRS_MINOR = ((1, 5), (5, 1), (4, 1), (1, 4), (4, 6), (6, 5), (5, 5))


def _realize_passing(pair, key: str, rng: random.Random):
    """A two-chord connection whose soprano moves a third, with the passing
    tone that fills it — every rule checked, including the passing-note
    rules themselves."""

    def clean(pool):
        return [
            v
            for v in pool
            if not any(
                x.severity == Severity.ERROR for x in _kitson_chord(v, key)
            )
        ]

    def warnings(chord):
        return len(_kitson_chord(chord, key))

    firsts = clean(_degree_options(pair[0], key))
    seconds = clean(_degree_options(pair[1], key))
    # rank like _realize_options: fewest warnings first (a doubled major
    # third is a warning, not an error — a plain shuffle let C3-E3-E4-G4
    # through when C3-G3-E4-G4 was available), the seeded rng breaks ties
    firsts.sort(key=lambda v: (warnings(v), rng.random()))
    for first in firsts:
        candidates = []
        for second in seconds:
            if pair[0] == pair[1] and second.pitches() == first.pitches():
                continue
            if abs(_generic_leap(first.soprano, second.soprano).generic.directed) != 3:
                continue
            connection = _kitson_connection(first, second, key)
            if any(x.severity == Severity.ERROR for x in connection):
                continue
            try:
                passing = _passing_tone(first.soprano, second.soprano, key)
            except ValueError:
                continue
            if any(
                x.severity == Severity.ERROR
                for x in _kitson_passing(first, second, "soprano", passing, key)
            ):
                continue
            motion = sum(
                abs(semitones_between(a, b))
                for a, b in zip(first.pitches()[1:], second.pitches()[1:])
            )
            candidates.append((len(connection) + warnings(second), motion, rng.random(), second, passing))
        if candidates:
            *_, second, passing = min(candidates, key=lambda item: item[:3])
            _validated([first, second], key)
            return first, second, passing
    raise ValueError(f"No passing-note connection for {pair} in {key}")


def _passing_items(key: str, items: int, rng: random.Random):
    pairs = _PASSING_PAIRS_MINOR if is_minor(key) else _PASSING_PAIRS_MAJOR
    chosen = []
    for _ in range(items):
        for _ in range(20):
            pair = pairs[rng.randrange(len(pairs))]
            try:
                chosen.append((pair, *_realize_passing(pair, key, rng)))
                break
            except ValueError:
                continue
        else:
            raise RuntimeError(f"No realizable passing-note pair in {key}")
    return chosen


def passing_rewrite(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Re-write a two-chord progression, filling the soprano's third with an
    unaccented passing note (ch. VIII Ex. 121 (1); ch. IX Ex. 127 (1))."""
    rng = random.Random(seed)
    chosen = _passing_items(key, items, rng)
    worksheet, answer, number = [], [], 1
    plans = []
    for pair, first, second, passing in chosen:
        plans.append([list(pair), passing])
        first_label = degree_label(pair[0], key)
        second_label = degree_label(pair[1], key)
        worksheet.append(_measure(number, first_label, list(first.pitches()), key))
        answer.append(
            _passing_measures(number, first_label, first, passing, key)
        )
        number += 1
        worksheet.append(_measure(number, second_label, list(second.pitches()), key))
        answer.append(_measure(number, second_label, list(second.pitches()), key))
        number += 1
    return Exercise(
        id=f"passing-rewrite-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="passing-rewrite",
        title=f"Add the passing notes in {_key_name(key)}",
        instructions=(
            "Each pair of chords is given complete; the soprano moves by a "
            "third. Re-write the passage, filling the third with an "
            "unaccented diatonic passing note on the weak half of the "
            "measure. A passing note is approached and quitted by step in "
            "one direction, never makes an augmented second, and must not "
            "produce consecutive fifths."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson_source(
                "60-67" if not is_minor(key) else "68-72",
                "Unaccented diatonic passing notes",
            ),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def passing_inner_voices(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Add alto and tenor beneath a soprano that carries passing notes
    (ch. VIII Ex. 121 (2): unaccented notes approached and quitted by step
    are passing notes)."""
    rng = random.Random(seed)
    chosen = _passing_items(key, items, rng)
    worksheet, answer, number = [], [], 1
    plans = []
    for pair, first, second, passing in chosen:
        plans.append([list(pair), passing])
        first_label = degree_label(pair[0], key)
        second_label = degree_label(pair[1], key)
        worksheet.append(
            _passing_measures(
                number, first_label, first, passing, key, given=("soprano", "bass")
            )
        )
        answer.append(_passing_measures(number, first_label, first, passing, key))
        number += 1
        worksheet.append(
            _measure(number, second_label, [second.bass, second.soprano], key)
        )
        answer.append(_measure(number, second_label, list(second.pitches()), key))
        number += 1
    return Exercise(
        id=f"passing-inner-voices-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="passing-inner-voices",
        title=f"Add the inner parts under a moving soprano in {_key_name(key)}",
        instructions=(
            "Soprano and bass are given; the unaccented soprano note "
            "approached and quitted by step is a passing note — no chord of "
            "its own. Add alto and tenor as whole notes beneath the moving "
            "line, all the usual rules holding."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson_source(
                "60-67" if not is_minor(key) else "68-72",
                "Unaccented diatonic passing notes — adding parts",
            ),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. X: the chord of the six-four (module 10)

# closes decorated by the cadential six-four (ch. X §3, Ex. 130): in the
# perfect and false closes the 6/4 decorates the penultimate chord, in the
# half and plagal closes the final one
_DECORATED_CLOSES = {
    "perfect": ((4, (1, "6/4"), 5, 1), (2, (1, "6/4"), 5, 1), ((2, "6"), (1, "6/4"), 5, 1)),
    "false": ((4, (1, "6/4"), 5, 6), ((2, "6"), (1, "6/4"), 5, 6)),
    "half": ((1, (1, "6/4"), 5), (4, (1, "6/4"), 5)),
    "plagal": ((4, (4, "6/4"), 1),),
}
_DECORATED_CLOSES_MINOR = {
    "perfect": ((4, (1, "6/4"), 5, 1), ((2, "6"), (1, "6/4"), 5, 1)),
    "false": ((4, (1, "6/4"), 5, 6),),
    "half": ((1, (1, "6/4"), 5), (4, (1, "6/4"), 5)),
    "plagal": ((4, (4, "6/4"), 1),),
}


def decorated_close(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Write closes decorated by the cadential six-four (ch. X §3): the
    sixth falls to the fifth, the fourth to the third, over a doubled bass."""
    catalogue = _DECORATED_CLOSES_MINOR if is_minor(key) else _DECORATED_CLOSES
    rng = random.Random(seed)
    names = sorted(catalogue)
    picks = [
        (name, rng.choice(catalogue[name]))
        for name in (names[i % len(names)] for i in range(items))
    ]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name, plan in picks:
        chosen.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in plan]]
        )
        options = [_item_options(item, key) for item in plan]
        chords = _validated(_realize_options(options, key, rng), key)
        labels = [_item_label(item, key) for item in plan]
        labels[0] = f"{name} close: {labels[0]}"
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"decorated-close-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="decorated-close",
        title=f"Closes decorated by the six-four in {_key_name(key)}",
        instructions=(
            "Write each close with its cadential six-four. The six-four "
            "stands on the tonic or dominant bass only, more strongly "
            "accented than the chord that resolves it: the sixth falls to "
            "the fifth, the fourth to the third, and the bass note is "
            "doubled in both chords."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _kitson_source("73-76", "The cadential six-four, ch. X §3"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def _passing_64_cell(key: str, rng: random.Random):
    """A passing six-four with its voice exchange: the soprano takes the
    bass's three notes in reverse order (ch. X §4)."""
    degree = rng.choice((1, 4))
    downward = rng.random() < 0.5
    outer = [(degree, ""), None, (degree, "6")]
    if downward:
        outer.reverse()
    mid_degree = 5 if degree == 1 else 1  # the chord whose fifth is the walked step
    plan = [outer[0], (mid_degree, "6/4"), outer[2]]
    pcs, _ = chord_tones(degree, key)
    root_pc, third_pc = pcs[0], pcs[1]
    # the exchanged middle note is the walked bass step itself — the fifth
    # of the six-four's own chord
    passing_pc = chord_tones(mid_degree, key)[0][2]
    soprano_pcs = [third_pc, passing_pc, root_pc]
    if downward:
        soprano_pcs.reverse()
    option_lists = []
    for item, soprano_pc in zip(plan, soprano_pcs):
        pool = [
            v
            for v in _item_options(item, key)
            if m21_pitch.Pitch(v.soprano).pitchClass == soprano_pc
        ]
        option_lists.append(pool)
    labels = [_item_label(item, key) for item in plan]
    return plan, labels, option_lists


def _auxiliary_64_cell(key: str, rng: random.Random):
    """An auxiliary six-four: the bass stands still while the sixth and
    fourth wave above it — tonic or dominant basses only (ch. X §5)."""
    degree = rng.choice((1, 5))
    mid_degree = 4 if degree == 1 else 1  # the chord whose fifth is that bass
    plan = [(degree, ""), (mid_degree, "6/4"), (degree, "")]
    firsts = _item_options(plan[0], key)
    # fewest warnings first, seeded ties (see _realize_passing)
    firsts.sort(key=lambda v: (len(_kitson_chord(v, key)), rng.random()))
    for first in firsts:
        mids = [
            v for v in _item_options(plan[1], key) if v.bass == first.bass
        ]
        lasts = [
            v for v in _item_options(plan[2], key) if v.bass == first.bass
        ]
        if mids and lasts:
            return plan, [_item_label(i, key) for i in plan], [[first], mids, lasts]
    raise ValueError(f"No auxiliary six-four available in {key}")


def _arpeggio_64_cell(key: str, rng: random.Random):
    """An arpeggio six-four: the bass walks the chord itself (ch. X §6)."""
    degree = rng.choice((1, 4, 5))
    plan = [(degree, ""), (degree, "6"), (degree, "6/4")]
    return plan, [_item_label(i, key) for i in plan], [
        _item_options(item, key) for item in plan
    ]


_SIX_FOUR_WAYS = ("passing", "auxiliary", "arpeggio")


def six_four_ways(key: str = "C", items: int = 3, seed: int = 1) -> Exercise:
    """The other three six-fours (ch. X §§4-6): passing (with the soprano
    exchanging notes with the bass), auxiliary (bass at a standstill), and
    arpeggio (the bass walking its own chord)."""
    rng = random.Random(seed)
    ways = [_SIX_FOUR_WAYS[i % len(_SIX_FOUR_WAYS)] for i in range(items)]
    rng.shuffle(ways)
    builders = {
        "passing": _passing_64_cell,
        "auxiliary": _auxiliary_64_cell,
        "arpeggio": _arpeggio_64_cell,
    }
    worksheet, answer, number = [], [], 1
    chosen = []
    for way in ways:
        for _ in range(20):
            try:
                plan, labels, option_lists = builders[way](key, rng)
                chords = _validated(_realize_options(option_lists, key, rng), key)
                break
            except ValueError:
                continue
        else:
            raise RuntimeError(f"No realizable {way} six-four in {key}")
        chosen.append(
            [way, [list(p) if isinstance(p, tuple) else p for p in plan]]
        )
        labels[0] = f"{way}: {labels[0]}"
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"six-four-ways-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="six-four-ways",
        title=f"The six-four's other uses in {_key_name(key)}",
        instructions=(
            "Realize each cell. Passing: the six-four stands between two "
            "positions of one chord, the soprano taking the bass's notes in "
            "reverse order. Auxiliary: the bass holds while the sixth and "
            "fourth wave above it. Arpeggio: the bass walks its own chord. "
            "Use the six-four sparingly — it must always account for itself."
        ),
        key=key,
        seed=seed,
        params={"items": items, "ways": chosen},
        sources=[
            _kitson_source("74-76", "Passing, auxiliary, and arpeggio six-fours, ch. X §§4-6"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. XI: accented passing notes (module 11)


def _accented_measures(
    number: int, label: str, chord: FourPartChord, accented: str, key: str
):
    """A measure where the soprano strikes the accented passing note WITH
    the chord and resolves onto its written tone: discord on the strong
    half, resolution on the weak."""
    treble, bass = _measure_pair(number, key)
    treble.insert(0, m21_expressions.TextExpression(label))
    line = m21_stream.Voice()
    line.append(m21_note.Note(accented, quarterLength=2.0))
    line.append(m21_note.Note(chord.soprano, quarterLength=2.0))
    treble.insert(0, line)
    others = m21_stream.Voice()
    others.append(m21_chord.Chord([chord.tenor, chord.alto], quarterLength=4.0))
    treble.insert(0, others)
    bass.append(m21_chord.Chord([chord.bass], quarterLength=4.0))
    return treble, bass


def _realize_accented(pair, key: str, rng: random.Random):
    """A two-chord connection whose soprano falls a third, the middle tone
    struck WITH the arrival chord — filtered by the ch. XI strike rules."""

    def clean(pool):
        return [
            v
            for v in pool
            if not any(
                x.severity == Severity.ERROR for x in _kitson_chord(v, key)
            )
        ]

    from theoria.rules.kitson import check_accented_passing

    firsts = clean(_degree_options(pair[0], key))
    seconds = clean(_item_options(pair[1], key))
    # fewest warnings first, seeded ties (see _realize_passing)
    firsts.sort(key=lambda v: (len(_kitson_chord(v, key)), rng.random()))
    for first in firsts:
        candidates = []
        for second in seconds:
            leap = _generic_leap(first.soprano, second.soprano)
            if leap.generic.directed != -3:  # accented passing is best falling
                continue
            if any(
                x.severity == Severity.ERROR
                for x in _kitson_connection(first, second, key)
            ):
                continue
            try:
                accented = _passing_tone(first.soprano, second.soprano, key)
            except ValueError:
                continue
            if any(
                x.severity == Severity.ERROR
                for x in check_accented_passing(second, "soprano", accented, key)
            ):
                continue
            motion = sum(
                abs(semitones_between(a, b))
                for a, b in zip(first.pitches()[1:], second.pitches()[1:])
            )
            candidates.append((len(_kitson_chord(second, key)), motion, rng.random(), second, accented))
        if candidates:
            *_, second, accented = min(candidates, key=lambda item: item[:3])
            _validated([first, second], key)
            return first, second, accented
    raise ValueError(f"No accented-passing connection for {pair} in {key}")


# only pairs where the soprano can fall a third into the arrival chord
# WITHOUT dropping the leading note or striking the fourth against the
# third (V-I is out: B-A-G in the soprano drops the leading note)
_ACCENTED_PAIRS_MAJOR = ((1, 4), (4, 5), (1, (2, "6")), (6, (2, "6")))
_ACCENTED_PAIRS_MINOR = ((1, 4), (4, 5), (1, (2, "6")), (6, (2, "6")))


def accented_passing(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Re-write two-chord progressions, striking the passing note WITH the
    second chord and resolving it downward (ch. XI Ex. 148 (1))."""
    pairs = _ACCENTED_PAIRS_MINOR if is_minor(key) else _ACCENTED_PAIRS_MAJOR
    rng = random.Random(seed)
    worksheet, answer, number = [], [], 1
    plans = []
    for _ in range(items):
        for _ in range(20):
            pair = pairs[rng.randrange(len(pairs))]
            try:
                first, second, accented = _realize_accented(pair, key, rng)
                break
            except ValueError:
                continue
        else:
            raise RuntimeError(f"No realizable accented passing in {key}")
        plans.append(
            [
                [list(p) if isinstance(p, tuple) else p for p in pair],
                accented,
            ]
        )
        first_label = _item_label(pair[0], key)
        second_label = _item_label(pair[1], key)
        worksheet.append(_measure(number, first_label, list(first.pitches()), key))
        answer.append(_measure(number, first_label, list(first.pitches()), key))
        number += 1
        worksheet.append(_measure(number, second_label, list(second.pitches()), key))
        answer.append(_accented_measures(number, second_label, second, accented, key))
        number += 1
    return Exercise(
        id=f"accented-passing-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="accented-passing",
        title=f"Accented passing notes in {_key_name(key)}",
        instructions=(
            "The soprano falls a third between the chords. Re-write each "
            "pair, striking the intermediate note WITH the second chord — "
            "on the strong half — and resolving it down by step. Never "
            "strike the discord against its own resolution note unless "
            "that note lies in the bass."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson_source("82-85", "Accented passing notes, ch. XI"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. XII: the chord of the dominant seventh (module 12)

# each cell shows one form of the chord with its proper resolution
_SEVENTH_CELLS = (
    ("root to I", (1, (5, "7"), 1)),
    ("root to vi", (1, (5, "7"), 6)),
    ("first inversion", (1, (5, "6/5"), 1)),
    ("second inversion", (1, (5, "4/3"), (1, "6"))),
    ("third inversion", (1, (5, "2"), (1, "6"))),
)


def dominant_seventh(key: str = "C", items: int = 5, seed: int = 1) -> Exercise:
    """The dominant seventh in all its positions, each resolved by its own
    rule: the seventh falls (or rises in parallels from the 4/3), the
    leading note rises, the 2 lands on I6 (ch. XII)."""
    rng = random.Random(seed)
    picks = [_SEVENTH_CELLS[i % len(_SEVENTH_CELLS)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name, plan in picks:
        chosen.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in plan]]
        )
        options = [_item_options(item, key) for item in plan]
        chords = _validated(_realize_options(options, key, rng), key)
        labels = [_item_label(item, key) for item in plan]
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"dominant-seventh-kitson-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="dominant-seventh-kitson",
        title=f"The dominant seventh in {_key_name(key)}",
        instructions=(
            "Write each cell: the dominant seventh in the position named, "
            "properly quitted. The seventh falls one step (from the 4/3 it "
            "may rise in parallels with the bass); the leading note rises; "
            "the 2 sends its bass down to a chord of the sixth. In root "
            "position the fifth may be omitted and the root doubled."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _kitson_source("86-93", "The chord of the dominant seventh, ch. XII"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. XIII: diminished and augmented triads in root position (module 13)

# every cell approaches the discord through a chord that can prepare it —
# the KIT-DIM5/AUG5 rules then force the preparation and resolution
_DISCORD_CELLS_MAJOR = (
    ("vii° prepared", (2, (7, ""), 1)),
    ("vii° prepared", (4, (7, ""), 1)),
    ("vii° prepared", ((2, "6"), (7, ""), 1)),
)
_DISCORD_CELLS_MINOR = (
    ("ii° prepared", (4, (2, ""), 5)),
    ("ii° prepared", (6, (2, ""), 5)),
    ("vii° prepared", (4, (7, ""), 1)),
    ("III+ prepared", (5, (3, "+"), 6)),
    ("III+ prepared", (5, (3, "+"), 1)),
)


def discord_triads(key: str = "C", items: int = 3, seed: int = 1) -> Exercise:
    """The diminished (and, in minor, augmented) triads in root position:
    the fifth over the bass is a discord — prepared in the same part,
    resolved by step, never doubled (ch. XIII)."""
    cells = _DISCORD_CELLS_MINOR if is_minor(key) else _DISCORD_CELLS_MAJOR
    rng = random.Random(seed)
    picks = [cells[i % len(cells)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name, plan in picks:
        chosen.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in plan]]
        )
        options = [_item_options(item, key) for item in plan]
        chords = _validated(_realize_options(options, key, rng), key)
        labels = [_item_label(item, key) for item in plan]
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"discord-triads-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="discord-triads",
        title=f"The discord triads in {_key_name(key)}",
        instructions=(
            "Write each cell. The diminished fifth over the bass must "
            "already stand in the same part in the chord before "
            "(preparation), must fall one step into the chord after "
            "(resolution), and is never doubled. The augmented fifth — the "
            "leading note itself — is prepared the same way and rises."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _kitson_source("94-97", "Diminished and augmented triads, ch. XIII"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. XIV: the mediant triad in the major key (module 14)

_MEDIANT_CELLS = (
    ("common tones", (1, 3, 6)),
    ("descending scale", (1, 3, 4)),
    ("consecutive sixths", ((1, "6"), (3, "6"), (4, "6"))),
    ("veiled dominant", (4, (3, "6"), 1)),
)

_VOICE_NAMES = ("bass", "tenor", "alto", "soprano")


def _fifth_omitted_voicings(degree: int, key: str) -> list[FourPartChord]:
    """Root-position voicings with the fifth omitted and the root tripled
    (ch. II §6: 'sometimes the fifth from the root may be omitted') — the
    resolution chord that dominant-flavoured discords often need."""
    pcs, names = chord_tones(degree, key)
    root, third, _ = (names[pc] for pc in pcs)
    label = degree_label(degree, key)
    upper_orders = sorted(set(permutations((root, root, third))))
    voicings = []
    for tenor_tone, alto_tone, soprano_tone in upper_orders:
        for bass in _compass_pitches(root, "bass"):
            for tenor in _compass_pitches(tenor_tone, "tenor"):
                if semitones_between(bass, tenor) < 0:
                    continue
                for alto in _compass_pitches(alto_tone, "alto"):
                    if not 0 <= semitones_between(tenor, alto) <= 12:
                        continue
                    for soprano in _compass_pitches(soprano_tone, "soprano"):
                        if not 0 <= semitones_between(alto, soprano) <= 12:
                            continue
                        voicings.append(
                            FourPartChord(soprano, alto, tenor, bass, roman=label)
                        )
    return voicings


def _veiled_dominant_cell(plan, key: str, rng: random.Random):
    """Realize approach - iii6 - I with the §3 proviso pinned: the voice
    carrying the sixth above the mediant's bass must fall a step or a third
    into the final chord (the motion-minimizing search would rather hold
    it, since that tone is also the tonic chord's third)."""
    def clean(pool):
        return [
            v
            for v in pool
            if not any(
                x.severity == Severity.ERROR for x in _kitson_chord(v, key)
            )
        ]

    mediants = clean(_item_options(plan[1], key))
    rng.shuffle(mediants)
    approach_pool = clean(_item_options(plan[0], key))
    # the falling sixth + rising leading note leave no voice for the fifth:
    # like V7, the veiled dominant resolves onto a fifth-omitted tonic
    final_pool = clean(
        _item_options(plan[2], key) + _fifth_omitted_voicings(plan[2], key)
    )
    for mediant in mediants:
        pitches = dict(zip(_VOICE_NAMES, mediant.pitches()))
        sixth_voice = next(
            (
                v
                for v in ("tenor", "alto", "soprano")
                if _generic_leap(mediant.bass, pitches[v]).generic.simpleUndirected
                == 6
            ),
            None,
        )
        if sixth_voice is None:
            continue
        held = pitches[sixth_voice]
        finals = [
            v
            for v in final_pool
            if -4
            <= semitones_between(
                held, dict(zip(_VOICE_NAMES, v.pitches()))[sixth_voice]
            )
            <= -1
        ]
        if not finals:
            continue
        try:
            return _validated(
                _realize_options([approach_pool, [mediant], finals], key, rng), key
            )
        except ValueError:
            continue
    raise RuntimeError(f"No realizable veiled-dominant cell in {key}")


def mediant_uses(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """The mediant triad's sanctioned uses (ch. XIV): root position between
    common-tone neighbours, the descending-scale fall to IV, consecutive
    first inversions, and iii6 read as a dominant with displaced fifth."""
    if is_minor(key):
        raise ValueError("Kitson's ch. XIV treats the mediant of the MAJOR key")
    rng = random.Random(seed)
    picks = [_MEDIANT_CELLS[i % len(_MEDIANT_CELLS)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name, plan in picks:
        if name == "veiled dominant":
            chords = _veiled_dominant_cell(plan, key, rng)
        else:
            options = [_item_options(item, key) for item in plan]
            chords = _validated(_realize_options(options, key, rng), key)
        chosen.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in plan]]
        )
        labels = [_item_label(item, key) for item in plan]
        labels[0] = f"{name}: {labels[0]}"
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"mediant-uses-{key.lower()}-s{seed}-n{items}",
        type="mediant-uses",
        title=f"The mediant triad in {_key_name(key)}",
        instructions=(
            "Write each cell. In root position the mediant keeps a common "
            "tone with both neighbours — except falling to IV under the "
            "descending scale. As iii6 it may stand wherever the dominant "
            "could, provided the sixth above the bass falls a step or a "
            "third."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _kitson_source("98-100", "The mediant triad in the major key, ch. XIV"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. XV: auxiliary notes (module 15)


def _auxiliary_measures(
    number: int, label: str, chord: FourPartChord, auxiliary: str, key: str
):
    """A measure where the soprano leaves its tone for the auxiliary and
    returns: half, then quarter + quarter, over held whole notes."""
    treble, bass = _measure_pair(number, key)
    treble.insert(0, m21_expressions.TextExpression(label))
    line = m21_stream.Voice()
    line.append(m21_note.Note(chord.soprano, quarterLength=2.0))
    line.append(m21_note.Note(auxiliary, quarterLength=1.0))
    line.append(m21_note.Note(chord.soprano, quarterLength=1.0))
    treble.insert(0, line)
    others = m21_stream.Voice()
    others.append(m21_chord.Chord([chord.tenor, chord.alto], quarterLength=4.0))
    treble.insert(0, others)
    bass.append(m21_chord.Chord([chord.bass], quarterLength=4.0))
    return treble, bass


def _auxiliary_for(chord: FourPartChord, above: bool, key: str) -> str:
    """The legal auxiliary a step from the soprano tone: diatonic above
    (spelled around the augmented second in minor), semitone-or-tone below
    per the ch. XV distance rules — validated by the checker."""
    from theoria.rules.kitson import check_auxiliary

    tone = m21_pitch.Pitch(chord.soprano)
    letter_index = "CDEFGAB".index(tone.step)
    letter = "CDEFGAB"[(letter_index + 1) % 7] if above else "CDEFGAB"[letter_index - 1]
    tonic = key[0].upper() + key[1:]
    scale = (
        m21_scale.MinorScale(tonic) if is_minor(key) else m21_scale.MajorScale(tonic)
    )
    base = next(p.name for p in scale.getPitches("C4", "B4") if p.step == letter)
    candidates = [base]
    shift = "A1" if above and is_minor(key) else "-A1"
    candidates.append(m21_pitch.Pitch(base).transpose(shift).name)
    for name in candidates:
        candidate = m21_pitch.Pitch(f"{name}{tone.octave}")
        if above and candidate.ps <= tone.ps:
            candidate.octave += 1
        if not above and candidate.ps >= tone.ps:
            candidate.octave -= 1
        if not any(
            v.severity == Severity.ERROR
            for v in check_auxiliary(chord, "soprano", candidate.nameWithOctave, key)
        ):
            return candidate.nameWithOctave
    raise ValueError(f"No legal auxiliary {'above' if above else 'below'} {tone}")


def auxiliary_decoration(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Decorate plain chords with auxiliary notes (ch. XV Ex. 180 (2)): the
    soprano leaves its tone by step and returns to it."""
    rng = random.Random(seed)
    worksheet, answer, number = [], [], 1
    plans = []
    for i in range(items):
        above = i % 2 == 0
        for _ in range(40):
            degree = rng.choice((1, 4, 5, 6))
            pool = [
                v
                for v in _degree_options(degree, key)
                if not any(
                    x.severity == Severity.ERROR for x in _kitson_chord(v, key)
                )
            ]
            # warning-free voicings only when there are any (no needless
            # doubled thirds in the given chord)
            fewest = min(len(_kitson_chord(v, key)) for v in pool)
            pool = [v for v in pool if len(_kitson_chord(v, key)) == fewest]
            chord = pool[rng.randrange(len(pool))]
            try:
                auxiliary = _auxiliary_for(chord, above, key)
                break
            except ValueError:
                continue
        else:
            raise RuntimeError(f"No decorable chord found in {key}")
        _validated([chord], key)
        plans.append(
            [degree_label(degree, key), "upper" if above else "lower", auxiliary]
        )
        # say which neighbour: upper and lower are both legal, and the app
        # accepts only the one in the answer key
        label = f"{degree_label(degree, key)} ({'upper' if above else 'lower'})"
        worksheet.append(_measure(number, label, list(chord.pitches()), key))
        answer.append(_auxiliary_measures(number, label, chord, auxiliary, key))
        number += 1
    return Exercise(
        id=f"auxiliary-decoration-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="auxiliary-decoration",
        title=f"Auxiliary notes in {_key_name(key)}",
        instructions=(
            "Re-write each chord, letting the soprano leave its tone by "
            "step and return to it. Upper auxiliaries are diatonic; lower "
            "ones lie a semitone below a root or fifth, a tone or semitone "
            "below a third. The harmony holds beneath the ornament."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson_source("101-105", "Auxiliary notes, ch. XV"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


KITSON_GENERATORS = {
    "interval-spelling": interval_spelling,
    "ear-test": ear_test,
    "primary-arrangement": primary_arrangement,
    "primary-inner-voices": primary_inner_voices,
    "cadence-writing": cadence_writing,
    "picardy-close": picardy_close,
    "close-approach": close_approach,
    "secondary-inner-voices": secondary_inner_voices,
    "sixth-arrangement": sixth_arrangement,
    "figured-phrase": figured_phrase,
    "cadence-approach-6": cadence_approach_6,
    "melodic-minor-line": melodic_minor_line,
    "passing-rewrite": passing_rewrite,
    "passing-inner-voices": passing_inner_voices,
    "decorated-close": decorated_close,
    "six-four-ways": six_four_ways,
    "accented-passing": accented_passing,
    "dominant-seventh-kitson": dominant_seventh,
    "discord-triads": discord_triads,
    "mediant-uses": mediant_uses,
    "auxiliary-decoration": auxiliary_decoration,
}
