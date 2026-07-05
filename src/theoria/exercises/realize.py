"""Four-part realization following Schoenberg's beginner rules.

The pupil's first task (pp. 43–47): connect root-position triads with doubled
root, holding the harmonic band, each voice taking the shortest way. This
module produces such connections by searching the small candidate space and
validating with the same `theoria.rules` checkers used for exercise feedback —
answer keys are rule-abiding by construction, not by luck.
"""

from __future__ import annotations

import itertools

from music21 import roman

from theoria.core import FourPartChord, Progression
from theoria.core.pitches import pitch_class, semitones_between
from theoria.rules.model import Severity, Violation
from theoria.rules.schoenberg import (
    check_chord,
    check_connection,
    check_dim5_treatment,
    check_six_four,
)

# a plan item is a scale degree (root position) or (degree, inversion)
PlanItem = "int | tuple[int, int]"
INVERSION_SUFFIX = {0: "", 1: "6", 2: "6/4"}

VOICE_RANGES = {
    "bass": ("E2", "C4"),
    "tenor": ("C3", "G4"),
    "alto": ("G3", "D5"),
    "soprano": ("C4", "G5"),
}

# music21 figures per degree in major (quality-correct); Schoenberg labels all
# degrees with plain uppercase Roman numerals.
MAJOR_FIGURES = {1: "I", 2: "ii", 3: "iii", 4: "IV", 5: "V", 6: "vi", 7: "viio"}
DEGREE_LABELS = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII"}


def triad_tones(degree: int, key: str) -> tuple[tuple[int, int, int], dict[int, str]]:
    """((root, third, fifth) pitch classes, pc → correctly spelled name) of a
    diatonic triad in a major key."""
    rn = roman.RomanNumeral(MAJOR_FIGURES[degree], key)
    tones = (rn.root(), rn.third, rn.fifth)
    return (
        (tones[0].pitchClass, tones[1].pitchClass, tones[2].pitchClass),
        {p.pitchClass: p.name for p in tones},
    )


def _candidates(
    pcs: set[int], names: dict[int, str], voice: str, near: str, max_leap: int
) -> list[str]:
    """Correctly spelled pitches of the given pitch classes inside the voice
    range and within `max_leap` semitones of `near`."""
    low, high = VOICE_RANGES[voice]
    result = []
    for octave in range(2, 6):
        for klass in pcs:
            candidate = f"{names[klass]}{octave}"
            if semitones_between(low, candidate) < 0:
                continue
            if semitones_between(candidate, high) < 0:
                continue
            if abs(semitones_between(near, candidate)) > max_leap:
                continue
            result.append(candidate)
    return result


def _doubling_ok(
    pitches: dict[str, str], root: int, third: int, fifth: int, doubled: int
) -> bool:
    counts = {root: 0, third: 0, fifth: 0}
    for pitch in pitches.values():
        klass = pitch_class(pitch)
        if klass not in counts:
            return False
        counts[klass] += 1
    expected = {pc: (2 if pc == doubled else 1) for pc in (root, third, fifth)}
    return counts == expected


_CENTERS = {"bass": "C3", "tenor": "E4", "alto": "G4", "soprano": "C5"}


def _parse_item(item) -> tuple[int, int]:
    return (item, 0) if isinstance(item, int) else (item[0], item[1])


def realize_first_chord(degree: int, key: str) -> FourPartChord:
    """A root-position voicing near standard SATB centers."""
    return _ranked_voicings(degree, key, near=_CENTERS, max_leap=9, previous=None)[0]


def connect(previous: FourPartChord, degree: int, key: str) -> FourPartChord:
    """Connect to the triad on `degree`, shortest way, rule-validated.
    Greedy (no lookahead) — use `realize_phrase` for plans containing VII
    or inversions."""
    near = dict(zip(("bass", "tenor", "alto", "soprano"), previous.pitches()))
    return _ranked_voicings(degree, key, near=near, max_leap=7, previous=previous)[0]


def realize_phrase(plan: list, key: str, beam: int = 8) -> list[FourPartChord]:
    """Realize a whole plan (degrees or (degree, inversion) items) with
    backtracking.

    Greedy chord-by-chord connection cannot handle chord contexts: the voicing
    chosen for the chord *before* VII (or before a six-four) decides whether
    the dissonance can be treated correctly at all. Each step tries its best
    `beam` voicings and backtracks when a completed context violates the
    dim-5 or six-four rules.
    """
    if plan:
        last_degree, last_inversion = _parse_item(plan[-1])
        if last_degree == 7:
            raise ValueError("A phrase cannot end on VII: the dissonance would be unresolved")
        if last_inversion == 2:
            raise ValueError("A phrase cannot end on a six-four: its bass must carry on")

    def dfs(chords: list[FourPartChord], index: int) -> list[FourPartChord] | None:
        if index == len(plan):
            return chords
        previous = chords[-1] if chords else None
        near = (
            dict(zip(("bass", "tenor", "alto", "soprano"), previous.pitches()))
            if previous
            else _CENTERS
        )
        try:
            candidates = _ranked_voicings(
                plan[index], key, near, 7 if previous else 9, previous
            )
        except ValueError:
            return None
        for candidate in candidates[:beam]:
            extended = chords + [candidate]
            if _partial_errors(extended, key):
                continue
            result = dfs(extended, index + 1)
            if result is not None:
                return result
        return None

    result = dfs([], 0)
    if result is None:
        raise ValueError(f"No rule-abiding realization for plan {plan} in {key}")
    return result


# violations at the last chord that only exist because its successor has not
# been chosen yet — exempt during the incremental search
_NEEDS_SUCCESSOR = ("SCH-DIM5-RES", "SCH-64-NEXT")


def _partial_errors(chords: list[FourPartChord], key: str) -> list[Violation]:
    sub = Progression(key=key, chords=tuple(chords))
    last = len(chords) - 1
    return [
        v
        for v in check_dim5_treatment(sub) + check_six_four(sub)
        if v.severity == Severity.ERROR
        and not (v.chord_index == last and v.rule_id in _NEEDS_SUCCESSOR)
    ]


def _doubling_preferences(degree: int, inversion: int, root: int, third: int, fifth: int) -> list[int]:
    """Which tone to double, in order of preference.

    Root position: the root (VII°: the third — its root is the leading tone).
    Sixth chord: root, then fifth — not the bass tone (the third), which
    Schoenberg calls superfluous to double (p. 66ff).
    Six-four: the bass tone (the fifth), per the convention (p. 92ff).
    """
    if degree == 7:
        return [third]
    if inversion == 1:
        return [root, fifth]
    if inversion == 2:
        return [fifth]
    return [root]


def _ranked_voicings(
    item,
    key: str,
    near: dict[str, str],
    max_leap: int,
    previous: FourPartChord | None,
) -> list[FourPartChord]:
    """All error-free voicings for one step, best first (doubling preference,
    then fewest warnings, then least motion). Raises if none exist."""
    degree, inversion = _parse_item(item)
    (root, third, fifth), names = triad_tones(degree, key)
    chord_pcs = {root, third, fifth}
    bass_pc = (root, third, fifth)[inversion]
    label = DEGREE_LABELS[degree] + INVERSION_SUFFIX[inversion]
    preferences = _doubling_preferences(degree, inversion, root, third, fifth)
    options = {
        "bass": _candidates({bass_pc}, names, "bass", near["bass"], max_leap + 5),
        "tenor": _candidates(chord_pcs, names, "tenor", near["tenor"], max_leap),
        "alto": _candidates(chord_pcs, names, "alto", near["alto"], max_leap),
        "soprano": _candidates(chord_pcs, names, "soprano", near["soprano"], max_leap),
    }
    scored: list[tuple[tuple[int, int, int], FourPartChord]] = []
    for bass, tenor, alto, soprano in itertools.product(
        options["bass"], options["tenor"], options["alto"], options["soprano"]
    ):
        pitches = {"bass": bass, "tenor": tenor, "alto": alto, "soprano": soprano}
        heights = [semitones_between("C0", p) for p in (bass, tenor, alto, soprano)]
        if not all(a < b for a, b in zip(heights, heights[1:])):
            continue  # strictly ascending: no crossing, no voice unisons
        preference_rank = next(
            (
                rank
                for rank, doubled in enumerate(preferences)
                if _doubling_ok(pitches, root, third, fifth, doubled)
            ),
            None,
        )
        if preference_rank is None:
            continue
        candidate = FourPartChord(
            soprano=soprano,
            alto=alto,
            tenor=tenor,
            bass=bass,
            roman=label,
        )
        violations = check_chord(candidate, key)
        if previous is not None:
            violations += check_connection(previous, candidate, key)
        if any(v.severity == Severity.ERROR for v in violations):
            continue
        warnings = sum(1 for v in violations if v.severity == Severity.WARNING)
        motion = sum(
            abs(semitones_between(near[voice], pitches[voice])) for voice in pitches
        )
        # smoothness outranks doubling choice: root- vs fifth-doubling are both
        # legitimate, a leap warning is not worth "winning" the preference
        scored.append(((warnings, preference_rank, motion), candidate))
    if not scored:
        raise ValueError(f"No rule-abiding voicing found for {label} in {key}")
    scored.sort(key=lambda entry: entry[0])
    return [chord for _, chord in scored]
