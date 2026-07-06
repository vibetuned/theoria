"""Four-part realization following Schoenberg's beginner rules.

The pupil's first task (pp. 43–47): connect root-position triads with doubled
root, holding the harmonic band, each voice taking the shortest way. This
module produces such connections by searching the small candidate space and
validating with the same `theoria.rules` checkers used for exercise feedback —
answer keys are rule-abiding by construction, not by luck.
"""

from __future__ import annotations

import itertools

from theoria.core import FourPartChord, Progression
from theoria.core.harmony import (
    augmented_sixth_tones,
    augmented_triad_tones,
    borrowed_label,
    borrowed_tones,
    chord_tones,
    degree_label,
    neapolitan_tones,
    secondary_dominant_tones,
)
from theoria.core.pitches import pitch_class, semitones_between
from theoria.rules.model import Severity, Violation
from theoria.rules.schoenberg import (
    check_chord,
    check_connection,
    check_augmented_sixth,
    check_borrowed,
    check_dim5_treatment,
    check_neapolitan,
    check_secondary_dominants,
    check_seventh_treatment,
    check_six_four,
    check_wendepunkte,
)

# A plan item is a scale degree (root-position triad), (degree, inversion 0-2)
# for triads, or (degree, figure) with a figure string:
#   triads: "" / "6" / "6/4"     seventh chords: "7" / "6/5" / "4/3" / "2"
INVERSION_SUFFIX = {0: "", 1: "6", 2: "6/4"}
FIGURES = {
    "": (False, 0),
    "6": (False, 1),
    "6/4": (False, 2),
    "7": (True, 0),
    "6/5": (True, 1),
    "4/3": (True, 2),
    "2": (True, 3),
}

VOICE_RANGES = {
    "bass": ("E2", "C4"),
    "tenor": ("C3", "G4"),
    "alto": ("G3", "D5"),
    "soprano": ("C4", "G5"),
}


def triad_tones(degree: int, key: str) -> tuple[tuple[int, int, int], dict[int, str]]:
    """((root, third, fifth) pitch classes, pc → name). Kept as a thin wrapper
    over `theoria.core.harmony.chord_tones`."""
    return chord_tones(degree, key, seventh=False)


def _parse_borrowed(item):
    """('b', degree) or ('b', degree, figure) -> (degree, figure) or None."""
    if (
        isinstance(item, tuple)
        and len(item) >= 2
        and item[0] == "b"
        and isinstance(item[1], int)
    ):
        figure = item[2] if len(item) > 2 else ""
        return item[1], figure
    return None


def _parse_secondary(item):
    """('V', target) or ('V', target, '7') -> (target_degree, seventh) or None."""
    if (
        isinstance(item, tuple)
        and len(item) >= 2
        and item[0] == "V"
        and isinstance(item[1], int)
    ):
        return item[1], (len(item) > 2 and item[2] == "7")
    return None


AUG6_ITEMS = ("aug6", "aug6/5", "aug4/3")


def item_label(item, key: str) -> str:
    if item in AUG6_ITEMS:
        return item
    if item == "III+":
        return "III+"
    if item == "N6":
        return "♭II6"
    borrowed = _parse_borrowed(item)
    if borrowed is not None:
        degree, figure = borrowed
        return borrowed_label(degree, key) + figure
    secondary = _parse_secondary(item)
    if secondary is not None:
        target, seventh = secondary
        return f"V{'7' if seventh else ''}/{degree_label(target, key)}"
    degree, figure = _parse_item(item)
    label = degree_label(degree, key) + figure
    if FIGURES[figure][0]:
        pcs, _ = chord_tones(degree, key, seventh=True)
        label = _mark_seventh_quality(label, pcs)
    return label


def _mark_seventh_quality(label: str, pcs: tuple) -> str:
    """On a diminished triad, a minor seventh makes the chord
    half-diminished (ø); a diminished seventh stays fully diminished (°)."""
    if (pcs[3] - pcs[0]) % 12 == 10:
        return label.replace("°", "ø")
    return label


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


_CENTERS = {"bass": "C3", "tenor": "E4", "alto": "G4", "soprano": "C5"}


def _parse_item(item) -> tuple[int, str]:
    """Normalize a plan item to (degree, figure string)."""
    if isinstance(item, int):
        return (item, "")
    degree, second = item
    figure = INVERSION_SUFFIX[second] if isinstance(second, int) else second
    if figure not in FIGURES:
        raise ValueError(f"Unknown figure {figure!r}")
    return (degree, figure)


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
        if plan[-1] in AUG6_ITEMS or plan[-1] == "III+":
            raise ValueError("A phrase cannot end on a vagrant chord")
        if plan[-1] == "N6":
            raise ValueError("A phrase cannot end on the Neapolitan sixth")
        if _parse_secondary(plan[-1]) is not None:
            raise ValueError("A phrase cannot end on a secondary dominant")
        last_degree, last_figure = _parse_item(plan[-1])
        if last_degree == 7:
            raise ValueError("A phrase cannot end on VII: the dissonance would be unresolved")
        if last_figure == "6/4":
            raise ValueError("A phrase cannot end on a six-four: its bass must carry on")
        if FIGURES[last_figure][0]:
            raise ValueError("A phrase cannot end on a seventh chord: the seventh must fall")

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
_NEEDS_SUCCESSOR = (
    "SCH-DIM5-RES",
    "SCH-64-NEXT",
    "SCH-7-RES",
    "SCH-SECDOM-RES",
    "SCH-SECDOM-LT",
    "SCH-SECDOM-7",
    "SCH-NEAP-NEXT",
    "SCH-NEAP-B2",
    "SCH-AUG6-BASS",
    "SCH-AUG6-RAISED",
    "SCH-AUG6-NEXT",
)


def _partial_errors(chords: list[FourPartChord], key: str) -> list[Violation]:
    sub = Progression(key=key, chords=tuple(chords))
    last = len(chords) - 1
    checks = (
        check_dim5_treatment(sub)
        + check_six_four(sub)
        + check_seventh_treatment(sub)
        + check_wendepunkte(sub)
        + check_secondary_dominants(sub)
        + check_borrowed(sub)
        + check_neapolitan(sub)
        + check_augmented_sixth(sub)
    )
    return [
        v
        for v in checks
        if v.severity == Severity.ERROR
        and not (v.chord_index == last and v.rule_id in _NEEDS_SUCCESSOR)
    ]


def _count_profiles(degree: int, figure: str, pcs: tuple) -> list[dict[int, int]]:
    """Allowed tone-count profiles, in order of preference.

    Triads carry a doubling: root position doubles the root (VII°: the third,
    its root being the leading tone); sixth chords double root then fifth,
    never the bass tone (p. 66ff); the six-four doubles its bass (p. 92ff).
    Seventh chords are complete (all four tones); in root position the
    fifth may be omitted with the root doubled — the shape that makes chains
    of sevenths possible (pp. 113-115).
    """
    if len(pcs) == 4:
        root, third, fifth, seventh = pcs
        profiles = [{root: 1, third: 1, fifth: 1, seventh: 1}]
        if figure == "7" and degree != 7:  # vii°7 stays complete
            profiles.append({root: 2, third: 1, fifth: 0, seventh: 1})
        return profiles
    root, third, fifth = pcs
    if degree == 7:
        doubled_options = [third]
    elif figure == "6":
        doubled_options = [root, fifth]
    elif figure == "6/4":
        doubled_options = [fifth]
    else:
        # third-doubling as fallback: "es ist überflüssig, die Terz zu
        # verdoppeln; hier wird es aber notwendig" — needed e.g. for the
        # deceptive V-VI, where contrary motion + the rising leading tone
        # leave no root to double
        doubled_options = [root, third]
    return [
        {pc: (2 if pc == doubled else 1) for pc in (root, third, fifth)}
        for doubled in doubled_options
    ]


def _ranked_voicings(
    item,
    key: str,
    near: dict[str, str],
    max_leap: int,
    previous: FourPartChord | None,
    fixed_soprano: str | None = None,
) -> list[FourPartChord]:
    """All error-free voicings for one step, best first (fewest warnings, then
    tone-profile preference, then least motion). Raises if none exist."""
    if item in AUG6_ITEMS:
        pcs, names = augmented_sixth_tones(item, key)
        chord_pcs = set(pcs)
        bass_pc = pcs[0]
        # the Italian (three tones) doubles the tonic-degree tone; the
        # German and French are complete
        if len(pcs) == 3:
            profiles = [{pcs[0]: 1, pcs[1]: 2, pcs[2]: 1}]
        else:
            profiles = [{pc: 1 for pc in pcs}]
        return _score_voicings(
            item, key, near, max_leap, previous, pcs, names, chord_pcs, bass_pc, item, profiles
        )
    if item == "III+":
        pcs, names = augmented_triad_tones(key)
        chord_pcs = set(pcs)
        bass_pc = pcs[0]
        profiles = [{pcs[0]: 2, pcs[1]: 1, pcs[2]: 1}]
        return _score_voicings(
            item, key, near, max_leap, previous, pcs, names, chord_pcs, bass_pc, "III+", profiles
        )
    if item == "N6":
        pcs, names = neapolitan_tones(key)
        chord_pcs = set(pcs)
        bass_pc = pcs[1]  # first inversion: the third in the bass
        label = "♭II6"
        # the Neapolitan doubles its bass tone (the third)
        profiles = [{pcs[0]: 1, pcs[1]: 2, pcs[2]: 1}]
        return _score_voicings(
            item, key, near, max_leap, previous, pcs, names, chord_pcs, bass_pc, label, profiles
        )
    borrowed = _parse_borrowed(item)
    if borrowed is not None:
        b_degree, b_figure = borrowed
        b_seventh, b_bass_index = FIGURES[b_figure]
        pcs, names = borrowed_tones(b_degree, key, seventh=b_seventh)
        chord_pcs = set(pcs)
        bass_pc = pcs[b_bass_index]
        label = borrowed_label(b_degree, key) + b_figure
        profiles = _count_profiles(b_degree, b_figure, pcs)
        return _score_voicings(
            item, key, near, max_leap, previous, pcs, names, chord_pcs, bass_pc, label, profiles
        )
    secondary = _parse_secondary(item)
    if secondary is not None:
        target, has_seventh = secondary
        pcs, names = secondary_dominant_tones(target, key, seventh=has_seventh)
        chord_pcs = set(pcs)
        bass_pc = pcs[0]
        label = f"V{'7' if has_seventh else ''}/{degree_label(target, key)}"
        profiles = _count_profiles(5, "7" if has_seventh else "", pcs)
    else:
        degree, figure = _parse_item(item)
        seventh, bass_index = FIGURES[figure]
        pcs, names = chord_tones(degree, key, seventh=seventh)
        chord_pcs = set(pcs)
        bass_pc = pcs[bass_index]
        label = degree_label(degree, key) + figure
        if seventh:
            label = _mark_seventh_quality(label, pcs)
        profiles = _count_profiles(degree, figure, pcs)
    return _score_voicings(
        item, key, near, max_leap, previous, pcs, names, chord_pcs, bass_pc, label, profiles, fixed_soprano
    )


def _score_voicings(
    item, key, near, max_leap, previous, pcs, names, chord_pcs, bass_pc, label, profiles,
    fixed_soprano=None,
) -> list[FourPartChord]:
    options = {
        "bass": _candidates({bass_pc}, names, "bass", near["bass"], max_leap + 5),
        "tenor": _candidates(chord_pcs, names, "tenor", near["tenor"], max_leap),
        "alto": _candidates(chord_pcs, names, "alto", near["alto"], max_leap),
        "soprano": (
            [fixed_soprano]
            if fixed_soprano is not None
            else _candidates(chord_pcs, names, "soprano", near["soprano"], max_leap)
        ),
    }
    scored: list[tuple[tuple[int, int, int], FourPartChord]] = []
    for bass, tenor, alto, soprano in itertools.product(
        options["bass"], options["tenor"], options["alto"], options["soprano"]
    ):
        pitches = {"bass": bass, "tenor": tenor, "alto": alto, "soprano": soprano}
        heights = [semitones_between("C0", p) for p in (bass, tenor, alto, soprano)]
        if not all(a < b for a, b in zip(heights, heights[1:])):
            continue  # strictly ascending: no crossing, no voice unisons
        counts: dict[int, int] = {pc: 0 for pc in pcs}
        foreign_tone = False
        for pitch in pitches.values():
            klass = pitch_class(pitch)
            if klass not in counts:
                foreign_tone = True
                break
            counts[klass] += 1
        if foreign_tone:
            continue
        preference_rank = next(
            (rank for rank, profile in enumerate(profiles) if counts == profile),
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


def realize_modulation(
    segments: list[tuple[str, list]], beam: int = 8
) -> list[FourPartChord]:
    """Realize a plan that changes key: `segments` is a list of
    (key, plan items) — Schoenberg's scheme puts the neutral chords in the
    old key's segment, then the modulatory means and cadence in the new
    key's segment. Each chord is voiced and validated under its own
    segment's key; the seam connection is checked under the arriving key.
    """
    flat: list[tuple[str, object]] = [
        (key, item) for key, items in segments for item in items
    ]
    if not flat:
        return []
    seam_indices = {
        i for i in range(1, len(flat)) if flat[i][0] != flat[i - 1][0]
    }
    last_key, last_item = flat[-1]
    last_degree, last_figure = _parse_item(last_item)
    if last_degree == 7 or last_figure == "6/4" or FIGURES[last_figure][0]:
        raise ValueError("A modulation must end on a stable chord in the goal key")

    def segment_errors(chords: list[FourPartChord]) -> list[Violation]:
        """Validate every same-key run (with one chord of overlap into the
        previous run so cross-seam contexts are seen) under the run's key."""
        errors: list[Violation] = []
        start = 0
        while start < len(chords):
            run_key = flat[start][0]
            end = start
            while end + 1 < len(chords) and flat[end + 1][0] == run_key:
                end += 1
            window_start = max(0, start - 1)
            window = chords[window_start : end + 1]
            sub = Progression(key=run_key, chords=tuple(window))
            last_index = len(window) - 1
            is_global_tail = end == len(chords) - 1
            for violation in (
                check_dim5_treatment(sub)
                + check_six_four(sub)
                + check_seventh_treatment(sub)
                + check_wendepunkte(sub)
                + check_secondary_dominants(sub)
                + check_borrowed(sub)
                + check_neapolitan(sub)
                + check_augmented_sixth(sub)
            ):
                if violation.severity != Severity.ERROR:
                    continue
                if (
                    is_global_tail
                    and violation.chord_index == last_index
                    and violation.rule_id in _NEEDS_SUCCESSOR
                ):
                    continue
                if (
                    violation.rule_id == "SCH-7-PREP"
                    and window_start + violation.chord_index in seam_indices
                ):
                    # the modulatory means (first chord in the new key) may be
                    # a dominant seventh entering free (p. ~191ff: dominant,
                    # later dominant-seventh, diminished-seventh as means)
                    continue
                errors.append(violation)
            start = end + 1
        return errors

    def dfs(chords: list[FourPartChord], index: int) -> list[FourPartChord] | None:
        if index == len(flat):
            return chords
        key, item = flat[index]
        previous = chords[-1] if chords else None
        near = (
            dict(zip(("bass", "tenor", "alto", "soprano"), previous.pitches()))
            if previous
            else _CENTERS
        )
        try:
            candidates = _ranked_voicings(
                item, key, near, 7 if previous else 9, previous
            )
        except ValueError:
            return None
        for candidate in candidates[:beam]:
            extended = chords + [candidate]
            if segment_errors(extended):
                continue
            result = dfs(extended, index + 1)
            if result is not None:
                return result
        return None

    result = dfs([], 0)
    if result is None:
        raise ValueError(f"No rule-abiding realization for modulation {segments}")
    return result


def harmonize_melody(melody: list[str], key: str, beam: int = 6) -> list[FourPartChord]:
    """Harmonize a given soprano line — the chorale procedure (ch. XVI):
    for each melody tone the candidate degrees are those whose triad contains
    it (root or fifth in the melody preferred over the third, as in chorale
    melodies; VII left out); the last tone must close on the tonic. The
    lower voices are searched under the FIXED soprano with all the usual
    rules; the answer is one model harmonization."""
    pcs_of_melody = [pitch_class(p) for p in melody]

    def candidates(index: int) -> list[int]:
        pc = pcs_of_melody[index]
        found = []
        for degree in range(1, 7):  # "die VII. wird hier wohl entfallen"
            pcs, _names = chord_tones(degree, key)
            if pc in pcs:
                found.append((pcs.index(pc), degree))
        found.sort(key=lambda t: t[0] == 1)  # third-in-melody last
        degrees = [d for _, d in found]
        if index == len(melody) - 1:
            degrees = [d for d in degrees if d == 1]
        elif index == len(melody) - 2:
            # the close is worked out first, and authentic where possible
            degrees.sort(key=lambda d: {5: 0, 4: 1, 2: 2}.get(d, 3))
        elif index == 0:
            # the opening establishes the key
            degrees.sort(key=lambda d: d != 1)
        return degrees

    def dfs(chords: list[FourPartChord], index: int, prev_degree: int = 0):
        if index == len(melody):
            return chords
        previous = chords[-1] if chords else None
        near = (
            dict(zip(("bass", "tenor", "alto", "soprano"), previous.pitches()))
            if previous
            else dict(_CENTERS, soprano=melody[0])
        )
        ordered = candidates(index)
        # "keine Stufe wiederhole sich" (as far as possible): fresh degrees first
        ordered = [d for d in ordered if d != prev_degree] + [
            d for d in ordered if d == prev_degree
        ]
        for degree in ordered:
            try:
                voicings = _ranked_voicings(
                    degree, key, near, 7 if previous else 9, previous,
                    fixed_soprano=melody[index],
                )
            except ValueError:
                continue
            for candidate in voicings[:beam]:
                extended = chords + [candidate]
                if _partial_errors(extended, key):
                    continue
                result = dfs(extended, index + 1, degree)
                if result is not None:
                    return result
        return None

    result = dfs([], 0)
    if result is None:
        raise ValueError(f"No harmonization found for melody {melody} in {key}")
    return result
