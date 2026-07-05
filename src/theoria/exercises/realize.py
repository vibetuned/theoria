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

from theoria.core import FourPartChord
from theoria.core.pitches import pitch_class, semitones_between
from theoria.rules.model import Severity
from theoria.rules.schoenberg import check_chord, check_connection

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


def _doubling_ok(pitches: dict[str, str], root: int, third: int, fifth: int) -> bool:
    counts = {root: 0, third: 0, fifth: 0}
    for pitch in pitches.values():
        klass = pitch_class(pitch)
        if klass not in counts:
            return False
        counts[klass] += 1
    return counts == {root: 2, third: 1, fifth: 1}


def realize_first_chord(degree: int, key: str) -> FourPartChord:
    """A root-position, root-doubled voicing near standard SATB centers."""
    centers = {"bass": "C3", "tenor": "E4", "alto": "G4", "soprano": "C5"}
    return _search(degree, key, near=centers, max_leap=9, previous=None)


def connect(previous: FourPartChord, degree: int, key: str) -> FourPartChord:
    """Connect to the triad on `degree`, shortest way, rule-validated."""
    near = dict(zip(("bass", "tenor", "alto", "soprano"), previous.pitches()))
    return _search(degree, key, near=near, max_leap=7, previous=previous)


def _search(
    degree: int,
    key: str,
    near: dict[str, str],
    max_leap: int,
    previous: FourPartChord | None,
) -> FourPartChord:
    (root, third, fifth), names = triad_tones(degree, key)
    chord_pcs = {root, third, fifth}
    options = {
        "bass": _candidates({root}, names, "bass", near["bass"], max_leap + 5),
        "tenor": _candidates(chord_pcs, names, "tenor", near["tenor"], max_leap),
        "alto": _candidates(chord_pcs, names, "alto", near["alto"], max_leap),
        "soprano": _candidates(chord_pcs, names, "soprano", near["soprano"], max_leap),
    }
    best: tuple[float, int] | None = None
    best_chord: FourPartChord | None = None
    for bass, tenor, alto, soprano in itertools.product(
        options["bass"], options["tenor"], options["alto"], options["soprano"]
    ):
        pitches = {"bass": bass, "tenor": tenor, "alto": alto, "soprano": soprano}
        if not _doubling_ok(pitches, root, third, fifth):
            continue
        candidate = FourPartChord(
            soprano=soprano,
            alto=alto,
            tenor=tenor,
            bass=bass,
            roman=DEGREE_LABELS[degree],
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
        score = (warnings, motion)
        if best is None or score < best:
            best, best_chord = score, candidate
    if best_chord is None:
        raise ValueError(f"No rule-abiding voicing found for degree {degree} in {key}")
    return best_chord
