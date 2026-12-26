"""Seeded exercise generators for elementary-2 (Kitson, Elementary Harmony
II). The OMR of the Part II scan is as unreliable as Part I's, so — same
strategy as elementary-1 — exercises are reconstructed from the text: the
chapter's idioms are short (3-7 chords) and the realizer produces them
exactly, checked against the Part II rule layer (`theoria.rules.kitson2`).

Module 01 covers ch. I, the diatonic chords of the seventh: preparation and
resolution cells, chains of sevenths in sequence, II7 approaching the
cadences, and phrases for adding the inner voices.
"""

from __future__ import annotations

import random
from dataclasses import replace
from functools import partial
from itertools import permutations

from music21 import chord as m21_chord
from music21 import expressions as m21_expressions
from music21 import note as m21_note
from music21 import pitch as m21_pitch
from music21 import stream as m21_stream

from theoria.core import FourPartChord, Progression
from theoria.core.harmony import (
    degree_label,
    diatonic_seventh_tones,
    is_minor,
)
from theoria.core.pitches import semitones_between
from theoria.exercises.generators import _key_name, _measure, _measure_pair, _score
from theoria.exercises.kitson import (
    _auxiliary_for,
    _compass_pitches,
    _degree_options,
    _item_label,
    _item_options,
    _realize_options,
)
from theoria.exercises.model import Exercise, SourceRef
from theoria.rules import Severity
from theoria.rules import kitson2 as rules2
from theoria.rules.model import ELEMENTARY_HARMONY_1920_PART2

KITSON2_SCAN_URL = "https://archive.org/details/elementaryharmon02kits"

_SEVENTH_FIGURES = ("7", "6/5", "4/3", "2")


def _kitson2_source(pages: str, note: str) -> SourceRef:
    return SourceRef(
        work=ELEMENTARY_HARMONY_1920_PART2,
        pages=pages,
        url=KITSON2_SCAN_URL,
        note=note,
    )


def _seventh_label(degree: int, key: str, figure: str = "7") -> str:
    """Modern label of a diatonic seventh: the half-diminished chords (vii in
    major, ii in minor) trade ° for ø — iiø7, viiø7."""
    base = degree_label(degree, key)
    if (degree == 7 and not is_minor(key)) or (degree == 2 and is_minor(key)):
        base = base.replace("°", "ø")
    return f"{base}{figure}"


def _diatonic_seventh_voicings(
    degree: int, key: str, figure: str
) -> list[FourPartChord]:
    """SATB voicings of a strictly diatonic seventh chord, the bass fixed by
    the figure (7 = root, 6/5 = third, 4/3 = fifth, 2 = seventh). In root
    position the fifth may be omitted and the root doubled — the chain of
    sevenths alternates complete and incomplete chords."""
    pcs, names = diatonic_seventh_tones(degree, key)
    root, third, fifth, seventh = (names[pc] for pc in pcs)
    bass_tone = {"7": root, "6/5": third, "4/3": fifth, "2": seventh}[figure]
    upper_sets = {
        tuple(tone for tone in (root, third, fifth, seventh) if tone != bass_tone)
    }
    if figure == "7":
        upper_sets.add((root, third, seventh))  # fifth omitted, root doubled
    label = _seventh_label(degree, key, figure)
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


def _diminished_seventh_voicings(key: str) -> list[FourPartChord]:
    """The true diminished seventh on the leading note (ch. II §§2(c), 4):
    diatonic in the harmonic minor, borrowed into the tonic major — where
    its flattened seventh makes it a chromatic discord. Root position."""
    from theoria.core.harmony import chord_tones

    pcs, names = chord_tones(7, key, seventh=True)
    root, third, fifth, seventh = (names[pc] for pc in pcs)
    upper_orders = sorted(set(permutations((third, fifth, seventh))))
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
                            FourPartChord(soprano, alto, tenor, bass, roman="vii°7")
                        )
    return voicings


def _four_tone_voicings(
    bass_tone: str, upper_tones: tuple[str, str, str], label: str
) -> list[FourPartChord]:
    """SATB voicings with a fixed bass tone and the three upper tones each
    sounding once (no doubling) — the shape of Kitson's own figures for the
    raised-sixth and borrowed chords."""
    voicings = []
    for tenor_tone, alto_tone, soprano_tone in sorted(
        set(permutations(upper_tones))
    ):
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


def _raised_sixth_tones(key: str) -> tuple[str, str, str, str]:
    """(raised 6th, tonic, mediant, dominant) of a minor key — the tones of
    Kitson's sharpened-sixth chord (F#-A-C-E in A minor), per the
    transcribed figures for ch. II §§1-2."""
    from music21 import scale as m21_scale

    tonic = key[0].upper() + key[1:]
    scale = m21_scale.MinorScale(tonic)
    raised = m21_pitch.Pitch(scale.pitchFromDegree(6).name).transpose("A1").name
    return (
        raised,
        scale.pitchFromDegree(1).name,
        scale.pitchFromDegree(3).name,
        scale.pitchFromDegree(5).name,
    )


def _minor_added_sixth_voicings(key: str) -> list[FourPartChord]:
    """The minor added sixth (ch. II §1, transcribed figure): the raised-
    sixth chord in first inversion — tonic in the bass, the sharpened sixth
    degree added above (A bass under F#-C-E in A minor). It IS the
    half-diminished seventh on the raised sixth, first inversion: labelled
    viø6/5 (it parses to (6, "6/5"), so the added-sixth licence applies) —
    "VI6/5" named F major's chord while the notes say F#."""
    raised, tonic, mediant, dominant = _raised_sixth_tones(key)
    return _four_tone_voicings(tonic, (raised, mediant, dominant), "viø6/5")


def _raised_sixth_seventh_voicings(key: str) -> list[FourPartChord]:
    """The sharpened-sixth seventh in root position (ch. II §2(b),
    transcribed figure): F#ø7 in A minor, bass on the raised sixth,
    stepping up into the dominant. Labelled viø7."""
    raised, tonic, mediant, dominant = _raised_sixth_tones(key)
    return _four_tone_voicings(raised, (tonic, mediant, dominant), "viø7")


def _borrowed_ii_voicings(key: str, figure: str) -> list[FourPartChord]:
    """II7 of the minor key in the tonic major (ch. I §10, transcribed
    figure): the half-diminished supertonic with the flattened sixth degree
    (B-D-F-A in A major), root position or first inversion."""
    from theoria.core.harmony import borrowed_tones

    pcs, names = borrowed_tones(2, key, seventh=True)
    root, third, fifth, seventh = (names[pc] for pc in pcs)
    label = f"iiø{figure}"
    if figure == "7":
        return _four_tone_voicings(root, (third, fifth, seventh), label)
    return _four_tone_voicings(third, (root, fifth, seventh), label)


def _item_options2(item, key: str) -> list[FourPartChord]:
    """Voicing pool for a plan item, routing diatonic sevenths (any degree
    but 5) to the strictly diatonic builder; "dim7" is the true diminished
    seventh, "add6m"/"vi7m" the minor raised-sixth chords, "bii7"/"bii6/5"
    the borrowed supertonic (ch. II); everything else keeps Part I pools."""
    if item == "dim7":
        return _diminished_seventh_voicings(key)
    if item == "add6m":
        return _minor_added_sixth_voicings(key)
    if item == "vi7m":
        return _raised_sixth_seventh_voicings(key)
    if item in ("bii7", "bii6/5"):
        return _borrowed_ii_voicings(key, item.removeprefix("bii"))
    if (
        isinstance(item, tuple)
        and item[1] in _SEVENTH_FIGURES
        and item[0] != 5
    ):
        return _diatonic_seventh_voicings(item[0], key, item[1])
    return _item_options(item, key)


def _item_label2(item, key: str) -> str:
    if item == "dim7":
        return "vii°7"
    if item == "add6m":
        return "viø6/5"
    if item == "vi7m":
        return "viø7"
    if item in ("bii7", "bii6/5"):
        return f"iiø{item.removeprefix('bii')}"
    if (
        isinstance(item, tuple)
        and item[1] in _SEVENTH_FIGURES
        and item[0] != 5
    ):
        return _seventh_label(item[0], key, item[1])
    return _item_label(item, key)


def _realize2(
    option_lists: list[list[FourPartChord]],
    key: str,
    rng: random.Random,
    sequence: bool = False,
    free_sevenths: bool = False,
) -> list[FourPartChord]:
    return _realize_options(
        option_lists,
        key,
        rng,
        check_chord=partial(rules2.check_chord, sequence=sequence),
        check_connection=partial(
            rules2.check_connection, sequence=sequence, free_sevenths=free_sevenths
        ),
        check_progression=partial(
            rules2.check_progression, sequence=sequence, free_sevenths=free_sevenths
        ),
    )


def _validated2(
    chords: list[FourPartChord],
    key: str,
    sequence: bool = False,
    free_sevenths: bool = False,
) -> list[FourPartChord]:
    progression = Progression(key=key, chords=tuple(chords))
    errors = [
        v
        for v in rules2.check_progression(
            progression, sequence=sequence, free_sevenths=free_sevenths
        )
        if v.severity == Severity.ERROR
    ]
    if errors:
        raise RuntimeError(f"Generated answer violates Kitson's rules: {errors}")
    return chords


# ---------------------------------------------------------------------------
# ch. I: diatonic chords of the seventh (module 01)

# every cell approaches the discord through a chord that can prepare it and
# quits it by the fifth-fall resolution (§2); the six-four cell defers the
# resolution per §10
_PREPARATION_CELLS_MAJOR = (
    ("ii7 to V", (1, (2, "7"), 5)),
    ("ii7 to V", (4, (2, "7"), 5)),
    ("I7 to IV", (5, (1, "7"), 4)),
    ("iii7 to vi", (5, (3, "7"), 6)),
    ("vi7 to ii", (1, (6, "7"), 2)),
    ("first inversion", (1, (2, "6/5"), 5)),
    ("third inversion", (1, (2, "2"), (5, "6"))),
    ("through the six-four", (1, (2, "7"), (1, "6/4"), 5)),
)
_PREPARATION_CELLS_MINOR = (
    ("iiø7 to V", (1, (2, "7"), 5)),
    ("iiø7 to V", (4, (2, "7"), 5)),
    ("VI7 to ii°", (1, (6, "7"), (2, "6"))),
    ("first inversion", (1, (2, "6/5"), 5)),
    ("through the six-four", (1, (2, "7"), (1, "6/4"), 5)),
)


def seventh_preparation(key: str = "C", items: int = 6, seed: int = 1) -> Exercise:
    """Prepare and resolve the diatonic sevenths (ch. I §§1-2): the seventh
    stands in the same part in the chord before and falls one step onto the
    third of the chord after — or holds into the cadential six-four (§10).
    In minor only II7 and VI7 serve (§9)."""
    cells = _PREPARATION_CELLS_MINOR if is_minor(key) else _PREPARATION_CELLS_MAJOR
    rng = random.Random(seed)
    picks = [cells[i % len(cells)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name, plan in picks:
        chosen.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in plan]]
        )
        options = [_item_options2(item, key) for item in plan]
        chords = _validated2(_realize2(options, key, rng), key)
        labels = [_item_label2(item, key) for item in plan]
        labels[0] = f"{name}: {labels[0]}"
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"seventh-preparation-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="seventh-preparation",
        title=f"Prepare and resolve the diatonic sevenths in {_key_name(key)}",
        instructions=(
            "Write each cell for four voices. The seventh must already stand "
            "in the same part in the chord before (preparation) and must "
            "fall one step into a chord of which that note is the third — "
            "the roots fall a fifth. Before a cadential six-four the seventh "
            "may hold over as the fourth from the bass and fall afterwards."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _kitson2_source("7-10", "Diatonic chords of the seventh, ch. I §§1-2, 4-6, 9-10"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# the descending-fifths chain (§3): the third of each chord remains to become
# the seventh of the next; entered part-way, the first seventh still needs a
# preparing opener
_CHAIN = ((4, "7"), (7, "7"), (3, "7"), (6, "7"), (2, "7"), (5, "7"))
_CHAIN_OPENERS = {4: 1, 7: 4, 3: 5, 6: 1, 2: 1}


def seventh_chain(key: str = "C", items: int = 5, seed: int = 1) -> Exercise:
    """Continue the chain of sevenths (ch. I §3): roots falling in fifths,
    the third of one chord held to become the seventh of the next, closing
    V7-I. `items` counts the seventh chords (2-6). The doubled leading note
    that the pattern brings is allowable in sequence (§3(a))."""
    if is_minor(key):
        raise ValueError("Kitson's chain of sevenths belongs to the major key (§9)")
    if not 2 <= items <= 6:
        raise ValueError("A chain of sevenths runs from 2 to 6 chords")
    rng = random.Random(seed)
    tail = list(_CHAIN[len(_CHAIN) - items :])
    plan = [_CHAIN_OPENERS[tail[0][0]]] + tail + [1]
    options = [_item_options2(item, key) for item in plan]
    chords = _validated2(_realize2(options, key, rng, sequence=True), key, sequence=True)
    labels = [_item_label2(item, key) for item in plan]
    worksheet, answer = [], []
    for number, (label, chord) in enumerate(zip(labels, chords), start=1):
        given = number <= 2  # the pattern: opener plus the first seventh
        worksheet.append(
            _measure(number, label, list(chord.pitches()) if given else None, key)
        )
        answer.append(_measure(number, label, list(chord.pitches()), key))
    return Exercise(
        id=f"seventh-chain-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="seventh-chain",
        title=f"Continue the chain of sevenths in {_key_name(key)}",
        instructions=(
            "The first two chords give the pattern; continue the sequence to "
            "the end. The roots fall in fifths, the third of each chord "
            "remains in its part to become the seventh of the next, and "
            "every seventh falls one step onto the third of the chord after. "
            "Complete and incomplete chords alternate; a leading note "
            "doubled by the repetition of the pattern is allowable."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plan": [list(p) if isinstance(p, tuple) else p for p in plan]},
        sources=[
            _kitson2_source("7-8", "Chains of sevenths in sequence, ch. I §3, and Exercises (4), (8)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# II7's new approaches to the cadences (§8), including the deferred
# resolution through the cadential six-four (§10)
_CADENCES_II7 = {
    "perfect": ((1, (2, "7"), 5, 1), (4, (2, "7"), 5, 1)),
    "false": ((1, (2, "7"), 5, 6),),
    "imperfect": ((1, (2, "7"), 5), (6, (2, "7"), 5)),
    "through the six-four": (
        (1, (2, "7"), (1, "6/4"), 5, 1),
        (4, (2, "7"), (1, "6/4"), 5, 1),
    ),
}


def cadence_approach_ii7(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Approach the cadences through II7 (ch. I §8; Exercises (3)): the
    supertonic seventh before the perfect, false, and imperfect closes, and
    through the cadential six-four (§10)."""
    rng = random.Random(seed)
    names = sorted(_CADENCES_II7)
    picks = [
        (name, rng.choice(_CADENCES_II7[name]))
        for name in (names[i % len(names)] for i in range(items))
    ]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name, plan in picks:
        chosen.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in plan]]
        )
        options = [_item_options2(item, key) for item in plan]
        chords = _validated2(_realize2(options, key, rng), key)
        labels = [_item_label2(item, key) for item in plan]
        labels[0] = f"{name}: {labels[0]}"
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"cadence-approach-ii7-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="cadence-approach-ii7",
        title=f"Cadences approached through II7 in {_key_name(key)}",
        instructions=(
            "Write each formula for four voices. The supertonic seventh is "
            "prepared by the chord before it; its seventh falls to the "
            "leading note at the dominant chord — or holds through the "
            "cadential six-four as the fourth from the bass, falling after. "
            "All the Part I cadence habits stand."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _kitson2_source("9-11", "II7 at the cadences, ch. I §§8, 10, and Exercises (3)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# phrases for Exercises (1): soprano and bass given, add alto and tenor —
# each template threads at least one diatonic seventh, properly prepared
_PHRASE_TEMPLATES_MAJOR = (
    (1, 4, (2, "7"), 5, 1),
    (1, (6, "7"), 2, 5, 1),
    (1, (2, "7"), (1, "6/4"), 5, 6, 4, 1),
    (1, 5, (3, "7"), 6, (2, "7"), 5, 1),
)
_PHRASE_TEMPLATES_MINOR = (
    (1, 4, (2, "7"), 5, 1),
    (1, (6, "7"), (2, "6"), 5, 1),
    (1, (2, "7"), (1, "6/4"), 5, 1),
)


def seventh_inner_voices(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Add alto and tenor beneath a given soprano and bass, the phrase
    carrying diatonic sevenths (ch. I Exercises (1)). `items` is the number
    of phrases."""
    templates = _PHRASE_TEMPLATES_MINOR if is_minor(key) else _PHRASE_TEMPLATES_MAJOR
    rng = random.Random(seed)
    picks = [templates[i % len(templates)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    plans = []
    for plan in picks:
        plans.append([list(p) if isinstance(p, tuple) else p for p in plan])
        options = [_item_options2(item, key) for item in plan]
        chords = _validated2(_realize2(options, key, rng), key)
        for item, chord in zip(plan, chords):
            label = _item_label2(item, key)
            worksheet.append(
                _measure(number, label, [chord.bass, chord.soprano], key)
            )
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"seventh-inner-voices-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="seventh-inner-voices",
        title=f"Add the inner parts (with diatonic sevenths) in {_key_name(key)}",
        instructions=(
            "Soprano and bass are given; add alto and tenor. Every chord "
            "marked with a 7 is a diatonic seventh: prepare the seventh in "
            "the same part, and let it fall one step onto the third of the "
            "next chord (or hold it through the cadential six-four). The "
            "Part I connection rules all hold."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("11-16", "Exercises (1): add parts for A. and T."),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. II: particular uses of some diatonic sevenths (module 02)

# closes through the chord of the added sixth (§1): II7 in first inversion
# read as IVa plus a sixth, resolving to Ia — the discord stands still
_ADDED_SIXTH_CELLS = (
    ("added sixth", (1, (2, "6/5"), 1)),
    ("added sixth", (6, (2, "6/5"), 1)),
    ("added sixth", ((1, "6"), (2, "6/5"), 1)),
    ("added sixth on VI7", (1, (6, "6/5"), 5, 1)),
)
# the minor form (transcribed figure, p. 17): the SHARPENED sixth added
# over the tonic bass — i, then A-C-E-F# over A, then V
_ADDED_SIXTH_CELLS_MINOR = (
    ("added sixth", (1, "add6m", 5, 1)),
    ("added sixth", ((1, "6"), "add6m", 5, 1)),
)


def added_sixth_close(key: str = "C", items: int = 3, seed: int = 1) -> Exercise:
    """Close through the chord of the added sixth (ch. II §1): II7b heard as
    the subdominant with a sixth added, resolving straight to the tonic —
    the one seventh that does not fall. In minor the sixth degree is
    sharpened and added over the tonic bass (the transcribed figure)."""
    cells = _ADDED_SIXTH_CELLS_MINOR if is_minor(key) else _ADDED_SIXTH_CELLS
    rng = random.Random(seed)
    picks = [cells[i % len(cells)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name, plan in picks:
        chosen.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in plan]]
        )
        options = [_item_options2(item, key) for item in plan]
        chords = _validated2(
            _realize2(options, key, rng, free_sevenths=True),
            key,
            free_sevenths=True,
        )
        labels = [_item_label2(item, key) for item in plan]
        labels[0] = f"{name}: {labels[0]}"
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"added-sixth-close-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="added-sixth-close",
        title=f"The chord of the added sixth in {_key_name(key)}",
        instructions=(
            "Write each close for four voices. The supertonic seventh in "
            "first inversion is heard as the subdominant chord with a sixth "
            "added above the bass; it resolves directly to the tonic, and "
            "the seventh — for once — does not fall. It may enter "
            "unprepared."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _kitson2_source("17", "The chord of the added sixth, ch. II §1, and Exercises (1)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# the freed resolutions of §2: each cell names its use; the seventh enters
# unprepared (§3) and the bass quits it by step or not at all
_FREED_CELLS_MAJOR = (
    ("IV7 to V", (1, (4, "7"), 5, 1)),
    ("IV7 through the six-four", (1, (4, "7"), (1, "6/4"), 5, 1)),
    ("VI7 to V7", (1, (6, "7"), (5, "7"), 1)),
    ("VII7 to V7", (1, (7, "7"), (5, "6/5"), 1)),
    ("the leading seventh", (4, (7, "7"), 1)),
    ("the borrowed diminished seventh", (1, "dim7", 1)),
)
_FREED_CELLS_MINOR = (
    ("IV7 to V", (1, (4, "7"), 5, 1)),
    ("VI7 to V7", (1, (6, "7"), (5, "7"), 1)),
    # the book's own minor form (transcribed figure, p. 18): the sharpened
    # sixth in root position stepping up into V6/5
    ("raised VI7 to V7", (1, "vi7m", (5, "6/5"), 1)),
    ("the diminished seventh", (1, "dim7", 1)),
    ("the diminished seventh", (4, "dim7", 1)),
)


def freed_resolution(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """The freed resolutions (ch. II §2): provided the discord falls one
    step, any chord may receive it — IV7 into V, VI7 into V7, VII7 into V7
    or I (the leading seventh; in minor, and borrowed into major, the
    diminished seventh). All may enter unprepared (§3)."""
    cells = _FREED_CELLS_MINOR if is_minor(key) else _FREED_CELLS_MAJOR
    rng = random.Random(seed)
    picks = [cells[i % len(cells)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name, plan in picks:
        chosen.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in plan]]
        )
        options = [_item_options2(item, key) for item in plan]
        chords = _validated2(
            _realize2(options, key, rng, free_sevenths=True),
            key,
            free_sevenths=True,
        )
        labels = [_item_label2(item, key) for item in plan]
        labels[0] = f"{name}: {labels[0]}"
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"freed-resolution-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="freed-resolution",
        title=f"Freed resolutions of the sevenths in {_key_name(key)}",
        instructions=(
            "Write each cell. The seventh still falls one step, but the "
            "receiving chord is free: IV7 goes to V (or holds through the "
            "six-four), VI7 to the dominant seventh, VII7 to V7 or straight "
            "to I. These sevenths may enter unprepared; the bass quits each "
            "by step or stays where it is. Never two parts from 7 to 8."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _kitson2_source("17-21", "Particular uses of some diatonic sevenths, ch. II §§2-4"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# precede-and-follow pools (Exercises (2)): the given chord with the
# approaches and resolutions it admits
_CONTEXT_ITEMS_MAJOR = (
    ((2, "7"), (1, 4, 6), (5,)),
    ((4, "7"), (1, (1, "6")), (5,)),
    ((6, "7"), (1, 5), ((5, "7"), 2)),
    ((7, "7"), (1, 4, (2, "6")), (1, (5, "6/5"))),
    ("dim7", (1, 4), (1,)),
)
_CONTEXT_ITEMS_MINOR = (
    ((2, "7"), (1, 4, 6), (5,)),
    ((6, "7"), (1, 5), ((5, "7"),)),
    ("dim7", (1, 4), (1,)),
)


def seventh_context(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Precede and follow a given seventh chord (ch. II Exercises (2); the
    same drill closes ch. I): only the middle chord is given — write an
    approach that satisfies (or lawfully waives) the preparation, and a
    resolution the chord admits."""
    pool = _CONTEXT_ITEMS_MINOR if is_minor(key) else _CONTEXT_ITEMS_MAJOR
    rng = random.Random(seed)
    picks = [pool[i % len(pool)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for middle, approaches, resolutions in picks:
        plan = [rng.choice(approaches), middle, rng.choice(resolutions)]
        chosen.append([list(p) if isinstance(p, tuple) else p for p in plan])
        options = [_item_options2(item, key) for item in plan]
        chords = _validated2(
            _realize2(options, key, rng, free_sevenths=True),
            key,
            free_sevenths=True,
        )
        labels = [_item_label2(item, key) for item in plan]
        for position, (label, chord) in enumerate(zip(labels, chords)):
            given = position == 1
            worksheet.append(
                _measure(
                    number,
                    label if given else "?",
                    list(chord.pitches()) if given else None,
                    key,
                )
            )
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"seventh-context-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="seventh-context",
        title=f"Precede and follow the sevenths in {_key_name(key)}",
        instructions=(
            "Each middle chord is given complete. Write a chord before it "
            "and a chord after it in the same key: the approach prepares "
            "the seventh (or lawfully takes it free, for the particular "
            "uses of ch. II), and the resolution receives the falling "
            "discord. The answer shows one good way; others exist."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": chosen},
        sources=[
            _kitson2_source("21-22", "Exercises (2): write chords to precede and follow the given chords; cf. ch. I Exercises (6)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# phrases for Exercises (3): the particular uses threaded into a line
_PARTICULAR_TEMPLATES_MAJOR = (
    (1, (4, "7"), 5, 6, (2, "6/5"), 1),
    (1, (6, "7"), (5, "7"), 1),
    (4, (7, "7"), 1, (2, "6/5"), 1),
    (1, "dim7", 1, 4, 5, 1),
)
_PARTICULAR_TEMPLATES_MINOR = (
    (1, (4, "7"), 5, 1),
    (1, (6, "7"), (5, "7"), 1),
    (1, "dim7", 1, (2, "6"), 5, 1),
)


def particular_inner_voices(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Add alto and tenor beneath a given soprano and bass, the phrases
    built on the particular uses (ch. II Exercises (3)). `items` is the
    number of phrases."""
    templates = (
        _PARTICULAR_TEMPLATES_MINOR if is_minor(key) else _PARTICULAR_TEMPLATES_MAJOR
    )
    rng = random.Random(seed)
    picks = [templates[i % len(templates)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    plans = []
    for plan in picks:
        plans.append([list(p) if isinstance(p, tuple) else p for p in plan])
        options = [_item_options2(item, key) for item in plan]
        chords = _validated2(
            _realize2(options, key, rng, free_sevenths=True),
            key,
            free_sevenths=True,
        )
        for item, chord in zip(plan, chords):
            label = _item_label2(item, key)
            worksheet.append(
                _measure(number, label, [chord.bass, chord.soprano], key)
            )
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"particular-inner-voices-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="particular-inner-voices",
        title=f"Add the inner parts (particular uses) in {_key_name(key)}",
        instructions=(
            "Soprano and bass are given; add alto and tenor. The phrases "
            "lean on the particular uses: the added sixth, IV7 into V, VI7 "
            "into the dominant seventh, the leading and diminished "
            "sevenths. These sevenths may enter unprepared — but each "
            "still falls (the added sixth alone stands still), and the "
            "bass quits each by step."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("21-23", "Exercises (3)-(4), ch. II"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# the borrowed supertonic at the cadences (ch. I §10, transcribed figure:
# the same close written diatonic in A minor, then borrowed into A major)
_BORROWED_II_CELLS = (
    ("perfect", (1, "bii7", 5, 1)),
    ("through the six-four", (1, "bii7", (1, "6/4"), 5, 1)),
    ("first inversion", (1, "bii6/5", 5, 1)),
)


def borrowed_supertonic(key: str = "C", items: int = 3, seed: int = 1) -> Exercise:
    """II7 of the minor key in the tonic major (ch. I §10; the ch. II §4
    borrowing in the other direction): the half-diminished supertonic with
    the flattened sixth degree, prepared and discharged exactly like its
    diatonic cousin."""
    if is_minor(key):
        raise ValueError("The borrowed iiø7 belongs to the MAJOR key")
    rng = random.Random(seed)
    picks = [_BORROWED_II_CELLS[i % len(_BORROWED_II_CELLS)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    chosen = []
    for name, plan in picks:
        chosen.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in plan]]
        )
        options = [_item_options2(item, key) for item in plan]
        chords = _validated2(_realize2(options, key, rng), key)
        labels = [_item_label2(item, key) for item in plan]
        labels[0] = f"{name}: {labels[0]}"
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"borrowed-supertonic-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="borrowed-supertonic",
        title=f"The borrowed supertonic seventh in {_key_name(key)}",
        instructions=(
            "Write each cadence using II7 of the minor key inside the "
            "major: the supertonic seventh with the flattened sixth degree "
            "(a chromatic tone on loan). Prepare its seventh as usual and "
            "let it fall to the leading note — or hold it through the "
            "cadential six-four. Keep the borrowed tone out of the "
            "neighbouring chords."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": chosen},
        sources=[
            _kitson2_source("10", "II7 of the minor key in the major key, ch. I §10"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. III: changing notes, anticipations, chromatic passing notes (module 03)


def _ornament_measures(number, label, chord, soprano_notes, key):
    """A measure whose soprano carries `soprano_notes` ((pitch, quarters)
    pairs summing to 4) while the written lower voices hold whole notes."""
    treble, bass = _measure_pair(number, key)
    treble.insert(0, m21_expressions.TextExpression(label))
    line = m21_stream.Voice()
    for pitch, quarters in soprano_notes:
        line.append(m21_note.Note(pitch, quarterLength=quarters))
    treble.insert(0, line)
    others = m21_stream.Voice()
    others.append(m21_chord.Chord([chord.tenor, chord.alto], quarterLength=4.0))
    treble.insert(0, others)
    bass.append(m21_chord.Chord([chord.bass], quarterLength=4.0))
    return treble, bass


def _clean_pool(degree, key):
    return [
        v
        for v in _degree_options(degree, key)
        if not any(
            x.severity == Severity.ERROR for x in rules2.check_chord(v, key)
        )
    ]


def _chord_tone_below(chord: FourPartChord, key: str) -> str | None:
    """The chord tone a generic third below the soprano, if the chord holds
    one (E over I finds C; G over I finds E)."""
    soprano = m21_pitch.Pitch(chord.soprano)
    letter = "CDEFGAB"[("CDEFGAB".index(soprano.step) - 2) % 7]
    for pitch in (chord.bass, chord.tenor, chord.alto):
        name = m21_pitch.Pitch(pitch).name
        if name[0] == letter:
            candidate = m21_pitch.Pitch(f"{name}{soprano.octave}")
            if candidate.ps >= soprano.ps:
                candidate.octave -= 1
            return candidate.nameWithOctave
    return None


_CHANGING_WAYS = (
    "group above-below",
    "group below-above",
    "curtailed group",
    "descending thirds",
    "ascending thirds",
)


def changing_notes(key: str = "C", items: int = 5, seed: int = 1) -> Exercise:
    """Re-write a plain chord, decorating the soprano with changing notes
    (ch. III §§1-3, 8): the neighbour group in either order, its curtailed
    form, and the figures bridging two chord tones a third apart."""
    rng = random.Random(seed)
    ways = [_CHANGING_WAYS[i % len(_CHANGING_WAYS)] for i in range(items)]
    rng.shuffle(ways)
    worksheet, answer, number = [], [], 1
    plans = []
    for way in ways:
        for _ in range(60):
            degree = rng.choice((1, 4, 5, 6))
            pool = _clean_pool(degree, key)
            chord = pool[rng.randrange(len(pool))]
            try:
                if way in ("group above-below", "group below-above", "curtailed group"):
                    upper = _auxiliary_for(chord, True, key)
                    lower = _auxiliary_for(chord, False, key)
                    if any(
                        v.severity == Severity.ERROR
                        for v in rules2.check_changing_notes(
                            chord, "soprano", upper, lower, key
                        )
                    ):
                        continue
                    tone = chord.soprano
                    if way == "group above-below":
                        notes = [(tone, 1.0), (upper, 1.0), (lower, 1.0), (tone, 1.0)]
                    elif way == "group below-above":
                        notes = [(tone, 1.0), (lower, 1.0), (upper, 1.0), (tone, 1.0)]
                    else:  # §8: the initial note omitted
                        notes = [(upper, 1.0), (lower, 1.0), (tone, 2.0)]
                else:
                    arrival = _chord_tone_below(chord, key)
                    if arrival is None:
                        continue
                    if way == "descending thirds":
                        first_un = _auxiliary_for(chord, False, key)
                        second_un = _auxiliary_for(
                            replace(chord, soprano=arrival), False, key
                        )
                        notes = [
                            (chord.soprano, 1.0),
                            (first_un, 1.0),
                            (second_un, 1.0),
                            (arrival, 1.0),
                        ]
                    else:  # ascending: from the lower tone up to the soprano
                        low_chord = replace(chord, soprano=arrival)
                        first_un = _auxiliary_for(low_chord, True, key)
                        second_un = _auxiliary_for(chord, True, key)
                        notes = [
                            (arrival, 1.0),
                            (first_un, 1.0),
                            (second_un, 1.0),
                            (chord.soprano, 1.0),
                        ]
                break
            except ValueError:
                continue
        else:
            raise RuntimeError(f"No decorable chord for {way} in {key}")
        label = f"{way}: {degree_label(degree, key)}"
        plans.append([way, degree_label(degree, key), [n for n, _ in notes]])
        worksheet.append(_measure(number, label, list(chord.pitches()), key))
        answer.append(_ornament_measures(number, label, chord, notes, key))
        number += 1
    return Exercise(
        id=f"changing-notes-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="changing-notes",
        title=f"Changing notes in {_key_name(key)}",
        instructions=(
            "Re-write each chord, decorating the soprano as named. The "
            "neighbour group takes the steps above and below the harmony "
            "note in either order (or curtailed, without the initial note); "
            "the third-figures bridge two chord tones with the step below "
            "(or above) each. Below a root or fifth the lower neighbour "
            "lies a semitone; the harmony holds beneath."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("24-27", "Changing notes, ch. III §§1-8"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def _realize_step_pair(pair, key: str, rng: random.Random, soprano_moves):
    """A two-chord connection whose soprano move (in semitones) is in
    `soprano_moves`, legal under the Part II rules."""
    firsts = _clean_pool(pair[0], key)
    seconds = _clean_pool(pair[1], key)
    rng.shuffle(firsts)
    for first in firsts:
        candidates = []
        for second in seconds:
            move = semitones_between(first.soprano, second.soprano)
            if move not in soprano_moves:
                continue
            if any(
                x.severity == Severity.ERROR
                for x in rules2.check_connection(first, second, key)
            ):
                continue
            motion = sum(
                abs(semitones_between(a, b))
                for a, b in zip(first.pitches()[1:], second.pitches()[1:])
            )
            candidates.append((motion, rng.random(), second))
        if candidates:
            _, _, second = min(candidates, key=lambda item: item[:2])
            _validated2([first, second], key)
            return first, second
    raise ValueError(f"No stepwise pair for {pair} in {key}")


_ANTICIPATION_PAIRS = ((5, 1), (1, 5), (4, 1), (1, 4))


def anticipation_rewrite(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Re-write two-chord progressions, sounding the soprano's coming tone
    early — the anticipation (ch. III §9), struck alone against the first
    harmony and never together with other harmony notes."""
    rng = random.Random(seed)
    worksheet, answer, number = [], [], 1
    plans = []
    for i in range(items):
        for _ in range(40):
            pair = _ANTICIPATION_PAIRS[rng.randrange(len(_ANTICIPATION_PAIRS))]
            try:
                first, second = _realize_step_pair(
                    pair, key, rng, (-2, -1, 1, 2)
                )
                break
            except ValueError:
                continue
        else:
            raise RuntimeError(f"No realizable anticipation in {key}")
        anticipation = second.soprano
        if any(
            v.severity == Severity.ERROR
            for v in rules2.check_anticipation(
                first, second, "soprano", anticipation, key
            )
        ):
            raise RuntimeError("Anticipation cell failed its own checker")
        plans.append([list(pair), anticipation])
        first_label = degree_label(pair[0], key)
        second_label = degree_label(pair[1], key)
        worksheet.append(_measure(number, first_label, list(first.pitches()), key))
        answer.append(
            _ornament_measures(
                number,
                first_label,
                first,
                [(first.soprano, 3.0), (anticipation, 1.0)],
                key,
            )
        )
        number += 1
        worksheet.append(_measure(number, second_label, list(second.pitches()), key))
        answer.append(_measure(number, second_label, list(second.pitches()), key))
        number += 1
    return Exercise(
        id=f"anticipation-rewrite-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="anticipation-rewrite",
        title=f"Anticipations in {_key_name(key)}",
        instructions=(
            "The soprano moves by step between the chords. Re-write each "
            "pair, sounding the coming tone early on the last quarter of "
            "the first measure — the anticipation. It belongs in the top "
            "part, and no other harmony note is struck with it."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("28", "Anticipations, ch. III §§9-10"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ascending whole-tone soprano moves clear of the minor-third shadow
_CHROMATIC_PAIRS = ((1, 5), (4, 5), (1, 4))


def chromatic_passing(key: str = "C", items: int = 3, seed: int = 1) -> Exercise:
    """Fill a rising whole tone in the soprano with a chromatic passing
    note (ch. III §11): a semitone in, a semitone out, one direction —
    and steering clear of the chord's minor third."""
    if is_minor(key):
        raise ValueError("The chromatic-passing drill stays in major keys")
    rng = random.Random(seed)
    worksheet, answer, number = [], [], 1
    plans = []
    for i in range(items):
        for _ in range(60):
            pair = _CHROMATIC_PAIRS[rng.randrange(len(_CHROMATIC_PAIRS))]
            try:
                first, second = _realize_step_pair(pair, key, rng, (2,))
            except ValueError:
                continue
            passing = (
                m21_pitch.Pitch(first.soprano).transpose("A1").nameWithOctave
            )
            if not any(
                v.severity == Severity.ERROR or v.rule_id == "KIT2-CHROM-3RD"
                for v in rules2.check_chromatic_passing(
                    first, second, "soprano", passing, key
                )
            ):
                break
        else:
            raise RuntimeError(f"No realizable chromatic passing in {key}")
        plans.append([list(pair), passing])
        first_label = degree_label(pair[0], key)
        second_label = degree_label(pair[1], key)
        worksheet.append(_measure(number, first_label, list(first.pitches()), key))
        answer.append(
            _ornament_measures(
                number,
                first_label,
                first,
                [(first.soprano, 2.0), (passing, 2.0)],
                key,
            )
        )
        number += 1
        worksheet.append(_measure(number, second_label, list(second.pitches()), key))
        answer.append(_measure(number, second_label, list(second.pitches()), key))
        number += 1
    return Exercise(
        id=f"chromatic-passing-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="chromatic-passing",
        title=f"Chromatic passing notes in {_key_name(key)}",
        instructions=(
            "The soprano rises a whole tone between the chords. Re-write "
            "each pair, filling the step with a chromatic passing note on "
            "the weak half: once introduced, the part proceeds in "
            "semitones until it reaches a harmony note. Keep clear of the "
            "semitone below a chord's major third — it shadows the minor "
            "third."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("28-29", "Chromatic passing notes, ch. III §§11-13"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. VI: suspensions (module 06)

# (figure name, two-chord plan, allowed soprano moves): the ch. VI §§3-5
# catalogue by displaced factor, plus the §11 upward 7-8
_SUSPENSION_CELLS = (
    # (figure, plan, soprano moves, generic interval of the discord over
    # the arrival bass). 9-8 preps from V6, as in the transcribed figure:
    # the leading note rises in the BASS, where the resolution tone is
    # lawfully struck; 7-6 preps from ii, not V — the leading note's duty
    # to rise would demand a second C, exactly what the strike rule forbids
    ("9 8", ((5, "6"), 1), (-1, -2), 2),
    ("4 3", (4, 1), (-1, -2), 4),
    ("6 5", (1, 5), (-1, -2), 6),
    ("7 6", (2, (1, "6")), (-1, -2), 7),
    ("7 8 rising", (5, 1), (1,), 7),
)


def _realize_suspension_pair(
    pair, key: str, rng: random.Random, moves, voice="soprano", figure=None
):
    """A two-chord connection whose `voice` moves by one of `moves`
    semitones and whose held-over first tone survives `check_suspension`
    when struck with the second chord. `figure` pins the discord's generic
    simple interval over the arrival bass (2 for 9-8, 4 for 4-3, ...)."""
    voice_index = {"bass": 0, "tenor": 1, "alto": 2, "soprano": 3}[voice]
    firsts = _clean2(_item_options2(pair[0], key), key)
    seconds = _clean2(_item_options2(pair[1], key), key)
    rng.shuffle(firsts)
    for first in firsts:
        candidates = []
        suspended = first.pitches()[voice_index]
        for second in seconds:
            move = semitones_between(suspended, second.pitches()[voice_index])
            if move not in moves:
                continue
            if figure is not None:
                generic = abs(rules2._generic(second.pitches()[0], suspended))
                if (generic - 1) % 7 + 1 != figure:
                    continue
            if any(
                x.severity == Severity.ERROR
                for x in rules2.check_connection(first, second, key)
            ):
                continue
            if any(
                x.severity == Severity.ERROR
                for x in rules2.check_suspension(first, second, voice, suspended, key)
            ):
                continue
            motion = sum(
                abs(semitones_between(a, b))
                for a, b in zip(first.pitches(), second.pitches())
            )
            candidates.append((motion, rng.random(), second))
        if candidates:
            _, _, second = min(candidates, key=lambda item: item[:2])
            _validated2([first, second], key)
            return first, second, suspended
    raise ValueError(f"No suspension for {pair} in {key}")


def suspension_cells(key: str = "C", items: int = 5, seed: int = 1) -> Exercise:
    """Prepare, strike, and resolve the suspensions of the ch. VI catalogue
    (§§1-7, 11): 9-8, 4-3, 6-5, 7-6, and the rising 7-8 (major seventh
    only). The discord takes the strong half and never sounds against its
    resolution — the bass excepted."""
    from theoria.exercises.kitson import _accented_measures

    rng = random.Random(seed)
    picks = [_SUSPENSION_CELLS[i % len(_SUSPENSION_CELLS)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    plans = []
    for name, pair, moves, figure in picks:
        for _ in range(30):
            try:
                first, second, suspended = _realize_suspension_pair(
                    pair, key, rng, moves, figure=figure
                )
                break
            except ValueError:
                continue
        else:
            raise RuntimeError(f"No realizable {name} suspension in {key}")
        plans.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in pair], suspended]
        )
        first_label = f"{name}: {_item_label2(pair[0], key)}"
        second_label = _item_label2(pair[1], key)
        worksheet.append(_measure(number, first_label, list(first.pitches()), key))
        answer.append(_measure(number, first_label, list(first.pitches()), key))
        number += 1
        worksheet.append(_measure(number, second_label, list(second.pitches()), key))
        answer.append(
            _accented_measures(number, second_label, second, suspended, key)
        )
        number += 1
    return Exercise(
        id=f"suspension-cells-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="suspension-cells",
        title=f"Prepare and resolve the suspensions in {_key_name(key)}",
        instructions=(
            "Each pair of chords is given plain; the marked voice falls (or, "
            "in the 7-8, rises a semitone) between them. Re-write the "
            "second measure, retarding that voice: the old tone strikes "
            "WITH the new chord on the strong half and resolves on the "
            "weak. The discord must be prepared, must be more strongly "
            "accented than its resolution, and must not sound against the "
            "resolution note unless that note is in the bass."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("53-56", "Suspensions, ch. VI §§1-7, 11, and Exercises (1)-(2)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def _bass_suspension_measures(number, label, chord, suspended, key):
    """A measure where the BASS strikes the suspended tone with the chord
    and resolves onto its written note; the three upper voices hold."""
    treble, bass = _measure_pair(number, key)
    treble.insert(0, m21_expressions.TextExpression(label))
    treble.append(
        m21_chord.Chord(
            [chord.tenor, chord.alto, chord.soprano], quarterLength=4.0
        )
    )
    line = m21_stream.Voice()
    line.append(m21_note.Note(suspended, quarterLength=2.0))
    line.append(m21_note.Note(chord.bass, quarterLength=2.0))
    bass.insert(0, line)
    return treble, bass


_BASS_SUSPENSION_CELLS = (
    ("5/2", (1, (5, "6"))),
    ("5/2", (4, (1, "6"))),
)


def bass_suspension(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Suspend the bass itself (ch. VI §9): the bass holds its old tone
    under the new chord — figuring 5/2 (the better form) — then falls to
    its note. No upper part may sound the note of resolution."""
    rng = random.Random(seed)
    picks = [
        _BASS_SUSPENSION_CELLS[i % len(_BASS_SUSPENSION_CELLS)] for i in range(items)
    ]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    plans = []
    for name, pair in picks:
        for _ in range(30):
            try:
                first, second, suspended = _realize_suspension_pair(
                    pair, key, rng, (-1, -2), voice="bass"
                )
                break
            except ValueError:
                continue
        else:
            raise RuntimeError(f"No realizable bass suspension in {key}")
        plans.append(
            [name, [list(p) if isinstance(p, tuple) else p for p in pair], suspended]
        )
        first_label = f"{name}: {_item_label2(pair[0], key)}"
        second_label = _item_label2(pair[1], key)
        worksheet.append(_measure(number, first_label, list(first.pitches()), key))
        answer.append(_measure(number, first_label, list(first.pitches()), key))
        number += 1
        worksheet.append(_measure(number, second_label, list(second.pitches()), key))
        answer.append(
            _bass_suspension_measures(number, second_label, second, suspended, key)
        )
        number += 1
    return Exercise(
        id=f"bass-suspension-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="bass-suspension",
        title=f"Bass suspensions in {_key_name(key)}",
        instructions=(
            "The bass falls one step between the chords. Re-write the "
            "second measure, holding the old bass under the new upper "
            "parts — they must figure 5/2 (or 4/2) above it, and none of "
            "them may sound the bass's note of resolution — then let the "
            "bass make its step."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("55", "Bass suspensions, ch. VI §9"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# §12's three ornament shapes, verified against the transcribed figure
# (mxl/_page_59_Figure_10.musicxml): visit a chord factor, touch the lower
# auxiliary, or resolve and dip before settling
_ORNAMENT_WAYS = ("to another factor", "lower auxiliary", "filled")


def ornamental_resolution(key: str = "C", items: int = 3, seed: int = 1) -> Exercise:
    """Resolve a 9-8 suspension ornamentally (ch. VI §12): the discord may
    visit another chord factor or the lower auxiliary on its way down, or
    touch its note and dip before settling."""
    rng = random.Random(seed)
    ways = [_ORNAMENT_WAYS[i % len(_ORNAMENT_WAYS)] for i in range(items)]
    rng.shuffle(ways)
    worksheet, answer, number = [], [], 1
    plans = []
    for way in ways:
        for _ in range(30):
            try:
                first, second, suspended = _realize_suspension_pair(
                    ((5, "6"), 1), key, rng, (-1, -2)
                )
                break
            except ValueError:
                continue
        else:
            raise RuntimeError(f"No realizable 9-8 in {key}")
        resolution = second.soprano
        # the semitone below the resolution: always a legal lower auxiliary
        # (Part I ch. XV), and the harmonic form in minor (G# under A)
        below = m21_pitch.Pitch(resolution).transpose("-m2").nameWithOctave
        if way == "to another factor":
            # step up to the chord tone above the suspension (the third)
            factor = _chord_tone_above(second, suspended)
            notes = [(suspended, 1.0), (factor, 1.0), (resolution, 2.0)]
            ornament = factor
        elif way == "lower auxiliary":
            notes = [(suspended, 1.0), (below, 1.0), (resolution, 2.0)]
            ornament = below
        else:  # touch the note, dip below, settle
            notes = [
                (suspended, 1.0),
                (resolution, 0.5),
                (below, 0.5),
                (resolution, 2.0),
            ]
            ornament = below
        plans.append([way, suspended, ornament])
        first_label = "V6"
        second_label = f"{way}: {_item_label2(1, key)}"
        worksheet.append(_measure(number, first_label, list(first.pitches()), key))
        answer.append(_measure(number, first_label, list(first.pitches()), key))
        number += 1
        worksheet.append(
            _measure(number, second_label, list(second.pitches()), key)
        )
        answer.append(_ornament_measures(number, second_label, second, notes, key))
        number += 1
    return Exercise(
        id=f"ornamental-resolution-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="ornamental-resolution",
        title=f"Ornamental resolutions in {_key_name(key)}",
        instructions=(
            "Each second measure carries a 9-8 suspension. Resolve it "
            "ornamentally as named: leap or step to another factor of the "
            "chord before falling; touch the lower auxiliary first; or "
            "sound the resolution, dip below it, and settle. The harmony "
            "holds throughout the ornament."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("57-58", "Ornamental resolutions, ch. VI §12, and Exercises (4)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def _chord_tone_above(chord: FourPartChord, pitch: str) -> str:
    """The nearest chord tone strictly above `pitch`."""
    candidates = sorted(
        {
            p.nameWithOctave
            for base in chord.pitches()
            for p in (
                m21_pitch.Pitch(base),
                m21_pitch.Pitch(base).transpose(12),
            )
            if p.ps > m21_pitch.Pitch(pitch).ps
        },
        key=lambda name: m21_pitch.Pitch(name).ps,
    )
    if not candidates:
        raise ValueError(f"No chord tone above {pitch}")
    return candidates[0]


# ---------------------------------------------------------------------------
# ch. VII: the chord of the dominant ninth (module 07)


def _dominant_ninth_voicings(key: str) -> list[FourPartChord]:
    """The true dominant ninth in four parts (ch. VII §2, Ex. 86): root in
    the bass, the fifth omitted — root, third, seventh, ninth. The ninth is
    diatonic: major in major, minor in (harmonic) minor."""
    from music21 import scale as m21_scale

    pcs, names = diatonic_seventh_tones(5, key)
    root, third, _, seventh = (names[pc] for pc in pcs)
    tonic = key[0].upper() + key[1:]
    scale = (
        m21_scale.MinorScale(tonic) if is_minor(key) else m21_scale.MajorScale(tonic)
    )
    ninth = scale.pitchFromDegree(6).name
    return _four_tone_voicings(root, (third, seventh, ninth), "V9")


def _realize_ninth_cell(key: str, rng: random.Random, resolution_item):
    """Approach chord — V9 — resolution, every seam checked: the plain
    connection rules plus the ninth's own (fifth out, major ninth above the
    third, the ninth falling, no 9-to-8 in similar motion)."""
    approaches = _clean2(_item_options(1, key), key)
    ninths = [
        v
        for v in _dominant_ninth_voicings(key)
        if not any(
            x.severity == Severity.ERROR for x in rules2.check_chord(v, key)
        )
    ]
    resolutions = _clean2(_item_options2(resolution_item, key), key)
    rng.shuffle(approaches)
    for first in approaches:
        for ninth in sorted(ninths, key=lambda v: rng.random()):
            if any(
                x.severity == Severity.ERROR
                for x in rules2.check_connection(first, ninth, key)
            ):
                continue
            candidates = []
            for second in resolutions:
                if any(
                    x.severity == Severity.ERROR
                    for x in rules2.check_connection(ninth, second, key)
                ):
                    continue
                if any(
                    x.severity == Severity.ERROR
                    for x in rules2.check_ninth(ninth, second, key)
                ):
                    continue
                motion = sum(
                    abs(semitones_between(a, b))
                    for a, b in zip(ninth.pitches()[1:], second.pitches()[1:])
                )
                candidates.append((motion, rng.random(), second))
            if candidates:
                _, _, second = min(candidates, key=lambda item: item[:2])
                return first, ninth, second
    raise ValueError(f"No ninth cell in {key}")


def _realize_appoggiatura_ninth(key: str, rng: random.Random):
    """I to V, the soprano landing on the doubled root — the ninth then
    strikes above it unprepared and falls one step home. Every check but
    the preparation applies."""
    step = "M2" if not is_minor(key) else "m2"
    firsts = _clean2(_item_options(1, key), key)
    root_pc = _pc_of_degree(5, key)
    seconds = [
        v
        for v in _clean2(_item_options(5, key), key)
        if m21_pitch.Pitch(v.soprano).pitchClass == root_pc
    ]
    rng.shuffle(firsts)
    for first in firsts:
        candidates = []
        for second in seconds:
            if any(
                x.severity == Severity.ERROR
                for x in rules2.check_connection(first, second, key)
            ):
                continue
            struck = (
                m21_pitch.Pitch(second.soprano).transpose(step).nameWithOctave
            )
            strikes = [
                v
                for v in rules2.check_suspension(
                    first, second, "soprano", struck, key
                )
                if v.severity == Severity.ERROR and v.rule_id != "KIT2-SUS-PREP"
            ]
            if strikes:
                continue
            motion = sum(
                abs(semitones_between(a, b))
                for a, b in zip(first.pitches(), second.pitches())
            )
            candidates.append((motion, rng.random(), second, struck))
        if candidates:
            _, _, second, struck = min(candidates, key=lambda item: item[:2])
            _validated2([first, second], key)
            return first, second, struck
    raise ValueError(f"No appoggiatura ninth in {key}")


def _pc_of_degree(degree: int, key: str) -> int:
    from theoria.core.harmony import chord_tones as _tones

    return _tones(degree, key)[0][0]


def ninth_cells(key: str = "C", items: int = 3, seed: int = 1) -> Exercise:
    """The dominant ninth three ways (ch. VII §§1-3; Exercises (1)): as a
    suspension of the root over sustained dominant harmony, as an
    appoggiatura (the same, unprepared), and as the true chord of the
    ninth resolving onto new harmony."""
    from theoria.exercises.kitson import _accented_measures

    rng = random.Random(seed)
    ways = ["suspended", "appoggiatura", "true ninth"]
    picks = [ways[i % len(ways)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    plans = []
    for way in picks:
        if way == "true ninth":
            first, ninth, second = _realize_ninth_cell(key, rng, 1)
            plans.append([way])
            tonic = degree_label(1, key)  # "i" in minor: the answer is a minor chord
            for label, chord in ((tonic, first), ("V9", ninth), (tonic, second)):
                worksheet.append(_measure(number, label, None, key))
                answer.append(_measure(number, label, list(chord.pitches()), key))
                number += 1
        elif way == "suspended":
            # a prepared 9-8 over the sustained dominant (§1)
            pair = ((2, ""), 5)
            for _ in range(30):
                try:
                    first, second, suspended = _realize_suspension_pair(
                        pair, key, rng, (-1, -2), figure=2
                    )
                    break
                except ValueError:
                    continue
            else:
                raise RuntimeError(f"No suspended ninth in {key}")
        else:
            # the appoggiatura enters FREE: the ninth strikes with V, no
            # preparation demanded (§1: "unprepared, they are appoggiaturas")
            pair = (1, 5)
            first, second, suspended = _realize_appoggiatura_ninth(key, rng)
        if way != "true ninth":
            plans.append([way, suspended])
            first_label = _item_label2(pair[0], key)
            label = f"{way}: V"
            worksheet.append(
                _measure(number, first_label, list(first.pitches()), key)
            )
            answer.append(_measure(number, first_label, list(first.pitches()), key))
            number += 1
            worksheet.append(_measure(number, label, list(second.pitches()), key))
            answer.append(
                _accented_measures(number, label, second, suspended, key)
            )
            number += 1
    return Exercise(
        id=f"ninth-cells-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="ninth-cells",
        title=f"The dominant ninth in {_key_name(key)}",
        instructions=(
            "Treat the ninth three ways. Prepared and resolving over the "
            "sustained dominant, it is a suspension; unprepared, an "
            "appoggiatura — in both, the root may sound against it only in "
            "the bass. As the TRUE chord of the ninth it resolves one step "
            "down onto new harmony: the fifth stays out in four parts, the "
            "major ninth sounds above the third, and no two parts run from "
            "a ninth to an octave."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("65-71", "The chord of the dominant ninth, ch. VII §§1-6"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def enharmonic_diminished(key: str = "C", items: int = 3, seed: int = 1) -> Exercise:
    """One diminished-seventh sound, several keys (ch. VII §7; Exercises
    (5)): resolve the chord in the home key, then respell it — each tone
    re-read as third, fifth, seventh, or ninth of a new dominant — and
    resolve in keys a minor third apart."""
    from music21 import interval as m21_interval

    rng = random.Random(seed)
    targets = [key]
    tonic = m21_pitch.Pitch(key[0].upper() + key[1:])
    for _ in range(items - 1):
        tonic = m21_interval.Interval("m-3").transposePitch(tonic)
        targets.append(tonic.name.lower())  # the respelled keys read minor
    worksheet, answer, number = [], [], 1
    plans = []
    for target in targets[:items]:
        options = [
            _item_options2("dim7", target),
            _clean2(_item_options(1, target), target),
        ]
        chords = _validated2(
            _realize2(options, target, rng, free_sevenths=True),
            target,
            free_sevenths=True,
        )
        plans.append([target])
        labels = [f"in {_key_name(target)}: vii°7", degree_label(1, target)]
        for position, (label, chord) in enumerate(zip(labels, chords)):
            given = position == 0
            worksheet.append(
                _measure(
                    number,
                    label,
                    list(chord.pitches()) if given else None,
                    key if position == 0 and target == key else target,
                )
            )
            answer.append(_measure(number, label, list(chord.pitches()), target))
            number += 1
    return Exercise(
        id=f"enharmonic-diminished-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="enharmonic-diminished",
        title=f"The enharmonic diminished seventh from {_key_name(key)}",
        instructions=(
            "The same diminished-seventh SOUND serves several keys: it is "
            "the dominant minor ninth with its root omitted, and any of "
            "its four tones can be re-read as the third, fifth, seventh, "
            "or ninth of a new dominant. Resolve the given chord in each "
            "key named, writing it in the notation of the key approached."
        ),
        key=key,
        seed=seed,
        params={"items": items, "targets": [p[0] for p in plans]},
        sources=[
            _kitson2_source("68-69", "Enharmonic uses of the diminished seventh, ch. VII §7, and Exercises (5)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. VIII: the dominant thirteenth (module 08)


def _dominant_thirteenth_voicings(key: str) -> list[FourPartChord]:
    """The dominant thirteenth in four parts (ch. VIII §2): root, third,
    seventh, thirteenth — the thirteenth displacing the fifth and sounding
    above the seventh. Diatonic: major 13th in major, minor in minor."""
    from music21 import scale as m21_scale

    pcs, names = diatonic_seventh_tones(5, key)
    root, third, _, seventh = (names[pc] for pc in pcs)
    tonic = key[0].upper() + key[1:]
    scale = (
        m21_scale.MinorScale(tonic) if is_minor(key) else m21_scale.MajorScale(tonic)
    )
    thirteenth = scale.pitchFromDegree(3).name
    seventh_pc = m21_pitch.Pitch(seventh).pitchClass
    thirteenth_pc = m21_pitch.Pitch(thirteenth).pitchClass
    voicings = []
    for chord in _four_tone_voicings(root, (third, seventh, thirteenth), "V13"):
        pcs = [m21_pitch.Pitch(p).pitchClass for p in chord.pitches()]
        if pcs.index(thirteenth_pc) > pcs.index(seventh_pc):  # 13 above 7 (§2)
            voicings.append(chord)
    return voicings


_THIRTEENTH_WAYS = ("decorative", "true thirteenth", "common tone")


def _realize_thirteenth_cell(key: str, rng: random.Random, way: str):
    """Approach — V13 — exit, per the named way: the fall to the fifth over
    a standing dominant (the exit chord is V7), the direct leap to the
    tonic root, or the thirteenth held into the tonic chord."""
    from theoria.exercises.kitson import _fifth_omitted_voicings

    exit_item = (5, "7") if way == "decorative" else 1
    approaches = _clean2(_item_options(1, key), key)
    thirteenths = [
        v
        for v in _dominant_thirteenth_voicings(key)
        if not any(
            x.severity == Severity.ERROR for x in rules2.check_chord(v, key)
        )
    ]
    exits = _clean2(_item_options2(exit_item, key), key)
    if way == "true thirteenth":
        # the leap to the tonic root converges three voices on it — like
        # V7, the true thirteenth resolves onto a fifth-omitted tonic
        exits = exits + _clean2(_fifth_omitted_voicings(1, key), key)
    tonic_pc = m21_pitch.Pitch(key[0].upper() + key[1:]).pitchClass
    thirteenth_pc = (tonic_pc + (4 if not is_minor(key) else 3)) % 12
    rng.shuffle(approaches)
    for first in approaches:
        for chord in sorted(thirteenths, key=lambda v: rng.random()):
            if any(
                x.severity == Severity.ERROR
                for x in rules2.check_connection(first, chord, key)
            ):
                continue
            voice_index = next(
                i
                for i, p in enumerate(chord.pitches())
                if m21_pitch.Pitch(p).pitchClass == thirteenth_pc
            )
            candidates = []
            for second in exits:
                move = semitones_between(
                    chord.pitches()[voice_index], second.pitches()[voice_index]
                )
                if way == "common tone" and move != 0:
                    continue
                if way == "true thirteenth" and move == 0:
                    continue
                if any(
                    x.severity == Severity.ERROR
                    for x in rules2.check_connection(chord, second, key)
                    if x.rule_id != "KIT-NEAREST"
                ):
                    continue
                if any(
                    x.severity == Severity.ERROR
                    for x in rules2.check_thirteenth(chord, second, key)
                ):
                    continue
                motion = sum(
                    abs(semitones_between(a, b))
                    for a, b in zip(chord.pitches()[1:], second.pitches()[1:])
                )
                candidates.append((motion, rng.random(), second))
            if candidates:
                _, _, second = min(candidates, key=lambda item: item[:2])
                return first, chord, second
    raise ValueError(f"No {way} thirteenth in {key}")


def thirteenth_cells(key: str = "C", items: int = 3, seed: int = 1) -> Exercise:
    """The dominant thirteenth three ways (ch. VIII §§2-4): decorating a
    standing dominant (falling to the fifth), as a true chord (leaping
    direct to the tonic root), and held over as a common tone. The
    worksheet blanks the thirteenth chord itself — the book's blank-space
    drill (Exercises (8)-(12))."""
    rng = random.Random(seed)
    picks = [_THIRTEENTH_WAYS[i % len(_THIRTEENTH_WAYS)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    plans = []
    for way in picks:
        first, chord, second = _realize_thirteenth_cell(key, rng, way)
        plans.append([way])
        exit_label = "V7" if way == "decorative" else degree_label(1, key)
        cells = (
            (degree_label(1, key), first, True),
            (f"{way}: V13", chord, False),
            (exit_label, second, True),
        )
        for label, entry, given in cells:
            worksheet.append(
                _measure(
                    number, label, list(entry.pitches()) if given else None, key
                )
            )
            answer.append(_measure(number, label, list(entry.pitches()), key))
            number += 1
    return Exercise(
        id=f"thirteenth-cells-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="thirteenth-cells",
        title=f"The dominant thirteenth in {_key_name(key)}",
        instructions=(
            "The outer chords are given; write the dominant thirteenth "
            "between them. Four parts: root, third, seventh, thirteenth — "
            "the thirteenth stands in for the fifth and must sound above "
            "the seventh. Its exits: fall one step to the fifth while the "
            "dominant stands; leap down direct to the tonic root (the true "
            "chord); or hold as a common tone of the chord that follows. "
            "A true dominant discord always carries its seventh."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("72-80", "The dominant thirteenth, ch. VIII §§1-9"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. IV: elementary modulation (a) (module 04)


def _related_keys(key: str) -> list[str]:
    """Kitson's nearly related keys (ch. IV §5), in a fixed order: the
    dominant and subdominant sides, the relative, and the relatives of the
    two sides — C major ↔ G, F, a, e, d; A minor ↔ e, d, C, G, F."""
    from theoria.core.harmony import key_down_fifth, key_up_fifth, relative_key

    up, down = key_up_fifth(key), key_down_fifth(key)
    return [up, down, relative_key(key), relative_key(up), relative_key(down)]


def _pivot_choice(from_key: str, to_key: str):
    """(degree in from_key, degree in to_key) of the pivot: ideally neither
    the old tonic nor the new tonic or dominant (§4); where no such chord
    exists, the forced §6 cases take what there is (C to D minor pivots on
    the D minor chord itself). Toward a minor key the pivot must not carry
    the natural seventh degree (III, v, VII re-readings) — the raised
    leading note of the coming dominant would cross-relate against it
    (Part I ch. VII)."""
    from theoria.core.harmony import neutral_degrees, pivot_degree

    def diminished(key):  # ii° and vii° cannot pivot: the d5 wants preparing
        return {2, 7} if is_minor(key) else {7}

    candidates = [
        (d, pivot_degree(d, from_key, to_key))
        for d in neutral_degrees(from_key, to_key)
        if d not in diminished(from_key)
    ]
    candidates = [(d, t) for d, t in candidates if t not in diminished(to_key)]
    banned_targets = {1, 3, 5} if is_minor(to_key) else {1, 5}
    ideal = [
        (d, t) for d, t in candidates if d != 1 and t not in banned_targets
    ]
    pool = ideal or candidates
    if not pool:
        raise ValueError(f"No pivot between {from_key} and {to_key}")
    return pool[0], not ideal


def _clean2(pool, key):
    return [
        v
        for v in pool
        if not any(x.severity == Severity.ERROR for x in rules2.check_chord(v, key))
    ]


def _realize_two_key(pools, keys, romans, rng: random.Random):
    """DFS over per-position pools where position i is checked in keys[i]
    and each connection in the ARRIVAL chord's key (the pivot re-read in
    the new key wears its new roman for that check). `romans[i]` optionally
    relabels chord i for the checks of position i+1's key. Every adjacent
    pair also passes the false-relation check."""

    def relabeled(chord, i):
        return replace(chord, roman=romans[i]) if romans[i] else chord

    def extend(path, position):
        if position == len(pools):
            return path
        key = keys[position]
        seam = key != keys[position - 1]
        scored = []
        for candidate in pools[position]:
            prior = relabeled(path[-1], position - 1)
            connection = rules2.check_connection(prior, candidate, key)
            if seam:
                # ch. VII's minor cross-relation rule polices ONE key; at
                # the seam the same-voice false-relation rule takes over
                connection = [
                    v for v in connection if v.rule_id != "KIT-CROSS-REL"
                ]
            connection += rules2.check_false_relation(path[-1], candidate)
            if any(v.severity == Severity.ERROR for v in connection):
                continue
            motion = sum(
                abs(semitones_between(a, b))
                for a, b in zip(path[-1].pitches()[1:], candidate.pitches()[1:])
            )
            scored.append((len(connection), motion, rng.random(), candidate))
        for *_, candidate in sorted(scored, key=lambda item: item[:3]):
            result = extend(path + [candidate], position + 1)
            if result is not None:
                return result
        return None

    firsts = sorted(pools[0], key=lambda v: rng.random())
    for first in firsts:
        path = extend([first], 1)
        if path is not None:
            return path
    raise ValueError("No realization across the key seam")


def pivot_modulation(key: str = "C", items: int = 5, seed: int = 1) -> Exercise:
    """Modulate in a few chords to each nearly related key (ch. IV §§2-6;
    Exercises (1)): tonic — pivot chord — dominant of the new key (with its
    seventh when the plain dominant carries no foreign note) — new tonic."""
    rng = random.Random(seed)
    targets = _related_keys(key)
    picks = [targets[i % len(targets)] for i in range(items)]
    worksheet, answer, number = [], [], 1
    plans = []
    for target in picks:
        (pivot_from, pivot_to), forced = _pivot_choice(key, target)
        dominant_pool = _item_options(5, target)
        plain_v_foreign = rules2.has_foreign_note(dominant_pool[0], key)
        dominant_item = (5, "") if plain_v_foreign else (5, "7")
        pools = [
            _clean2(_item_options(1, key), key),
            _clean2(_item_options(pivot_from, key), key),
            _clean2(_item_options2(dominant_item, target), target),
            _clean2(_item_options(1, target), target),
        ]
        keys = [key, key, target, target]
        romans = [None, degree_label(pivot_to, target), None, None]
        chords = _realize_two_key(pools, keys, romans, rng)
        # the new key really is established (§1)
        if rules2.check_key_establishment(chords[2], chords[3], key):
            raise RuntimeError(f"{key}->{target}: no foreign note in the confirmation")
        pivot_label = (
            f"{degree_label(pivot_from, key)} = {degree_label(pivot_to, target)}"
        )
        labels = [
            f"to {_key_name(target)}: {degree_label(1, key)}",
            pivot_label,
            _item_label2(dominant_item, target),
            degree_label(1, target),
        ]
        plans.append(
            [target, pivot_label, "forced" if forced else "ideal"]
        )
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"pivot-modulation-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="pivot-modulation",
        title=f"Modulate from {_key_name(key)} to its related keys",
        instructions=(
            "Write each modulation in four chords: the home tonic; a pivot "
            "chord approached in the old key and quitted in the new (its "
            "double name is given); then the new key's dominant and tonic. "
            "The confirmation must carry a note foreign to the key quitted "
            "— where the plain dominant has none, its minor seventh is "
            "added. Chromatic alterations stay in one part (no false "
            "relation)."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("34-37", "Elementary modulation, ch. IV §§1-6, and Exercises (1)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def transition(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Write transitions (ch. IV §11; Exercises (2)): the abrupt modulation
    with no pivot — the old tonic juxtaposed with the new key's dominant
    seventh, linked by a common note kept in its part."""
    from theoria.core.harmony import chord_tones as _tones

    rng = random.Random(seed)
    tonic_pcs = set(_tones(1, key)[0])
    # only targets whose dominant seventh shares a tone with the old tonic
    # can be transitioned to at all — the common note IS the link
    targets = [
        t
        for t in _related_keys(key)
        if tonic_pcs & set(diatonic_seventh_tones(5, t)[0])
    ]
    picks = [targets[i % len(targets)] for i in range(items)]
    worksheet, answer, number = [], [], 1
    plans = []
    for target in picks:
        pools = [
            _clean2(_item_options(1, key), key),
            _clean2(_item_options2((5, "7"), target), target),
            _clean2(_item_options(1, target), target),
        ]
        keys = [key, target, target]
        romans = [None, None, None]
        for _ in range(20):
            chords = _realize_two_key(pools, keys, romans, rng)
            if not rules2.check_transition_link(chords[0], chords[1]):
                break
        else:
            raise RuntimeError(f"No linked transition {key}->{target}")
        if rules2.check_key_establishment(chords[1], chords[2], key):
            raise RuntimeError(f"{key}->{target}: transition establishes nothing")
        labels = [
            f"to {_key_name(target)}: {degree_label(1, key)}",
            "V7",
            degree_label(1, target),
        ]
        plans.append([target])
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"transition-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="transition",
        title=f"Transitions from {_key_name(key)}",
        instructions=(
            "Write each transition in three chords: the old tonic set "
            "directly against the new key's dominant seventh — no common "
            "chord between them, only a common note kept in its part — "
            "then the new tonic. Chromatic alterations stay in one voice. "
            "Transitions serve mid-phrase; never at the end of a normal "
            "phrase."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("39-40", "Transition, ch. IV §11, and Exercises (2)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. V: elementary modulation (b) — the sixteen-bar period (module 05)


def period_plan(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Design a 16-bar period to Kitson's scheme (ch. V §2): phrase 1 at
    home, phrase 2 closing off the flat side, phrase 3 visiting the flat
    side (often sequentially), phrase 4 home again. The answer gives the
    four phrase-ending cadences as signposts — the student composes the
    bars between (a model of the whole period is the transcribed figure)."""
    from theoria.core.harmony import key_down_fifth, key_up_fifth, relative_key

    rng = random.Random(seed)
    sharp_side = [key_up_fifth(key), relative_key(key), relative_key(key_up_fifth(key))]
    flat_keys = [key_down_fifth(key), relative_key(key_down_fifth(key))]
    worksheet, answer, number = [], [], 1
    schemes = []
    for _ in range(items):
        phrase2 = sharp_side[rng.randrange(len(sharp_side))]
        third = list(flat_keys)
        rng.shuffle(third)
        scheme = [key, phrase2, third, key]
        if rules2.check_period_scheme(scheme, key):
            raise RuntimeError(f"Unlawful scheme drawn in {key}")
        schemes.append(scheme)
        stations = (
            (f"bars 1-4: {_key_name(key)}", key),
            (f"bars 5-8: to {_key_name(phrase2)}", phrase2),
            (f"bars 9-12: {_key_name(third[0])}, {_key_name(third[1])}", third[0]),
            (f"bars 13-16: home to {_key_name(key)}", key),
        )
        for label, station_key in stations:
            options = [
                _clean2(_item_options(5, station_key), station_key),
                _clean2(_item_options(1, station_key), station_key),
            ]
            chords = _validated2(_realize2(options, station_key, rng), station_key)
            worksheet.append(_measure(number, label, None, key))
            answer.append(
                _measure(number, label, list(chords[0].pitches()), station_key)
            )
            number += 1
            worksheet.append(_measure(number, "", None, key))
            answer.append(
                _measure(number, "", list(chords[1].pitches()), station_key)
            )
            number += 1
    return Exercise(
        id=f"period-plan-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="period-plan",
        title=f"Plan a sixteen-bar period in {_key_name(key)}",
        instructions=(
            "Compose a 16-bar period (two 8-bar sentences) to the scheme "
            "given: establish the tonic through the first phrase; end the "
            "second with a full close in the key named (never the flat "
            "side); let the third phrase visit the flat-side keys, ideally "
            "as two sequential sub-sections; and bring the fourth phrase "
            "home gradually. The answer shows each phrase's closing "
            "cadence as a signpost — the bars between are yours."
        ),
        key=key,
        seed=seed,
        params={"items": items, "schemes": schemes},
        sources=[
            _kitson2_source("46-49", "The sixteen-bar period, ch. V §§1-3, and Exercises (3)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# ---------------------------------------------------------------------------
# ch. IX: additional exercises — the examination problem types (module 09)


def given_inner_voice(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Type IV of the exam problems (ch. IX p. 91): the alto of a simple
    phrase is given; write the other three voices. Settle the cadences
    first, then the bass, then the rest."""
    templates = (
        _PHRASE_TEMPLATES_MINOR if is_minor(key) else _PHRASE_TEMPLATES_MAJOR
    )
    rng = random.Random(seed)
    picks = [templates[i % len(templates)] for i in range(items)]
    rng.shuffle(picks)
    worksheet, answer, number = [], [], 1
    plans = []
    for plan in picks:
        plans.append([list(p) if isinstance(p, tuple) else p for p in plan])
        options = [_item_options2(item, key) for item in plan]
        chords = _validated2(
            _realize2(options, key, rng, free_sevenths=True),
            key,
            free_sevenths=True,
        )
        for item, chord in zip(plan, chords):
            label = _item_label2(item, key)
            worksheet.append(_measure(number, label, [chord.alto], key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"given-inner-voice-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="given-inner-voice",
        title=f"A given alto in {_key_name(key)}",
        instructions=(
            "Only the alto is given. Add soprano, tenor, and bass: settle "
            "the cadences first, then design the bass, then fill the "
            "remaining voice. The dull given part is no excuse for dull "
            "harmony. The answer shows one good setting; others exist."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("91", "Type IV: harmonization of a given inner part, ch. IX, and Exercises (5)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def there_and_back(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Type VI in its short form (ch. IX Exercises (7)-(8)): an eight-bar
    sentence of two phrases — out to a related key by pivot, and back."""
    rng = random.Random(seed)
    targets = _related_keys(key)
    picks = [targets[i % len(targets)] for i in range(items)]
    worksheet, answer, number = [], [], 1
    plans = []
    for target in picks:
        (out_from, out_to), _ = _pivot_choice(key, target)
        (back_from, back_to), _ = _pivot_choice(target, key)
        dominant_out = (
            (5, "") if rules2.has_foreign_note(_item_options(5, target)[0], key)
            else (5, "7")
        )
        pools = [
            _clean2(_item_options(1, key), key),
            _clean2(_item_options(out_from, key), key),
            _clean2(_item_options2(dominant_out, target), target),
            _clean2(_item_options(1, target), target),
            _clean2(_item_options(back_from, target), target),
            _clean2(_item_options2((5, "7"), key), key),
            _clean2(_item_options(1, key), key),
        ]
        keys = [key, key, target, target, target, key, key]
        romans = [
            None,
            degree_label(out_to, target),
            None,
            None,
            degree_label(back_to, key),
            None,
            None,
        ]
        chords = _realize_two_key(pools, keys, romans, rng)
        plans.append([target])
        labels = [
            f"to {_key_name(target)}: {degree_label(1, key)}",
            f"{degree_label(out_from, key)} = {degree_label(out_to, target)}",
            _item_label2(dominant_out, target),
            degree_label(1, target),
            f"{degree_label(back_from, target)} = {degree_label(back_to, key)}",
            "V7",
            degree_label(1, key),
        ]
        for label, chord in zip(labels, chords):
            worksheet.append(_measure(number, label, None, key))
            answer.append(_measure(number, label, list(chord.pitches()), key))
            number += 1
    return Exercise(
        id=f"there-and-back-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="there-and-back",
        title=f"Out and home again from {_key_name(key)}",
        instructions=(
            "Write each sentence in seven chords: out to the named key "
            "through a pivot, confirm it — then back through a second "
            "pivot to a full close at home. Both pivots wear their double "
            "names; every seam keeps its chromatic alterations in one "
            "voice."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": plans},
        sources=[
            _kitson2_source("92", "Type VI: sentences with prescribed modulations, ch. IX, and Exercises (7)-(8)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


_GROUND_PLAN = (1, 4, (1, "6"), (2, "6"), 5, 1)


def ground_bass(key: str = "C", items: int = 1, seed: int = 1) -> Exercise:
    """Type VII (ch. IX pp. 92-93; Exercises (11)), in miniature: a ground
    stated alone, then harmonized plain, then with a suspension at the
    cadence — Kitson's staged plan for variations over an unchanging
    bass."""
    from theoria.exercises.kitson import _accented_measures

    rng = random.Random(seed)
    worksheet, answer, number = [], [], 1
    chords = _validated2(
        _realize2([_item_options2(i, key) for i in _GROUND_PLAN], key, rng), key
    )
    # the suspension for the third statement: the voice falling by step
    # into the final chord holds over instead
    final, before = chords[-1], chords[-2]
    suspended = None
    for voice_index in (3, 2, 1):
        move = semitones_between(
            before.pitches()[voice_index], final.pitches()[voice_index]
        )
        if move in (-1, -2):
            voice = ("bass", "tenor", "alto", "soprano")[voice_index]
            candidate = before.pitches()[voice_index]
            if not any(
                v.severity == Severity.ERROR
                for v in rules2.check_suspension(before, final, voice, candidate, key)
            ):
                suspended = candidate
                break
    statements = ("the ground alone", "plain chords", "with a suspension")
    for statement in statements[: max(2, min(items + 1, 3))]:
        for position, (item, chord) in enumerate(zip(_GROUND_PLAN, chords)):
            label = (
                f"{statement}: {_item_label2(item, key)}"
                if position == 0
                else _item_label2(item, key)
            )
            if statement == "the ground alone":
                pitches = [chord.bass]
            else:
                pitches = list(chord.pitches())
            is_suspension_spot = (
                statement == "with a suspension"
                and position == len(chords) - 1
                and suspended is not None
            )
            worksheet.append(
                _measure(
                    number,
                    label,
                    [chord.bass] if statement != "the ground alone" else pitches,
                    key,
                )
            )
            if is_suspension_spot:
                answer.append(
                    _accented_measures(number, label, chord, suspended, key)
                )
            else:
                answer.append(_measure(number, label, pitches, key))
            number += 1
    return Exercise(
        id=f"ground-bass-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="ground-bass",
        title=f"A ground bass in {_key_name(key)}",
        instructions=(
            "The ground is stated alone, then repeats unchanged beneath "
            "each variation. Harmonize the second statement in plain "
            "chords; in the third, feature a suspension at the cadence. "
            "Kitson's fuller plan adds a final statement of passing and "
            "auxiliary notes — the bass never changes."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plan": [list(p) if isinstance(p, tuple) else p for p in _GROUND_PLAN]},
        sources=[
            _kitson2_source("92-96", "Type VII: the ground bass, ch. IX, and Exercises (11)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


KITSON2_GENERATORS = {
    "seventh-preparation": seventh_preparation,
    "seventh-chain": seventh_chain,
    "cadence-approach-ii7": cadence_approach_ii7,
    "seventh-inner-voices": seventh_inner_voices,
    "added-sixth-close": added_sixth_close,
    "freed-resolution": freed_resolution,
    "borrowed-supertonic": borrowed_supertonic,
    "seventh-context": seventh_context,
    "particular-inner-voices": particular_inner_voices,
    "changing-notes": changing_notes,
    "anticipation-rewrite": anticipation_rewrite,
    "chromatic-passing": chromatic_passing,
    "pivot-modulation": pivot_modulation,
    "transition": transition,
    "suspension-cells": suspension_cells,
    "bass-suspension": bass_suspension,
    "ornamental-resolution": ornamental_resolution,
    "ninth-cells": ninth_cells,
    "enharmonic-diminished": enharmonic_diminished,
    "thirteenth-cells": thirteenth_cells,
    "period-plan": period_plan,
    "given-inner-voice": given_inner_voice,
    "there-and-back": there_and_back,
    "ground-bass": ground_bass,
}
