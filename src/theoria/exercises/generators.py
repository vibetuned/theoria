"""Seeded exercise generators (deterministic per seed).

Following the book's order: spelling the diatonic triads (pp. 34–37), then
connecting root-position triads with a common tone (pp. 43–47). Answer keys
for connections are produced by the rule-validated realizer, and the full
answer progression is re-checked at generation time — a generator that emits
a rule-breaking answer raises instead of shipping it.
"""

from __future__ import annotations

import random
import re

from music21 import chord as m21_chord
from music21 import clef as m21_clef
from music21 import expressions
from music21 import key as m21_key
from music21 import layout, meter, note, stream
from music21 import pitch as m21_pitch
from music21.musicxml.m21ToXml import GeneralObjectExporter

from theoria.core import Progression
from theoria.core.pitches import semitones_between
from theoria.exercises.model import Exercise, SourceRef
from theoria.core.harmony import (
    circle_shift,
    degree_label,
    is_minor,
    key_down_fifth,
    key_up_fifth,
    neutral_degrees,
    pivot_degree,
    relative_key,
)
from theoria.exercises.realize import realize_phrase
from theoria.rules import Severity, check_progression, classify_root_progression

def _key_name(key: str) -> str:
    """Human name of a key: 'a' -> 'A minor', 'E-' -> 'Eb major'."""
    mode = "minor" if key[0].islower() else "major"
    tonic = (key[0].upper() + key[1:]).replace("-", "b")
    return f"{tonic} {mode}"


# degrees a third/fourth/fifth/sixth apart share at least one tone
_COMMON_TONE_DIFFS = {2, 3, 4, 5}


# middle C: lowest octave that still reads comfortably on the treble staff
_TREBLE_OCTAVE = 4


def _split_pitches(pitches: list[str]) -> tuple[list[str], list[str]]:
    """Grand-staff split. Four or more tones is chord writing (module 3 on):
    the top three — a complete triad whenever the bass doubles — go to the
    treble staff, the rest to the bass, keyboard style. Fewer tones (the
    early spelling drills, scale forms, overtone rows) split by register
    at middle C."""
    ordered = sorted(pitches, key=lambda p: m21_pitch.Pitch(p).ps)
    if len(ordered) >= 4:
        return ordered[-3:], ordered[:-3]
    treble = [p for p in ordered if m21_pitch.Pitch(p).octave >= _TREBLE_OCTAVE]
    bass = [p for p in ordered if m21_pitch.Pitch(p).octave < _TREBLE_OCTAVE]
    return treble, bass


def _measure_pair(number: int, key: str) -> tuple[stream.Measure, stream.Measure]:
    """Aligned treble/bass measures; the first pair carries clefs, key, meter."""
    treble = stream.Measure(number=number)
    bass = stream.Measure(number=number)
    if number == 1:
        treble.append(m21_clef.TrebleClef())
        bass.append(m21_clef.BassClef())
        for measure in (treble, bass):
            measure.append(m21_key.Key(key))
            measure.append(meter.TimeSignature("4/4"))
    return treble, bass


def _append_split(
    treble: stream.Measure,
    bass: stream.Measure,
    pitches: list[str],
    quarter_length: float,
) -> list[m21_chord.Chord]:
    """Append one sonority to both staves per `_split_pitches`; a staff with
    no tones gets an aligned rest. Returns the sounding elements."""
    elements = []
    for measure, staff_pitches in zip((treble, bass), _split_pitches(pitches)):
        if staff_pitches:
            element = m21_chord.Chord(staff_pitches, quarterLength=quarter_length)
            elements.append(element)
        else:
            element = note.Rest(quarterLength=quarter_length)
        measure.append(element)
    return elements


def _measure(
    number: int, label: str, pitches: list[str] | None, key: str
) -> tuple[stream.Measure, stream.Measure]:
    """One labelled 4/4 measure of the grand staff: the chord split over the
    two staves, or aligned whole rests where the pupil is to write."""
    treble, bass = _measure_pair(number, key)
    treble.insert(0, expressions.TextExpression(label))
    if pitches is None:
        treble.append(note.Rest(quarterLength=4.0))
        bass.append(note.Rest(quarterLength=4.0))
    else:
        _append_split(treble, bass, pitches, 4.0)
    return treble, bass


def _score(measures: list[tuple[stream.Measure, stream.Measure]]) -> str:
    """A grand staff (one part, two staves): music21 joins the two PartStaff
    siblings of a braced StaffGroup into a single part with <staves>2>."""
    treble = stream.PartStaff()
    bass = stream.PartStaff()
    for treble_measure, bass_measure in measures:
        treble.append(treble_measure)
        bass.append(bass_measure)
    score = stream.Score()
    score.insert(0, treble)
    score.insert(0, bass)
    score.insert(0, layout.StaffGroup([treble, bass], symbol="brace"))
    xml = GeneralObjectExporter().parse(score).decode("utf-8")
    return _stable_part_ids(xml)


def _stable_part_ids(xml: str) -> str:
    """music21 derives part ids from object identity (fresh every export);
    rewrite them to P1, P2, ... so equal seeds give byte-identical MusicXML."""
    ids = list(dict.fromkeys(re.findall(r'<score-part id="([^"]+)"', xml)))
    for i, old in enumerate(ids, start=1):
        xml = xml.replace(f'id="{old}"', f'id="P{i}"')
    return xml


def triad_spelling(key: str = "C", items: int = 8, seed: int = 1) -> Exercise:
    """Spell the triad on a given scale degree, in root position."""
    from theoria.exercises.realize import triad_tones

    rng = random.Random(seed)
    degrees = [rng.randint(1, 7) for _ in range(items)]
    worksheet, answer = [], []
    for i, degree in enumerate(degrees, start=1):
        label = degree_label(degree, key)
        (_, names) = triad_tones(degree, key)
        # close position stacked upward from the root in octave 4
        tones = list(names.values())
        pitches = [f"{tones[0]}4"]
        for tone in tones[1:]:
            octave = 4
            while semitones_between(pitches[-1], f"{tone}{octave}") <= 0:
                octave += 1
            pitches.append(f"{tone}{octave}")
        worksheet.append(_measure(i, label, None, key))
        answer.append(_measure(i, label, pitches, key))
    return Exercise(
        id=f"triad-spelling-{key.lower()}-s{seed}-n{items}",
        type="triad-spelling",
        title=f"Spell the diatonic triads in {_key_name(key)}",
        instructions=(
            "For each scale degree shown, write the triad in root position "
            "(root, third, fifth)."
        ),
        key=key,
        seed=seed,
        params={"items": items, "degrees": degrees},
        sources=[
            SourceRef(pages="34-37", note="Die leitereigenen Dreiklänge"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def chord_connection(key: str = "C", items: int = 6, seed: int = 1) -> Exercise:
    """Connect root-position triads sharing a common tone, four parts,
    root doubled, following the law of the shortest way."""
    rng = random.Random(seed)
    degrees = [1]
    while len(degrees) < items:
        current = degrees[-1]
        choices = [
            d
            for d in range(1, 7)  # VII is postponed in the book's order
            if d != current and (d - current) % 7 in _COMMON_TONE_DIFFS
        ]
        degrees.append(rng.choice(choices))

    chords = realize_phrase(degrees, key)

    progression = Progression(key=key, chords=tuple(chords))
    errors = [
        v for v in check_progression(progression) if v.severity == Severity.ERROR
    ]
    if errors:
        raise RuntimeError(f"Generated answer violates rules: {errors}")

    worksheet, answer = [], []
    for i, (degree, chord) in enumerate(zip(degrees, chords), start=1):
        label = degree_label(degree, key)
        pitches = list(chord.pitches())
        worksheet.append(_measure(i, label, pitches if i == 1 else None, key))
        answer.append(_measure(i, label, pitches, key))
    return Exercise(
        id=f"chord-connection-{key.lower()}-s{seed}-n{items}",
        type="chord-connection",
        title=f"Connect the triads in {_key_name(key)}",
        instructions=(
            "Continue in four parts from the given chord. Root position, root "
            "doubled. Hold the common tone in the same voice (harmonisches "
            "Band); move every other voice the shortest way. No parallel "
            "fifths or octaves."
        ),
        key=key,
        seed=seed,
        params={"items": items, "degrees": degrees},
        sources=[
            SourceRef(pages="43-47", note="Verbindung der leitereigenen Haupt- und Nebendreiklänge"),
            SourceRef(pages="44", note="Gesetz des nächsten Weges"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def saetzchen(key: str = "C", items: int = 8, seed: int = 1) -> Exercise:
    """A little phrase (Sätzchen), the capstone of the first module: begins
    and ends on I, every connection shares a common tone, closing IV–I or V–I
    ("Das Sätzchen beginnt und schließt mit dem Dreiklang der I. Stufe",
    p. 47). The realized answer is the reference MusicXML the piano practice
    app compares student input against."""
    if items < 4:
        raise ValueError("A Sätzchen needs at least 4 chords")
    rng = random.Random(seed)
    degrees = _saetzchen_plan(rng, items)

    chords = realize_phrase(degrees, key)
    progression = Progression(key=key, chords=tuple(chords))
    errors = [
        v for v in check_progression(progression) if v.severity == Severity.ERROR
    ]
    if errors:
        raise RuntimeError(f"Generated answer violates rules: {errors}")

    worksheet, answer = [], []
    for i, (degree, chord) in enumerate(zip(degrees, chords), start=1):
        label = degree_label(degree, key)
        pitches = list(chord.pitches())
        worksheet.append(_measure(i, label, pitches if i == 1 else None, key))
        answer.append(_measure(i, label, pitches, key))
    return Exercise(
        id=f"saetzchen-{key.lower()}-s{seed}-n{items}",
        type="saetzchen",
        title=f"Little phrase (Sätzchen) in {_key_name(key)}",
        instructions=(
            "Realize the degree plan in four parts, starting from the given "
            "chord. Root position, root doubled. Hold the common tone in the "
            "same voice; move every other voice the shortest way. The phrase "
            "begins and ends on I."
        ),
        key=key,
        seed=seed,
        params={
            "items": items,
            "degrees": degrees,
            "progression_types": [
                classify_root_progression(a, b)
                for a, b in zip(degrees, degrees[1:])
            ],
        },
        sources=[
            SourceRef(pages="47-53", note="Übungen: kleine Sätzchen — beginnt und schließt mit der I. Stufe"),
            SourceRef(pages="44", note="Gesetz des nächsten Weges"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def _saetzchen_plan(rng: random.Random, items: int) -> list[int]:
    """Degree plan: starts on 1, ends [4 or 5] -> 1, adjacent degrees always
    share a common tone. Retries until the chain meets the close."""
    for _ in range(200):
        close = rng.choice([4, 5])
        degrees = [1]
        for _ in range(items - 3):
            current = degrees[-1]
            degrees.append(
                rng.choice(
                    [
                        d
                        for d in range(1, 7)
                        if d != current and (d - current) % 7 in _COMMON_TONE_DIFFS
                    ]
                )
            )
        if degrees[-1] != close and (close - degrees[-1]) % 7 in _COMMON_TONE_DIFFS:
            return degrees + [close, 1]
    raise RuntimeError("Could not build a valid Sätzchen plan")


# partials 1-8 as intervals above the fundamental; the 7th is notated as a
# minor 21st (flat seventh two octaves up) — an approximation the lesson flags
PARTIAL_INTERVALS = ("P1", "P8", "P12", "P15", "M17", "P19", "m21", "P22")
FUNDAMENTALS = ("C2", "D2", "E-2", "F2", "G2", "A2", "B-1")


def overtone_spelling(key: str = "C", items: int = 4, seed: int = 1) -> Exercise:
    """Write the first eight partials over a given fundamental. `key` is
    unused (fundamentals are drawn per item); kept for the generator API."""
    from music21 import interval as m21_interval
    from music21 import pitch as m21_pitch

    rng = random.Random(seed)
    fundamentals = [rng.choice(FUNDAMENTALS) for _ in range(items)]
    worksheet, answer = [], []
    number = 1
    for fundamental in fundamentals:
        base = m21_pitch.Pitch(fundamental)
        partials = [
            m21_interval.Interval(name).transposePitch(base).nameWithOctave
            for name in PARTIAL_INTERVALS
        ]
        for i, pitch in enumerate(partials, start=1):
            label = f"{fundamental}: partial {i}"
            given = pitch if i == 1 else None
            worksheet.append(_measure(number, label, [given] if given else None, "C"))
            answer.append(_measure(number, label, [pitch], "C"))
            number += 1
    return Exercise(
        id=f"overtone-spelling-s{seed}-n{items}",
        type="overtone-spelling",
        title="Spell the overtone series",
        instructions=(
            "For each fundamental, write the first eight partials. The "
            "seventh partial is notated as a flat seventh — remember it is "
            "only an approximation of the real overtone."
        ),
        key=key,
        seed=seed,
        params={"items": items, "fundamentals": fundamentals},
        sources=[
            SourceRef(pages="14-19", note="Der Ton; die Obertonreihe (ch. III)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


KINSHIP_TONES = ("C4", "G4", "D4", "F4", "B-3", "E-4", "A4")


def fifth_kinship(key: str = "C", items: int = 6, seed: int = 1) -> Exercise:
    """For a given tone, write its overtone (fifth above) and its origin
    (fifth below): G <- C -> F. `key` unused; kept for the generator API."""
    from music21 import interval as m21_interval
    from music21 import pitch as m21_pitch

    rng = random.Random(seed)
    tones = [rng.choice(KINSHIP_TONES) for _ in range(items)]
    up, down = m21_interval.Interval("P5"), m21_interval.Interval("P-5")
    worksheet, answer = [], []
    number = 1
    for tone in tones:
        base = m21_pitch.Pitch(tone)
        overtone = up.transposePitch(base).nameWithOctave
        origin = down.transposePitch(base).nameWithOctave
        for label, pitch, given in (
            (f"{tone}: the tone", tone, True),
            ("its overtone (fifth up)", overtone, False),
            ("its origin (fifth down)", origin, False),
        ):
            worksheet.append(_measure(number, label, [pitch] if given else None, "C"))
            answer.append(_measure(number, label, [pitch], "C"))
            number += 1
    return Exercise(
        id=f"fifth-kinship-s{seed}-n{items}",
        type="fifth-kinship",
        title="Every tone points two ways",
        instructions=(
            "For each given tone, write the tone it generates (its strongest "
            "overtone, a fifth above) and the tone that generates it (its "
            "origin, a fifth below)."
        ),
        key=key,
        seed=seed,
        params={"items": items, "tones": tones},
        sources=[
            SourceRef(pages="14-23", note="Tone kinship: G <- C -> F (ch. III-IV)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def vii_resolution(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Phrases that pass through VII°: the diminished fifth must be prepared
    (II or IV before it), resolved down by step into III, and never doubled.
    `items` = number of phrases, each I–prep–VII–III–I."""
    rng = random.Random(seed)
    plans = [[1, rng.choice([2, 4]), 7, 3, 1] for _ in range(items)]

    worksheet, answer = [], []
    number = 1
    all_degrees = []
    for plan in plans:
        chords = realize_phrase(plan, key)
        progression = Progression(key=key, chords=tuple(chords))
        errors = [
            v for v in check_progression(progression) if v.severity == Severity.ERROR
        ]
        if errors:
            raise RuntimeError(f"Generated answer violates rules: {errors}")
        for i, (degree, chord) in enumerate(zip(plan, chords)):
            label = degree_label(degree, key)
            pitches = list(chord.pitches())
            worksheet.append(
                _measure(number, label, pitches if i == 0 else None, key)
            )
            answer.append(_measure(number, label, pitches, key))
            number += 1
        all_degrees.append(plan)
    return Exercise(
        id=f"vii-resolution-{key.lower()}-s{seed}-n{items}",
        type="vii-resolution",
        title=f"The seventh degree in {_key_name(key)}",
        instructions=(
            "Realize each phrase in four parts from the given chord. In VII "
            "the diminished fifth must already stand in the same voice in the "
            "chord before (preparation), must fall by step into the next "
            "chord (resolution), and is never doubled. Double the third of "
            "VII, not its root."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plans": all_degrees},
        sources=[
            SourceRef(pages="53-62", note="Die VII. Stufe: Vorbereitung und Auflösung der verminderten Quinte"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def _labelled_plan_exercise(
    *,
    exercise_id: str,
    exercise_type: str,
    title: str,
    instructions: str,
    key: str,
    seed: int,
    params: dict,
    sources: list[SourceRef],
    plans: list[list],
) -> Exercise:
    """Shared shape for phrase exercises: realize each plan, validate, give
    the first chord of each phrase in the worksheet."""
    from theoria.exercises.realize import item_label

    worksheet, answer = [], []
    number = 1
    for plan in plans:
        chords = realize_phrase(plan, key)
        progression = Progression(key=key, chords=tuple(chords))
        errors = [
            v for v in check_progression(progression) if v.severity == Severity.ERROR
        ]
        if errors:
            raise RuntimeError(f"Generated answer violates rules: {errors}")
        for i, (item, chord) in enumerate(zip(plan, chords)):
            label = item_label(item, key)
            pitches = list(chord.pitches())
            worksheet.append(_measure(number, label, pitches if i == 0 else None, key))
            answer.append(_measure(number, label, pitches, key))
            number += 1
    return Exercise(
        id=exercise_id,
        type=exercise_type,
        title=title,
        instructions=instructions,
        key=key,
        seed=seed,
        params=params,
        sources=sources,
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def sixth_chords(key: str = "C", items: int = 6, seed: int = 1) -> Exercise:
    """A Sätzchen-style phrase in which some middle chords stand as sixth
    chords (first inversion): same connection rules, freer bass."""
    rng = random.Random(seed)
    plan = None
    for _ in range(50):
        degrees = _saetzchen_plan(rng, items)
        eligible = list(range(1, items - 1))
        marked = sorted(rng.sample(eligible, k=min(2, len(eligible))))
        attempt = [
            (degree, 1) if i in marked else degree for i, degree in enumerate(degrees)
        ]
        try:
            realize_phrase(attempt, key)
        except ValueError:
            continue
        plan = attempt
        break
    if plan is None:
        raise RuntimeError(f"No realizable sixth-chord plan found (seed {seed})")
    return _labelled_plan_exercise(
        exercise_id=f"sixth-chords-{key.lower()}-s{seed}-n{items}",
        exercise_type="sixth-chords",
        title=f"Sixth chords in {_key_name(key)}",
        instructions=(
            "Realize the plan in four parts. Chords marked 6 take their third "
            "in the bass; do not double the bass tone of a sixth chord — "
            "double the root (or the fifth). All connection rules still hold."
        ),
        key=key,
        seed=seed,
        params={"items": items, "plan": [list(p) if isinstance(p, tuple) else p for p in plan]},
        sources=[
            SourceRef(pages="62-72", note="Der Sextakkord"),
            SourceRef(pages="87-92", note="Verbindung der Dreiklänge mit den Sextakkorden"),
        ],
        plans=[plan],
    )


def cadential_six_four(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Phrases closing through the cadential six-four: I–(IV|VI)–I6/4–V–I.
    The six-four's bass is approached by step, doubled, and held into V."""
    rng = random.Random(seed)
    plans = [[1, rng.choice([4, 6]), (1, 2), 5, 1] for _ in range(items)]
    return _labelled_plan_exercise(
        exercise_id=f"cadential-six-four-{key.lower()}-s{seed}-n{items}",
        exercise_type="cadential-six-four",
        title=f"The cadential six-four in {_key_name(key)}",
        instructions=(
            "Realize each phrase in four parts. The six-four chord doubles "
            "its bass tone, its bass is approached by common tone or step, "
            "and the next chord keeps the same bass: I 6/4 goes to V."
        ),
        key=key,
        seed=seed,
        params={
            "items": items,
            "plans": [[list(p) if isinstance(p, tuple) else p for p in plan] for plan in plans],
        },
        sources=[
            SourceRef(pages="92-99", note="Der Quartsextakkord"),
            SourceRef(pages="174-177", note="Der 6/4-Akkord in der Kadenz"),
        ],
        plans=plans,
    )


def _template_exercise(
    *,
    exercise_type: str,
    title: str,
    instructions: str,
    templates: list[list],
    pages: str,
    note: str,
    key: str,
    items: int,
    seed: int,
) -> Exercise:
    rng = random.Random(seed)
    plans = [rng.choice(templates) for _ in range(items)]
    return _labelled_plan_exercise(
        exercise_id=f"{exercise_type}-{key.lower()}-s{seed}-n{items}",
        exercise_type=exercise_type,
        title=title,
        instructions=instructions,
        key=key,
        seed=seed,
        params={
            "items": items,
            "plans": [
                [list(p) if isinstance(p, tuple) else p for p in plan]
                for plan in plans
            ],
        },
        sources=[SourceRef(pages=pages, note=note)],
        plans=plans,
    )


def seventh_resolution(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Root-position seventh chords: prepared, resolved down by step, root
    a fourth upward."""
    return _template_exercise(
        exercise_type="seventh-resolution",
        title=f"Seventh chords in {_key_name(key)}",
        instructions=(
            "Realize each phrase in four parts from the given chord. The "
            "seventh must already stand in the same voice in the chord before "
            "(preparation) and falls by step in the chord after (resolution); "
            "the root moves a fourth upward."
        ),
        templates=[
            [1, (2, "7"), 5, 1],
            [1, 4, (5, "7"), 1],
            [1, 6, (2, "7"), 5, 1],
            [1, 2, (5, "7"), 1],
        ],
        pages="99-110",
        note="Septakkorde: Vorbereitung und Auflösung",
        key=key,
        items=items,
        seed=seed,
    )


def seventh_inversions(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Inverted seventh chords (6/5, 4/3, 2); in the 2-chord the bass itself
    is the dissonance and falls to give a sixth chord."""
    return _template_exercise(
        exercise_type="seventh-inversions",
        title=f"Inversions of the seventh chord in {_key_name(key)}",
        instructions=(
            "Realize each phrase. The seventh keeps its duties in every "
            "position; in the 2-chord it lies in the bass, so the BASS falls "
            "by step and the next chord is a sixth chord."
        ),
        templates=[
            [1, (2, "6/5"), 5, 1],
            [1, 4, (5, "4/3"), 1],
            [1, 4, (5, "2"), (1, "6"), 5, 1],
            [1, (2, "6/5"), (5, "7"), 1],
        ],
        pages="110-112",
        note="Umkehrungen der Septakkorde",
        key=key,
        items=items,
        seed=seed,
    )


def seventh_chains(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Chains of seventh chords a fourth apart: each resolution prepares the
    next seventh — the chain feeds itself."""
    return _template_exercise(
        exercise_type="seventh-chains",
        title=f"Chains of seventh chords in {_key_name(key)}",
        instructions=(
            "Realize each phrase. In a chain of sevenths the falling seventh "
            "of one chord becomes preparation for the next; where the voices "
            "would deadlock, omit the fifth and double the root."
        ),
        templates=[
            [1, (2, "7"), (5, "7"), 1],
            [1, (6, "7"), (2, "7"), (5, "7"), 1],
            [1, 4, (2, "7"), (5, "7"), 1],
        ],
        pages="113-115",
        note="Verbindung von Septakkorden untereinander",
        key=key,
        items=items,
        seed=seed,
    )


def minor_scale_forms(key: str = "a", items: int = 1, seed: int = 1) -> Exercise:
    """The two melodic faces of the minor key: ascending with raised 6th and
    7th (the way up through the turning points), descending natural. One tone
    per measure; the tonic is given. `items`/`seed` are recorded but the
    content is fully determined by the key."""
    from music21 import scale as m21_scale

    tonic = key[0].upper() + key[1:]
    natural = m21_scale.MinorScale(tonic).getPitches(f"{tonic}4", f"{tonic}5")
    ascending = [p.transpose(0) for p in natural]
    for index in (5, 6):  # raise 6th and 7th on the way up
        ascending[index] = ascending[index].transpose("A1")
    descending = list(reversed(natural))

    worksheet, answer = [], []
    number = 1
    for form, tones in (("ascending", ascending), ("descending", descending)):
        for i, pitch in enumerate(tones):
            label = f"{form} {i + 1}"
            name = pitch.nameWithOctave
            given = number == 1 or (form == "descending" and i == 0)
            worksheet.append(_measure(number, label, [name] if given else None, key))
            answer.append(_measure(number, label, [name], key))
            number += 1
    return Exercise(
        id=f"minor-scale-forms-{key.lower().replace('-', 'b')}-s{seed}",
        type="minor-scale-forms",
        title=f"The two forms of {_key_name(key)}",
        instructions=(
            "Write the minor scale ascending with the raised sixth and "
            "seventh degrees (the turning points lead upward), then "
            "descending in its natural form (they lead downward)."
        ),
        key=key,
        seed=seed,
        params={"items": items},
        sources=[
            SourceRef(pages="116-131", note="Die Molltonart; Wendepunkte"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def no_band_connection(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Connections without a common tone (degrees a second apart): the upper
    voices move in contrary motion to the bass, each by the shortest way."""
    return _template_exercise(
        exercise_type="no-band-connection",
        title=f"Connections without a common tone in {_key_name(key)}",
        instructions=(
            "Realize each phrase. Where two chords share no tone (roots a "
            "second apart), every upper voice moves in contrary motion to "
            "the bass, each to the nearest chord tone. In minor, mind the "
            "turning points — the leading tone may rise with the bass, and "
            "the deceptive V-VI doubles the third of VI."
        ),
        templates=[
            [1, 4, 5, 1],
            [1, 5, 6, 4, 5, 1],
            [1, 2, 5, 1],
            [1, 4, 5, 6, 2, 5, 1],
        ],
        pages="137-139",
        note="Verbindung von Akkorden, die kein harmonisches Band haben",
        key=key,
        items=items,
        seed=seed,
    )


# Schoenberg's root-progression guidance (pp. 140-153): ascending progressions
# freely; steps welcome; a descending progression is embedded (followed by an
# ascending one); avoid monotony. Weights favor that mix.
_PLAN_WEIGHTS = {3: 4, 5: 2, 1: 2, 6: 2, 4: 1, 2: 1}  # diff mod 7 -> weight


def _design_model_plan(rng: random.Random, length: int, close: int) -> list[int]:
    """A model plan honoring the design guidance: begins and ends on I,
    closes over `close` (IV or V), never two descending progressions in a
    row, at least one step progression."""
    for _ in range(300):
        degrees = [1]
        previous_descending = False
        while len(degrees) < length - 2:
            current = degrees[-1]
            diffs = list(_PLAN_WEIGHTS)
            weights = [
                0
                if (previous_descending and classify_root_progression(current, (current + d - 1) % 7 + 1) == "descending")
                or (current + d - 1) % 7 + 1 == 7
                else _PLAN_WEIGHTS[d]
                for d in diffs
            ]
            if not any(weights):
                break
            diff = rng.choices(diffs, weights=weights)[0]
            nxt = (current + diff - 1) % 7 + 1
            previous_descending = classify_root_progression(current, nxt) == "descending"
            degrees.append(nxt)
        else:
            plan = degrees + [close, 1]
            transitions = [
                classify_root_progression(a, b) for a, b in zip(plan, plan[1:])
            ]
            if "step" not in transitions:
                continue
            if any(
                a == b == "descending" for a, b in zip(transitions, transitions[1:])
            ):
                continue
            try:
                realize_phrase(plan, "C")
            except ValueError:
                continue
            return plan
    raise RuntimeError("No model plan found")


def plan_design(key: str = "C", items: int = 8, seed: int = 1) -> Exercise:
    """The pupil designs the degree plan (Schoenberg's method: the pupil
    chooses the chord sequence). The worksheet gives only the first chord and
    the constraints; the answer key is ONE model solution — the piano app
    should treat other rule-abiding solutions as equally valid."""
    rng = random.Random(seed)
    close = rng.choice([4, 5])
    plan = _design_model_plan(rng, items, close)
    chords = realize_phrase(plan, key)
    progression = Progression(key=key, chords=tuple(chords))
    errors = [
        v for v in check_progression(progression) if v.severity == Severity.ERROR
    ]
    if errors:
        raise RuntimeError(f"Model answer violates rules: {errors}")

    worksheet, answer = [], []
    for i, (degree, chord) in enumerate(zip(plan, chords), start=1):
        label = degree_label(degree, key)
        pitches = list(chord.pitches())
        # the worksheet shows NO degree labels except the endpoints: the
        # design is the student's
        given_label = label if i in (1, len(plan)) else "?"
        worksheet.append(
            _measure(i, given_label, pitches if i == 1 else None, key)
        )
        answer.append(_measure(i, label, pitches, key))
    transitions = [classify_root_progression(a, b) for a, b in zip(plan, plan[1:])]
    return Exercise(
        id=f"plan-design-{key.lower()}-s{seed}-n{items}",
        type="plan-design",
        title=f"Design your own phrase in {_key_name(key)}",
        instructions=(
            f"Design a degree plan of {items} chords and realize it in four "
            "parts. Rules of the game: begin and end on I; close with IV-I "
            "or V-I; use mostly ascending progressions (a fourth up or a "
            "third down); use at least one step progression; never two "
            "descending progressions in a row. The answer key shows ONE "
            "model solution — yours may differ and still be right."
        ),
        key=key,
        seed=seed,
        params={
            "items": items,
            "model_plan": plan,
            "model_transitions": transitions,
            "constraints": {
                "begin_end": 1,
                "close": close,
                "min_step_progressions": 1,
                "no_consecutive_descending": True,
            },
        },
        sources=[
            SourceRef(pages="140-153", note="Anweisungen zur Erzielung günstiger Folgen; the pupil designs the sequence (ch. II, pp. 8-13)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# cadence templates per type: two body variants each
_CADENCE_PLANS = {
    "authentic-IV": [[1, 6, 4, 5, 1], [1, 3, 4, 5, 1]],
    "authentic-ii": [[1, 4, 2, 5, 1], [1, 6, 2, 5, 1]],
    "half": [[1, 6, 4, 5], [1, 4, 2, 5]],
    "plagal": [[1, 5, 1, 4, 1], [1, 2, 5, 1, 4, 1]],
    "full-64": [[1, 4, (1, "6/4"), 5, 1], [1, 6, (1, "6/4"), 5, 1]],
}


def cadences(key: str = "C", items: int = 3, seed: int = 1) -> Exercise:
    """Write closes of a named type: authentic (through IV or ii), half,
    plagal, or the full close with the cadential six-four."""
    rng = random.Random(seed)
    kinds = [rng.choice(sorted(_CADENCE_PLANS)) for _ in range(items)]
    plans = [rng.choice(_CADENCE_PLANS[kind]) for kind in kinds]
    exercise = _labelled_plan_exercise(
        exercise_id=f"cadences-{key.lower()}-s{seed}-n{items}",
        exercise_type="cadences",
        title=f"Cadences in {_key_name(key)}",
        instructions=(
            "Realize each phrase; its close is named in the exercise data. "
            "Authentic: V-I, approached through IV or ii. Half: the phrase "
            "rests on V — a comma, not a period. Plagal: IV-I after the "
            "authentic close. Full close: the cadential six-four announces V."
        ),
        key=key,
        seed=seed,
        params={
            "items": items,
            "cadence_types": kinds,
            "plans": [
                [list(p) if isinstance(p, tuple) else p for p in plan]
                for plan in plans
            ],
        },
        sources=[
            SourceRef(pages="153-167", note="Schlüsse und Kadenzen"),
            SourceRef(pages="174-177", note="Der 6/4-Akkord in der Kadenz"),
        ],
        plans=plans,
    )
    return exercise


def freer_vii(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """The freer treatment of vii°: in first inversion it passes between
    two shapes of the tonic without the old preparation duties."""
    return _template_exercise(
        exercise_type="freer-vii",
        title=f"The freer seventh degree in {_key_name(key)}",
        instructions=(
            "Realize each phrase. In first inversion, vii° needs no "
            "preparation: it passes between I and I6 (the bass walks by "
            "step), doubling its third. In root position, keep the old care."
        ),
        templates=[
            [1, (7, "6"), (1, "6"), 4, 5, 1],
            [1, (7, "6"), (1, "6"), 2, 5, 1],
            [1, 4, (7, "6"), (1, "6"), 5, 1],
        ],
        pages="178-181",
        note="Freiere Behandlung der VII. Stufe in Dur und Moll",
        key=key,
        items=items,
        seed=seed,
    )


# verified seam templates per (direction, mode): (old-key items, new-key items)
_MODULATION_TEMPLATES = {
    ("up", False): [
        ([1, 6], [5, 1, 4, (1, "6/4"), 5, 1]),
        ([1, 3], [5, 1, 4, 5, 1]),
        ([1, 5, 6], [5, 1, 4, (1, "6/4"), 5, 1]),
    ],
    ("up", True): [
        ([1, 3, 1], [5, 1, 4, 5, 1]),
    ],
    ("down", False): [
        ([1, 6], [(7, "6"), 1, 4, 5, 1]),
        ([1, 4], [(7, "6"), 1, 4, (1, "6/4"), 5, 1]),
    ],
    ("down", True): [
        ([1, 6], [5, 1, 4, 5, 1]),
    ],
    ("relative", False): [
        ([1, 6], [5, 1, 4, 5, 1]),
        ([1, 2, 6], [5, 1, 4, 5, 1]),
    ],
    ("relative", True): [
        ([1, 3], [5, 1, 4, 5, 1]),
        ([1, 6, 3], [5, 1, 4, (1, "6/4"), 5, 1]),
    ],
}
_TARGET_OF = {
    "up": key_up_fifth,
    "down": key_down_fifth,
    "relative": relative_key,
}


def _modulation(direction: str, key: str, items: int, seed: int) -> Exercise:
    """Schoenberg's three-phase modulation (p. 186): neutral chords in the
    old key, the modulatory means (first foreign chord), cadence in the new
    key. The pivot chord carries both names."""
    from theoria.exercises.realize import item_label, realize_modulation

    rng = random.Random(seed)
    to_key = _TARGET_OF[direction](key)
    templates = _MODULATION_TEMPLATES[(direction, is_minor(key))]

    worksheet, answer = [], []
    number = 1
    plans_recorded, pivots_recorded = [], []
    for _ in range(items):
        old_items, new_items = rng.choice(templates)
        segments = [(key, old_items), (to_key, new_items)]
        chords = realize_modulation(segments)

        seam_degree, _ = old_items[-1] if isinstance(old_items[-1], tuple) else (old_items[-1], "")
        pivot = pivot_degree(seam_degree, key, to_key)
        labels = [item_label(item, key) for item in old_items]
        if pivot is not None:
            labels[-1] = f"{labels[-1]} = {degree_label(pivot, to_key)}"
        new_labels = [item_label(item, to_key) for item in new_items]
        new_labels[0] = f"{_key_name(to_key)}: {new_labels[0]}"
        labels += new_labels

        for i, (label, chord) in enumerate(zip(labels, chords)):
            pitches = list(chord.pitches())
            worksheet.append(_measure(number, label, pitches if i == 0 else None, key))
            answer.append(_measure(number, label, pitches, key))
            number += 1
        plans_recorded.append(
            {
                "old": [list(p) if isinstance(p, tuple) else p for p in old_items],
                "new": [list(p) if isinstance(p, tuple) else p for p in new_items],
            }
        )
        pivots_recorded.append(pivot)

    return Exercise(
        id=f"modulation-{direction}-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type=f"modulation-{direction}",
        title=f"Modulation from {_key_name(key)} to {_key_name(to_key)}",
        instructions=(
            "Realize each modulation in three phases: neutral chords that "
            "belong to both keys; the modulatory means — the first chord "
            "foreign to the old key; then a full cadence in the new key. "
            "The pivot chord is named in both keys."
        ),
        key=key,
        seed=seed,
        params={
            "items": items,
            "from_key": key,
            "to_key": to_key,
            "direction": direction,
            "plans": plans_recorded,
            "pivots": pivots_recorded,
        },
        sources=[
            SourceRef(pages="182-212", note="Modulation: das Saetzchen zerfaellt in drei Teile (p. 186)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def modulation_up(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    return _modulation("up", key, items, seed)


def modulation_down(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    return _modulation("down", key, items, seed)


def modulation_relative(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    return _modulation("relative", key, items, seed)


_SECDOM_TEMPLATES = {
    False: [  # major
        [1, ("V", 5), 5, 1],
        [1, ("V", 5, "7"), 5, 1],
        [1, ("V", 2), 2, 5, 1],
        [1, ("V", 4, "7"), 4, 5, 1],
        [1, 6, ("V", 2), 2, 5, 1],
    ],
    True: [  # minor
        [1, ("V", 4), 4, 5, 1],
        [1, ("V", 5), 5, 1],
        [1, ("V", 5, "7"), 5, 1],
    ],
}


def secondary_dominants(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Borrowed dominants before diatonic degrees: V/x stands where x could
    stand and resolves to it; the artificial leading tone rises."""
    return _template_exercise(
        exercise_type="secondary-dominants",
        title=f"Secondary dominants in {_key_name(key)}",
        instructions=(
            "Realize each phrase. A secondary dominant stands wherever its "
            "target degree could stand, and resolves to it: the chromatic "
            "tone is an artificial leading tone and rises by semitone; a "
            "seventh falls as always. Use them sparingly — three or four in "
            "a phrase of ten to fifteen chords."
        ),
        templates=_SECDOM_TEMPLATES[is_minor(key)],
        pages="213-232",
        note="Nebendominanten: koennen ueberall stehen, wo die leitereigene Stufe stehen kann (p. 232)",
        key=key,
        items=items,
        seed=seed,
    )


def diminished_seventh(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """The fully diminished vii°7 — the vagrant: it enters without
    preparation, and its seventh falls by step into the tonic."""
    return _template_exercise(
        exercise_type="diminished-seventh",
        title=f"The diminished seventh in {_key_name(key)}",
        instructions=(
            "Realize each phrase. The diminished seventh chord needs no "
            "preparation — it is at home nowhere and welcome everywhere — "
            "but its duties on leaving remain: the seventh falls by step, "
            "the leading tone rises, and no tone is doubled."
        ),
        templates=[
            [1, 4, (7, "7"), 1, 4, 5, 1],
            [1, (7, "7"), 1, 4, 5, 1],
            [1, 6, (7, "7"), 1, 5, 1],
        ],
        pages="234-245",
        note="Der verminderte Septakkord: ein Kosmopolit (p. ~240); Richtlinien p. 245",
        key=key,
        items=items,
        seed=seed,
    )


# verified seam templates for the far circles: (steps, old items, new items)
_FAR_TEMPLATES = {
    3: [
        ([1, 6], [(5, "7"), 1, 4, 5, 1]),
        ([1, 2], [(7, "7"), 1, 4, 5, 1]),
    ],
    4: [
        ([1, 3], [(5, "7"), 1, 4, 5, 1]),
    ],
    -3: [
        ([1, 2], [(5, "7"), 1, 4, 5, 1]),
    ],
    -4: [
        ([1], [(5, "7"), 1, 4, 5, 1]),
        ([1, 4, 1], [(5, "7"), 1, 4, 5, 1]),
    ],
}


def modulation_far(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Modulations to the third and fourth circles, up and down: one strong
    foreign chord — a dominant seventh or diminished seventh of the goal
    key — makes the far key near. Major starting keys."""
    from theoria.exercises.realize import item_label, realize_modulation

    if is_minor(key):
        raise ValueError("modulation-far starts from major keys")
    rng = random.Random(seed)
    worksheet, answer = [], []
    number = 1
    journeys = []
    for _ in range(items):
        steps = rng.choice(sorted(_FAR_TEMPLATES))
        to_key = circle_shift(key, steps)
        old_items, new_items = rng.choice(_FAR_TEMPLATES[steps])
        chords = realize_modulation([(key, old_items), (to_key, new_items)])
        labels = [item_label(item, key) for item in old_items]
        new_labels = [item_label(item, to_key) for item in new_items]
        new_labels[0] = f"{_key_name(to_key)}: {new_labels[0]}"
        labels += new_labels
        for i, (label, chord) in enumerate(zip(labels, chords)):
            pitches = list(chord.pitches())
            worksheet.append(_measure(number, label, pitches if i == 0 else None, key))
            answer.append(_measure(number, label, pitches, key))
            number += 1
        journeys.append(
            {
                "steps": steps,
                "to_key": to_key,
                "old": [list(p) if isinstance(p, tuple) else p for p in old_items],
                "new": [list(p) if isinstance(p, tuple) else p for p in new_items],
            }
        )
    return Exercise(
        id=f"modulation-far-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="modulation-far",
        title=f"Far modulations from {_key_name(key)}",
        instructions=(
            "Realize each modulation. For the third and fourth circles the "
            "means is a single strong foreign chord — the dominant seventh "
            "(or diminished seventh) of the goal key — followed by a full "
            "cadence there. The new accidentals arrive in the means and are "
            "confirmed by the cadence."
        ),
        key=key,
        seed=seed,
        params={"items": items, "journeys": journeys},
        sources=[
            SourceRef(pages="253-269", note="Fortsetzung der Modulation: 3. und 4. Quintenzirkel (p. 257: drei Teile wieder)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def minor_subdominant(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Chords borrowed from the parallel minor into major — the
    minor-subdominant relations. The borrowed flats keep their minor
    tendencies and fall."""
    if is_minor(key):
        raise ValueError("minor-subdominant borrows INTO a major key")
    return _template_exercise(
        exercise_type="minor-subdominant",
        title=f"The minor subdominant in {_key_name(key)}",
        instructions=(
            "Realize each phrase. The chords marked with lowered tones are "
            "borrowed from the parallel minor: the lowered sixth degree "
            "keeps its minor tendency and falls. IV followed by iv darkens "
            "the same function chromatically."
        ),
        templates=[
            [1, 4, ("b", 4), 5, 1],
            [1, ("b", 6), ("b", 4), 5, 1],
            [1, ("b", 6), (1, "6/4"), 5, 1],
            [1, ("b", 4), 5, 1],
        ],
        pages="270-287",
        note="Beziehungen zur Moll-Unterdominante",
        key=key,
        items=items,
        seed=seed,
    )


def neapolitan(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """The Neapolitan sixth: substitute for II in the cadence, leaning on
    I6/4 or V, its lowered second falling."""
    minor_mode = is_minor(key)
    templates = [
        [1, "N6", (1, "6/4"), 5, 1],
        [1, "N6", 5, 1],
    ]
    if not minor_mode:
        templates.append([1, ("b", 4), "N6", (1, "6/4"), 5, 1])
    return _template_exercise(
        exercise_type="neapolitan",
        title=f"The Neapolitan sixth in {_key_name(key)}",
        instructions=(
            "Realize each phrase. The Neapolitan sixth stands for II in the "
            "cadence: its bass tone is doubled, it leans on I6/4 or V, and "
            "the lowered second falls — to the tonic, or through the "
            "diminished third to the leading tone."
        ),
        templates=templates,
        pages="286-288",
        note="Der Neapolitanische Sextakkord: Stellvertreter der II. Stufe in der Kadenz",
        key=key,
        items=items,
        seed=seed,
    )


def augmented_sixth(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """The augmented sixth family: the interval stretches outward into the
    octave; the German passes through the six-four."""
    return _template_exercise(
        exercise_type="augmented-sixth",
        title=f"Augmented sixth chords in {_key_name(key)}",
        instructions=(
            "Realize each phrase. In every augmented sixth chord the bass "
            "(the lowered sixth degree) falls by semitone and the raised "
            "fourth rises by semitone — the interval stretches outward into "
            "the octave on the dominant. The 6/5 form passes through the "
            "six-four to avoid open fifths; the others may go straight to V."
        ),
        templates=[
            [1, "aug6", 5, 1],
            [1, "aug6/5", (1, "6/4"), 5, 1],
            [1, "aug4/3", 5, 1],
            [1, ("b", 6), "aug6/5", (1, "6/4"), 5, 1] if not is_minor(key) else [1, 6, "aug6/5", (1, "6/4"), 5, 1],
        ],
        pages="288-341",
        note="Uebermaessige 6/5-, 4/3-, 2- und Sextakkorde und einige andere Vagierende",
        key=key,
        items=items,
        seed=seed,
    )


def augmented_triad(key: str = "a", items: int = 2, seed: int = 1) -> Exercise:
    """The augmented triad at home on III of minor: its raised tone is the
    leading tone and rises, as the turning points demand."""
    if not is_minor(key):
        raise ValueError("The augmented triad's diatonic home is III of minor")
    return _template_exercise(
        exercise_type="augmented-triad",
        title=f"The augmented triad in {_key_name(key)}",
        instructions=(
            "Realize each phrase. The augmented triad on III carries the "
            "raised seventh degree as its fifth: that tone is a turning "
            "point and rises. Do not double it."
        ),
        templates=[
            [1, "III+", 6, 4, 5, 1],
            # VI cannot go straight to V in minor (parallel octaves or the
            # augmented second block every path): pass through iv6
            [1, "III+", 6, (4, "6"), 5, 1],
        ],
        pages="288-296",
        note="Der uebermaessige Dreiklang",
        key=key,
        items=items,
        seed=seed,
    )


# station journeys: total steps -> (old-key neutral prefix, station steps)
_STATION_JOURNEYS = {
    2: ([1, 6], 1),
    -2: ([1, 6], -1),
    5: ([1, 3], 4),
    -5: ([1], -4),
    6: ([1, 6], 3),
    -6: ([1, 2], -3),
}


def modulation_stations(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """The long journeys — 2nd, 5th and 6th circles — by division of the
    road: touch an intermediate key with its dominant seventh, then travel
    the remaining leg and cadence in the goal."""
    from theoria.exercises.realize import item_label, realize_modulation

    if is_minor(key):
        raise ValueError("modulation-stations starts from major keys")
    rng = random.Random(seed)
    worksheet, answer = [], []
    number = 1
    journeys = []
    for _ in range(items):
        steps = rng.choice(sorted(_STATION_JOURNEYS))
        prefix, station_steps = _STATION_JOURNEYS[steps]
        station = circle_shift(key, station_steps)
        to_key = circle_shift(key, steps)
        segments = [
            (key, prefix),
            (station, [(5, "7"), 1]),
            (to_key, [(5, "7"), 1, 4, 5, 1]),
        ]
        chords = realize_modulation(segments)
        labels = [item_label(item, key) for item in prefix]
        station_labels = [item_label(item, station) for item in [(5, "7"), 1]]
        station_labels[0] = f"{_key_name(station)}: {station_labels[0]}"
        goal_labels = [item_label(item, to_key) for item in [(5, "7"), 1, 4, 5, 1]]
        goal_labels[0] = f"{_key_name(to_key)}: {goal_labels[0]}"
        labels += station_labels + goal_labels
        for i, (label, chord) in enumerate(zip(labels, chords)):
            pitches = list(chord.pitches())
            worksheet.append(_measure(number, label, pitches if i == 0 else None, key))
            answer.append(_measure(number, label, pitches, key))
            number += 1
        journeys.append({"steps": steps, "station": station, "to_key": to_key})
    return Exercise(
        id=f"modulation-stations-{key.lower().replace('-', 'b')}-s{seed}-n{items}",
        type="modulation-stations",
        title=f"Long journeys from {_key_name(key)}, by way of stations",
        instructions=(
            "Realize each journey. Divide the road: reach an intermediate "
            "key with its dominant seventh and touch its tonic — a station, "
            "not a home — then take the second leg the same way and settle "
            "the goal key with a full cadence. Beyond the sixth circle count "
            "the other way around: seven sharps is five flats."
        ),
        key=key,
        seed=seed,
        params={"items": items, "journeys": journeys},
        sources=[
            SourceRef(pages="342-371", note="Modulation in den II., V. und VI. Quintenzirkel: Zerlegung des Weges, Zwischentonarten"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def _chorale_measures(
    melody: list[str],
    chords: list | None,
    labels: list[str],
    key: str,
) -> list[tuple[stream.Measure, stream.Measure]]:
    """Chorale rhythm: one harmony per half note, two to a measure, fermata
    on the close. chords=None writes the melody alone (the worksheet), on
    the treble staff over a resting bass staff."""
    measures = []
    for start in range(0, len(melody), 2):
        treble, bass = _measure_pair(start // 2 + 1, key)
        for j in range(start, min(start + 2, len(melody))):
            if chords is None:
                element = note.Note(melody[j], quarterLength=2.0)
                treble.append(element)
                bass.append(note.Rest(quarterLength=2.0))
                elements = [element]
            else:
                elements = _append_split(
                    treble, bass, list(chords[j].pitches()), 2.0
                )
            if j == len(melody) - 1:
                for element in elements:
                    element.expressions.append(expressions.Fermata())
            treble.insert((j - start) * 2.0, expressions.TextExpression(labels[j]))
        measures.append((treble, bass))
    return measures


def chorale(key: str = "C", items: int = 8, seed: int = 1) -> Exercise:
    """The book's first given-melody task (ch. XVI): a chorale-style melody,
    one harmony per half note, fermata on the close. The pupil examines the
    close first ('von hinten nach vorn'), then sets the lower voices. The
    answer is ONE model harmonization — the book wants each melody set two
    or three different ways."""
    from theoria.exercises.realize import harmonize_melody

    rng = random.Random(seed)
    melody = model = None
    for _ in range(80):
        plan = _saetzchen_plan(rng, items)
        try:
            source = realize_phrase(plan, key)
            candidate = [c.pitches()[3] for c in source]
            if len(set(candidate)) < 4:
                continue  # too static to pass for a chorale line
            chords = harmonize_melody(candidate, key)
        except ValueError:
            continue
        progression = Progression(key=key, chords=tuple(chords))
        errors = [
            v for v in check_progression(progression) if v.severity == Severity.ERROR
        ]
        if errors:
            continue
        melody, model = candidate, chords
        break
    if melody is None:
        raise RuntimeError(f"No harmonizable chorale melody found (seed {seed})")
    hidden = ["?"] * (len(melody) - 1) + [model[-1].roman]
    return Exercise(
        id=f"chorale-{key.lower()}-s{seed}-n{items}",
        type="chorale",
        title=f"Harmonize a chorale melody in {_key_name(key)}",
        instructions=(
            "The melody is given; write the three lower voices, one harmony "
            "per half note. Work out the close first, then from back to "
            "front. Guidelines: close on I; a melody tone is more often root "
            "or fifth than third; let no degree repeat itself needlessly; "
            "the answer is one model solution — yours may differ."
        ),
        key=key,
        seed=seed,
        params={
            "items": items,
            "melody": melody,
            "model_degrees": [c.roman for c in model],
        },
        sources=[
            SourceRef(pages="372-395", note="Choral-Harmonisierung"),
        ],
        worksheet_musicxml=_score(_chorale_measures(melody, None, hidden, key)),
        answer_musicxml=_score(
            _chorale_measures(melody, model, [c.roman for c in model], key)
        ),
    )


# every plan approaches V7 through a chord containing its seventh (IV or ii),
# so the suspension is prepared twice over: once as the V7's seventh, once
# as a consonance before that
_SUSPENSION_PLANS = [
    [1, 4, (5, "7"), 1],
    [1, 2, (5, "7"), 1],
    [1, 6, 4, (5, "7"), 1],
    [1, 4, 2, (5, "7"), 1],
    [1, 3, 4, (5, "7"), 1],
]


def suspension(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Work a prepared 4–3 suspension into the close: the V7's seventh,
    already in the right voice, is held over the tonic for half the measure
    and then resolves down. The book refuses the decorate-a-skeleton drill —
    this is the correction it allows: inventing the delay WITH the harmony."""
    from theoria.exercises.realize import item_label

    rng = random.Random(seed)
    chosen = []
    for _ in range(60):
        if len(chosen) == items:
            break
        plan = rng.choice(_SUSPENSION_PLANS)
        try:
            chords = realize_phrase(plan, key)
        except ValueError:
            continue
        seventh, tonic = chords[-2], chords[-1]
        voice = next(
            i
            for i in range(1, 4)
            if semitones_between(tonic.pitches()[i], seventh.pitches()[i]) in (1, 2)
        )
        held = seventh.pitches()[voice]
        resolution = tonic.pitches()[voice]
        suspended = list(tonic.pitches())
        suspended[voice] = held
        # the law: the resolution tone must not sound against the suspension
        if any(
            p[:-1] == resolution[:-1] for i, p in enumerate(suspended) if i != voice
        ):
            continue
        chosen.append((plan, chords, tuple(suspended)))
    if len(chosen) < items:
        raise RuntimeError(f"No suspension-ready plans found (seed {seed})")
    worksheet, answer, number = [], [], 1
    for plan, chords, suspended in chosen:
        for i, (item, chord) in enumerate(zip(plan, chords)):
            label = item_label(item, key)
            pitches = list(chord.pitches())
            last = i == len(plan) - 1
            if last:
                treble, bass = _measure_pair(number, key)
                treble.insert(0, expressions.TextExpression(f"{label} 4—3"))
                _append_split(treble, bass, list(suspended), 2.0)
                _append_split(treble, bass, pitches, 2.0)
                answer.append((treble, bass))
                worksheet.append(_measure(number, f"{label} 4—3", None, key))
            else:
                worksheet.append(
                    _measure(number, label, pitches if i == 0 else None, key)
                )
                answer.append(_measure(number, label, pitches, key))
            number += 1
    return Exercise(
        id=f"suspension-{key.lower()}-s{seed}-n{items}",
        type="suspension",
        title=f"A suspension at the close in {_key_name(key)}",
        instructions=(
            "Realize each phrase; at the close, hold the V7's seventh over "
            "the tonic for half the measure, then resolve it down by step "
            "(4—3). The suspension is prepared (same voice in V7), and the "
            "resolution tone must not sound in another voice against it. "
            "The aim is to invent the delay with the harmony, not to "
            "decorate a finished phrase."
        ),
        key=key,
        seed=seed,
        params={
            "items": items,
            "plans": [
                [list(p) if isinstance(p, tuple) else p for p in plan]
                for plan, _, _ in chosen
            ],
        },
        sources=[
            SourceRef(pages="424-429", note="Vorhalt, Doppelvorhalt usw."),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# V9 -> I in four voices, fifth omitted (the book: really five to six voices;
# with the fifth kept, fifth and ninth fall in parallel fifths — "Achtung,
# Quinten!"). Prototypes in C / a, transposed with spelling preserved.
_NINTH_PROTOTYPES = {
    "major": {
        "V9": (("G2", "B3", "F4", "A4"), ("C3", "C4", "E4", "G4")),
        "Vb9": (("G2", "B3", "F4", "A-4"), ("C3", "C4", "E4", "G4")),
    },
    "minor": {
        "V9": (("E2", "G#3", "D4", "F4"), ("A2", "A3", "C4", "E4")),
    },
}


def dominant_ninth(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """The stepchild of the system: spell the dominant ninth and resolve it
    like a seventh chord — dissonances fall, root leaps a fourth up."""
    from music21 import interval as m21_interval
    from music21 import pitch as m21_pitch

    minor = is_minor(key)
    prototypes = _NINTH_PROTOTYPES["minor" if minor else "major"]
    rng = random.Random(seed)
    forms = [sorted(prototypes)[i % len(prototypes)] for i in range(items)]
    rng.shuffle(forms)
    tonic_letter = key[0].upper() + key[1:]
    octave = 2 if tonic_letter[0] in ("A", "B") else 3
    anchor = "A2" if minor else "C3"
    shift = m21_interval.Interval(
        m21_pitch.Pitch(anchor), m21_pitch.Pitch(f"{tonic_letter}{octave}")
    )

    def transposed(pitches):
        return [m21_pitch.Pitch(p).transpose(shift).nameWithOctave for p in pitches]

    tonic_label = degree_label(1, key)
    worksheet, answer, number = [], [], 1
    for form in forms:
        ninth, tonic = prototypes[form]
        label = form.replace("b9", "♭9")
        for text, pitches in ((label, ninth), (tonic_label, tonic)):
            worksheet.append(_measure(number, text, None, key))
            answer.append(_measure(number, text, transposed(pitches), key))
            number += 1
    return Exercise(
        id=f"dominant-ninth-{key.lower()}-s{seed}-n{items}",
        type="dominant-ninth",
        title=f"The dominant ninth in {_key_name(key)}",
        instructions=(
            "Spell the dominant ninth (fifth omitted in four voices) and "
            "resolve it like a seventh chord: the ninth and seventh fall by "
            "step, the third rises, the root leaps a fourth up. With the "
            "fifth kept, fifth and ninth would fall in parallel fifths — "
            "watch the fifths."
        ),
        key=key,
        seed=seed,
        params={"items": items, "forms": forms},
        sources=[
            SourceRef(pages="439-443", note="Einiges über Nonen-Akkorde"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def _transposed_prototype(pitches, anchor: str, key: str) -> list[str]:
    """Transpose a prototype voicing from its anchor tonic to the key's
    tonic, spelling preserved (A2/C3 anchors keep basses in range)."""
    from music21 import interval as m21_interval
    from music21 import pitch as m21_pitch

    tonic_letter = key[0].upper() + key[1:]
    octave = 2 if tonic_letter[0] in ("A", "B") else 3
    shift = m21_interval.Interval(
        m21_pitch.Pitch(anchor), m21_pitch.Pitch(f"{tonic_letter}{octave}")
    )
    return [m21_pitch.Pitch(p).transpose(shift).nameWithOctave for p in pitches]


# ex. 287: the altered tone continues in the direction of its alteration —
# the raised fifth up into the third (doubling it), the lowered fifth down.
_ALTERED_PROTOTYPES = {
    "major": {
        "V7#5": (("G2", "B3", "F4", "D#5"), ("C3", "C4", "E4", "E5")),
        "V7b5": (("G2", "B3", "F4", "D-5"), ("C3", "C4", "E4", "C5")),
    },
    "minor": {
        "V7b5": (("E2", "G#3", "D4", "B-4"), ("A2", "A3", "C4", "A4")),
    },
}


def altered_dominant(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """Alterations of the dominant seventh (ch. XIX §1): raise or lower the
    fifth; the altered tone is an artificial leading tone and continues in
    its direction."""
    minor = is_minor(key)
    prototypes = _ALTERED_PROTOTYPES["minor" if minor else "major"]
    rng = random.Random(seed)
    forms = [sorted(prototypes)[i % len(prototypes)] for i in range(items)]
    rng.shuffle(forms)
    anchor = "A2" if minor else "C3"
    tonic_label = degree_label(1, key)
    worksheet, answer, number = [], [], 1
    for form in forms:
        altered, tonic = prototypes[form]
        label = form.replace("#5", "♯5").replace("b5", "♭5")
        for text, pitches in ((label, altered), (tonic_label, tonic)):
            worksheet.append(_measure(number, text, None, key))
            answer.append(
                _measure(number, text, _transposed_prototype(pitches, anchor, key), key)
            )
            number += 1
    return Exercise(
        id=f"altered-dominant-{key.lower()}-s{seed}-n{items}",
        type="altered-dominant",
        title=f"Altered dominants in {_key_name(key)}",
        instructions=(
            "Spell the altered dominant seventh and resolve it: the raised "
            "fifth rises by semitone (into a doubled third), the lowered "
            "fifth falls by semitone; the seventh falls, the third rises, "
            "the root leaps a fourth up. An altered tone is an artificial "
            "leading tone — it continues in the direction of its alteration."
        ),
        key=key,
        seed=seed,
        params={"items": items, "forms": forms},
        sources=[
            SourceRef(pages="445-455", note="Alterierungen an Dreiklaengen, 7-Akkorden und 9-Akkorden (ex. 287)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


_TURNING_TAILS = [
    [1, 4, 5, 1],
    [1, 2, 5, 1],
    [(1, "6"), 4, 5, 1],
]


def turning_chord(key: str = "C", items: int = 1, seed: int = 1) -> Exercise:
    """The drill of ex. 310/311: one start, continued different ways. The
    V7 either resolves home — or is caught as the German sixth of the key
    a semitone below, and the phrase turns."""
    from music21 import pitch as m21_pitch

    from theoria.exercises.realize import item_label, realize_modulation

    if is_minor(key):
        raise ValueError("turning-chord starts from a major key")
    target_pitch = m21_pitch.Pitch(key[0].upper() + key[1:]).transpose("-m2")
    target = target_pitch.name.replace("b", "-").lower()
    rng = random.Random(seed)
    worksheet, answer, number = [], [], 1
    plans_a = []
    for _ in range(items):
        tail = rng.choice(_TURNING_TAILS)
        # the seventh enters prepared through IV; at the seam the same
        # sonority enters free (the German is exempt there)
        plan_a = [1, 4, (5, "7")] + tail
        chords_a = realize_phrase(plan_a, key)
        plans_a.append(plan_a)
        chords_b = realize_modulation(
            [(key, [1, 4]), (target, ["aug6/5", (1, "6/4"), 5, 1])]
        )
        labels_b = (
            [item_label(1, key), item_label(4, key),
             f"= {item_label('aug6/5', target)}"]
            + [item_label(item, target) for item in [(1, "6/4"), 5, 1]]
        )
        for i, (item, chord) in enumerate(zip(plan_a, chords_a)):
            label = item_label(item, key)
            pitches = list(chord.pitches())
            worksheet.append(_measure(number, label, pitches if i < 3 else None, key))
            answer.append(_measure(number, label, pitches, key))
            number += 1
        for i, (label, chord) in enumerate(zip(labels_b, chords_b)):
            pitches = list(chord.pitches())
            worksheet.append(_measure(number, label, pitches if i < 3 else None, key))
            answer.append(_measure(number, label, pitches, key))
            number += 1
    return Exercise(
        id=f"turning-chord-{key.lower()}-s{seed}-n{items}",
        type="turning-chord",
        title=f"The turning chord: one start, two roads (from {_key_name(key)})",
        instructions=(
            "Both phrases begin identically: I and its dominant seventh. "
            "Continue the first at home. In the second, the same sound is "
            "caught as the German sixth of the key a semitone below — the "
            "bass falls by semitone through the six-four onto the new "
            "dominant. Try the turning power of the chord, as the book asks."
        ),
        key=key,
        seed=seed,
        params={
            "items": items,
            "target": target,
            "plans": [
                [list(p) if isinstance(p, tuple) else p for p in plan]
                for plan in plans_a
            ],
        },
        sources=[
            SourceRef(pages="469-477", note="Noch einige Modulationsschemata (ex. 310, 311)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


# the whole-tone chord over the dominant root (all six tones) resolving
# strictly — chromatic steps or held tones (ex. 326/327): bass down a
# fifth, lowered tones fall, raised tones rise, the ninth steps down.
# Toward the minor tonic the raised fifth simply holds: D# is Eb.
_WT_PROTOTYPES = {
    "major": {
        "to I": (("G3", "C#4", "F4", "B4", "D#5", "A5"),
                 ("C3", "C4", "E4", "C5", "E5", "G5")),
        "to i": (("G3", "C#4", "F4", "B4", "D#5", "A5"),
                 ("C3", "C4", "E-4", "C5", "E-5", "G5")),
    },
    "minor": {
        "to i": (("G3", "C#4", "F4", "B4", "D#5", "A5"),
                 ("C3", "C4", "E-4", "C5", "E-5", "G5")),
    },
}


def whole_tone_dominant(key: str = "C", items: int = 2, seed: int = 1) -> Exercise:
    """The whole-tone chord as a dominant (ch. XX): every tone of the scale
    over the dominant root, resolving with strict dissonance treatment."""
    minor = is_minor(key)
    prototypes = _WT_PROTOTYPES["minor" if minor else "major"]
    rng = random.Random(seed)
    forms = [sorted(prototypes)[i % len(prototypes)] for i in range(items)]
    rng.shuffle(forms)
    anchor = "C3"  # both prototypes are C-rooted, whatever the mode
    tonic_label = degree_label(1, key)
    worksheet, answer, number = [], [], 1
    for form in forms:
        wt, tonic = prototypes[form]
        for text, pitches in (("V(wt)", wt), (tonic_label, tonic)):
            worksheet.append(_measure(number, text, None, key))
            answer.append(
                _measure(number, text, _transposed_prototype(pitches, anchor, key), key)
            )
            number += 1
    return Exercise(
        id=f"whole-tone-dominant-{key.lower()}-s{seed}-n{items}",
        type="whole-tone-dominant",
        title=f"The whole-tone dominant in {_key_name(key)}",
        instructions=(
            "Spell the whole-tone chord over the dominant root — all six "
            "tones of the scale — and resolve it strictly: the bass falls a "
            "fifth, lowered tones fall by semitone, raised tones rise, the "
            "ninth steps down; toward the minor tonic the raised fifth "
            "simply holds as the minor third."
        ),
        key=key,
        seed=seed,
        params={"items": items, "forms": forms},
        sources=[
            SourceRef(pages="497-499", note="Die Ganztonskala (ex. 326, 327)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


def quartal_spelling(key: str = "C", items: int = 6, seed: int = 1) -> Exercise:
    """Spell quartal chords (ch. XXI): perfect fourths stacked on a given
    tone — three to six of them; eleven fourths would reach all twelve."""
    from music21 import pitch as m21_pitch

    rng = random.Random(seed)
    scale = m21_key.Key(key).pitches[:7]
    picks = [(rng.randrange(7), 3 + i % 4) for i in range(items)]
    worksheet, answer = [], []
    for number, (degree_index, size) in enumerate(picks, start=1):
        root = m21_pitch.Pitch(f"{scale[degree_index].name}3")
        stack = [root]
        for _ in range(size - 1):
            stack.append(stack[-1].transpose("P4"))
        label = f"4ths ×{size} on {root.name.replace('-', '♭').replace('#', '♯')}"
        worksheet.append(_measure(number, label, None, key))
        answer.append(
            _measure(number, label, [p.nameWithOctave for p in stack], key)
        )
    return Exercise(
        id=f"quartal-spelling-{key.lower()}-s{seed}-n{items}",
        type="quartal-spelling",
        title=f"Quartal chords from {_key_name(key)}",
        instructions=(
            "Stack perfect fourths on the given tone — three to six of "
            "them, spelled exactly, fourth over fourth. Stack eleven and "
            "all twelve tones would sound."
        ),
        key=key,
        seed=seed,
        params={"items": items, "picks": [[d, s] for d, s in picks]},
        sources=[
            SourceRef(pages="506-509", note="Quarten-Akkorde (ex. 332-338)"),
        ],
        worksheet_musicxml=_score(worksheet),
        answer_musicxml=_score(answer),
    )


GENERATORS = {
    "triad-spelling": triad_spelling,
    "chord-connection": chord_connection,
    "saetzchen": saetzchen,
    "overtone-spelling": overtone_spelling,
    "fifth-kinship": fifth_kinship,
    "vii-resolution": vii_resolution,
    "sixth-chords": sixth_chords,
    "cadential-six-four": cadential_six_four,
    "seventh-resolution": seventh_resolution,
    "seventh-inversions": seventh_inversions,
    "seventh-chains": seventh_chains,
    "minor-scale-forms": minor_scale_forms,
    "no-band-connection": no_band_connection,
    "plan-design": plan_design,
    "cadences": cadences,
    "freer-vii": freer_vii,
    "modulation-up": modulation_up,
    "modulation-down": modulation_down,
    "modulation-relative": modulation_relative,
    "secondary-dominants": secondary_dominants,
    "diminished-seventh": diminished_seventh,
    "modulation-far": modulation_far,
    "minor-subdominant": minor_subdominant,
    "neapolitan": neapolitan,
    "augmented-sixth": augmented_sixth,
    "augmented-triad": augmented_triad,
    "modulation-stations": modulation_stations,
    "chorale": chorale,
    "suspension": suspension,
    "dominant-ninth": dominant_ninth,
    "altered-dominant": altered_dominant,
    "turning-chord": turning_chord,
    "whole-tone-dominant": whole_tone_dominant,
    "quartal-spelling": quartal_spelling,
}
