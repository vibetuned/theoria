"""Schoenberg's beginner rules from the Harmonielehre, as checkable functions.

Every rule carries a citation to the 1922 German 3rd edition. His doctrine
differs from generic textbooks — notably: hidden fifths are always permitted
(p. 87), and hidden octaves are acceptable outside a few outer-voice cases,
so those produce warnings, not errors.
"""

from __future__ import annotations

import re

from music21 import note as m21_note
from music21 import voiceLeading

from theoria.core import FourPartChord, Progression
from theoria.core.harmony import chord_tones, is_minor, secondary_dominant_tones
from theoria.core.pitches import pitch_class, semitones_between
from theoria.rules.model import Citation, Rule, Severity, Violation

VOICES = ("bass", "tenor", "alto", "soprano")

RULES: dict[str, Rule] = {
    rule.rule_id: rule
    for rule in (
        Rule(
            rule_id="SCH-PAR-5",
            title="Open parallel fifths",
            severity=Severity.ERROR,
            citation=Citation(
                pages="87",
                note="Offene Quintenparallelen gänzlich zu vermeiden, solange der "
                "Schüler von der Lehre geführt wird.",
            ),
        ),
        Rule(
            rule_id="SCH-PAR-8",
            title="Open parallel octaves or unisons",
            severity=Severity.ERROR,
            citation=Citation(pages="87"),
        ),
        Rule(
            rule_id="SCH-HID-8-OUTER",
            title="Hidden octaves between outer voices",
            severity=Severity.WARNING,
            citation=Citation(
                pages="87",
                note="Verdeckte Oktaven sind erlaubt mit Ausnahme einiger weniger "
                "Fälle — die zwischen den Außenstimmen sind die heikelsten. "
                "Verdeckte Quinten sind dagegen unbedingt und immer erlaubt.",
            ),
        ),
        Rule(
            rule_id="SCH-BAND",
            title="Harmonic band (common tone) not held",
            severity=Severity.WARNING,
            citation=Citation(
                pages="44-47, 61",
                note='"Welcher Ton ist harmonisches Band? (Bleibt liegen!)" — '
                'softened on p. 61 to "bleibt womöglich".',
            ),
        ),
        Rule(
            rule_id="SCH-SHORT",
            title="Law of the shortest way: upper voice leaps beyond a fourth",
            severity=Severity.WARNING,
            citation=Citation(pages="44, 137", note="Gesetz des nächsten Weges."),
        ),
        Rule(
            rule_id="SCH-LT-DBL",
            title="Doubled leading tone",
            severity=Severity.ERROR,
            citation=Citation(
                pages="57-58",
                note="The leading tone (root of VII°) is never doubled; the "
                "diminished fifth is prepared and resolved.",
            ),
        ),
        Rule(
            rule_id="SCH-CROSS",
            title="Voice crossing",
            severity=Severity.ERROR,
            citation=Citation(pages="37-43", note="Setzen der Akkorde (SATB order)."),
        ),
        Rule(
            rule_id="SCH-DIM5-PREP",
            title="Diminished fifth of VII not prepared",
            severity=Severity.ERROR,
            citation=Citation(
                pages="53-58",
                note="Die verminderte Quinte wird vorzubereiten sein: the "
                "dissonant tone must stand as a consonance in the same voice "
                "in the preceding chord.",
            ),
        ),
        Rule(
            rule_id="SCH-DIM5-RES",
            title="Diminished fifth of VII not resolved down by step",
            severity=Severity.ERROR,
            citation=Citation(
                pages="53-58",
                note="…und aufzulösen: the dissonance falls by step; the "
                "normative resolution is VII–III (root a fourth up).",
            ),
        ),
        Rule(
            rule_id="SCH-DIM5-DBL",
            title="Diminished fifth of VII doubled",
            severity=Severity.ERROR,
            citation=Citation(pages="53-58", note="The dissonance is never doubled."),
        ),
        Rule(
            rule_id="SCH-64-DBL",
            title="Six-four chord without doubled bass",
            severity=Severity.ERROR,
            citation=Citation(
                pages="92-99",
                note="Der Quartsextakkord: the bass tone (the fifth) is doubled.",
            ),
        ),
        Rule(
            rule_id="SCH-64-PREP",
            title="Six-four bass not approached by common tone or step",
            severity=Severity.ERROR,
            citation=Citation(
                pages="92-99",
                note="Treated with the caution of a dissonance: the bass is "
                "approached by common tone or step.",
            ),
        ),
        Rule(
            rule_id="SCH-64-NEXT",
            title="Six-four not resolved over a stationary bass",
            severity=Severity.ERROR,
            citation=Citation(
                pages="92-99",
                note="The pupil's convention (cadential use, cf. pp. 174-177): "
                "the next chord keeps the same bass tone — I 6/4 goes to V.",
            ),
        ),
        Rule(
            rule_id="SCH-7-PREP",
            title="Seventh not prepared",
            severity=Severity.ERROR,
            citation=Citation(
                pages="99-115",
                note="Der dissonierende Ton soll in dem vorhergehenden Akkord "
                "Konsonanz gewesen sein — the seventh stands in the same voice "
                "in the chord before.",
            ),
        ),
        Rule(
            rule_id="SCH-7-RES",
            title="Seventh not resolved down by step",
            severity=Severity.ERROR,
            citation=Citation(
                pages="99-115",
                note="The seventh falls by step; the model resolution takes "
                "the root a fourth upward.",
            ),
        ),
        Rule(
            rule_id="SCH-7-DBL",
            title="Seventh doubled",
            severity=Severity.ERROR,
            citation=Citation(pages="99-115", note="The dissonance is never doubled."),
        ),
        Rule(
            rule_id="SCH-WEND-RAISED",
            title="Raised sixth or seventh degree does not ascend",
            severity=Severity.ERROR,
            citation=Citation(
                pages="122-131",
                note="Wendepunkte — Töne mit vorgeschriebenem Weg: the raised "
                "forms must ascend.",
            ),
        ),
        Rule(
            rule_id="SCH-WEND-NATURAL",
            title="Natural sixth or seventh degree does not descend",
            severity=Severity.ERROR,
            citation=Citation(
                pages="122-131",
                note="Wendepunkte: the natural forms must descend.",
            ),
        ),
        Rule(
            rule_id="SCH-AUG2",
            title="Melodic augmented second",
            severity=Severity.ERROR,
            citation=Citation(
                pages="122-131",
                note="No voice may sing the augmented second between the "
                "natural sixth and the raised seventh degree.",
            ),
        ),
        Rule(
            rule_id="SCH-SECDOM-RES",
            title="Secondary dominant not resolved to its target",
            severity=Severity.ERROR,
            citation=Citation(
                pages="213-232",
                note="Nebendominanten stand where the diatonic degree could "
                "stand (p. 232) and resolve to it; deceptive resolutions are "
                "used sparingly and postponed here.",
            ),
        ),
        Rule(
            rule_id="SCH-SECDOM-LT",
            title="Artificial leading tone does not rise",
            severity=Severity.ERROR,
            citation=Citation(
                pages="213-232",
                note="The chromatic third of a secondary dominant is an "
                "artificial leading tone: it rises by semitone to the "
                "target's root.",
            ),
        ),
        Rule(
            rule_id="SCH-SECDOM-7",
            title="Seventh of a secondary dominant does not fall",
            severity=Severity.ERROR,
            citation=Citation(
                pages="213-232",
                note="The seventh keeps its duty: it falls by step.",
            ),
        ),
        Rule(
            rule_id="SCH-LOW6",
            title="Lowered sixth degree ascends",
            severity=Severity.ERROR,
            citation=Citation(
                pages="270-287",
                note="The tones borrowed from the minor subdominant keep "
                "their minor tendencies: the lowered sixth degree falls.",
            ),
        ),
        Rule(
            rule_id="SCH-NEAP-DBL",
            title="Neapolitan sixth without doubled bass",
            severity=Severity.ERROR,
            citation=Citation(
                pages="286-288",
                note="The Neapolitan sixth doubles its bass tone (the third).",
            ),
        ),
        Rule(
            rule_id="SCH-NEAP-NEXT",
            title="Neapolitan not followed by I6/4 or V",
            severity=Severity.ERROR,
            citation=Citation(
                pages="286-288",
                note='"Am besten anzusehen als Stellvertreter der II. Stufe '
                'in der Kadenz" — usually after I, resolving to I6/4 or V.',
            ),
        ),
        Rule(
            rule_id="SCH-NEAP-B2",
            title="Flat second degree does not descend",
            severity=Severity.ERROR,
            citation=Citation(
                pages="286-288",
                note="The lowered second falls — to the tonic, or through "
                "the diminished third to the leading tone.",
            ),
        ),
        Rule(
            rule_id="SCH-AUG6-BASS",
            title="Augmented sixth bass does not fall by semitone",
            severity=Severity.ERROR,
            citation=Citation(
                pages="288-341",
                note="The augmented sixth resolves outward: the bass (the "
                "lowered sixth degree) falls by semitone to the dominant.",
            ),
        ),
        Rule(
            rule_id="SCH-AUG6-RAISED",
            title="Raised fourth of the augmented sixth does not rise",
            severity=Severity.ERROR,
            citation=Citation(
                pages="288-341",
                note="…and the raised fourth rises by semitone: the interval "
                "stretches into the octave.",
            ),
        ),
        Rule(
            rule_id="SCH-AUG6-NEXT",
            title="Augmented sixth not resolved to V (German: through the six-four)",
            severity=Severity.ERROR,
            citation=Citation(
                pages="288-341",
                note="The augmented 6/5 goes through the six-four to avoid "
                "open fifths; the others may go directly to V.",
            ),
        ),
        Rule(
            rule_id="SCH-CONTRARY",
            title="No-common-tone connection without contrary motion",
            severity=Severity.ERROR,
            citation=Citation(
                pages="137-139",
                note="Verbindung von Akkorden, die kein harmonisches Band "
                "haben: the upper voices move in contrary motion to the "
                "bass, each by the shortest way.",
            ),
        ),
    )
}

_ROMAN_TO_DEGREE = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}
_ROMAN_PATTERN = re.compile(r"^([ivIV]+)[°ø]?(7|6/5|6/4|4/3|6|2)?$")
_SEVENTH_FIGURES = ("7", "6/5", "4/3", "2")


def _roman_parts(label: str | None) -> tuple[int, str] | None:
    """Parse a roman label into (degree, figure). Case-insensitive (modern
    labels use case for quality) and tolerant of the ° diminished mark."""
    match = _ROMAN_PATTERN.match(label or "")
    if not match or match.group(1).upper() not in _ROMAN_TO_DEGREE:
        return None
    return _ROMAN_TO_DEGREE[match.group(1).upper()], match.group(2) or ""


def _violation(rule_id: str, message: str, chord_index: int, voices=()) -> Violation:
    rule = RULES[rule_id]
    return Violation(
        rule_id=rule_id,
        severity=rule.severity,
        message=message,
        chord_index=chord_index,
        voices=tuple(voices),
        citation=rule.citation,
    )


def check_chord(chord: FourPartChord, key: str, index: int = 0) -> list[Violation]:
    violations = []

    order = [semitones_between("C0", p) for p in chord.pitches()]
    if order != sorted(order):
        violations.append(
            _violation("SCH-CROSS", "Voices are crossed (bass–tenor–alto–soprano must ascend)", index)
        )

    tonic = key[0].upper() + key[1:]  # works for major and (harmonic) minor keys
    leading = pitch_class(tonic) - 1  # leading tone pc = tonic pc - 1
    lt_voices = [
        voice
        for voice, pitch in zip(VOICES, chord.pitches())
        if pitch_class(pitch) == leading % 12
    ]
    if len(lt_voices) > 1:
        violations.append(
            _violation(
                "SCH-LT-DBL",
                f"Leading tone doubled in {' and '.join(lt_voices)}",
                index,
                lt_voices,
            )
        )
    return violations


def check_connection(
    first: FourPartChord, second: FourPartChord, key: str, index: int = 1
) -> list[Violation]:
    """Check one chord-to-chord connection (violations anchored at `index`,
    the arrival chord)."""
    violations = []
    first_pitches = dict(zip(VOICES, first.pitches()))
    second_pitches = dict(zip(VOICES, second.pitches()))

    # pairwise motion: open parallels (errors), outer-voice hidden octaves (warning)
    for i, upper in enumerate(VOICES):
        for lower in VOICES[:i]:
            quartet = voiceLeading.VoiceLeadingQuartet(
                m21_note.Note(first_pitches[upper]),
                m21_note.Note(second_pitches[upper]),
                m21_note.Note(first_pitches[lower]),
                m21_note.Note(second_pitches[lower]),
            )
            pair = (lower, upper)
            if quartet.parallelFifth():
                violations.append(
                    _violation("SCH-PAR-5", f"Parallel fifths between {lower} and {upper}", index, pair)
                )
            if quartet.parallelUnisonOrOctave():
                violations.append(
                    _violation("SCH-PAR-8", f"Parallel octaves between {lower} and {upper}", index, pair)
                )
            if {lower, upper} == {"bass", "soprano"} and quartet.hiddenOctave():
                violations.append(
                    _violation("SCH-HID-8-OUTER", "Hidden octave between outer voices", index, pair)
                )

    # harmonic band: common pitch classes should stay in the same voice
    common = {pitch_class(p) for p in first.pitches()} & {
        pitch_class(p) for p in second.pitches()
    }
    held = {
        pitch_class(first_pitches[v])
        for v in VOICES
        if first_pitches[v] == second_pitches[v]
    }
    broken = common - held
    if broken:
        violations.append(
            _violation(
                "SCH-BAND",
                "Common tone(s) not held in the same voice (harmonisches Band)",
                index,
            )
        )

    # no common tone: every upper voice moves contrary to the bass — the
    # ch. VI method for ROOT-POSITION triads. Vagrants and inversions resolve
    # by their own tendencies (the Italian sixth's doubled tone classically
    # moves in mixed motion). Wendepunkt carriers stay exempt: their
    # prescribed path wins (the deceptive V-VI in minor).
    first_parts = _roman_parts(first.roman)
    second_parts = _roman_parts(second.roman)
    both_root_position = (
        first_parts is not None
        and second_parts is not None
        and first_parts[1] == ""
        and second_parts[1] == ""
    )
    if not common and both_root_position:
        wendepunkt_pcs = set()
        if is_minor(key):
            tonic_pc = pitch_class(key[0].upper() + key[1:])
            wendepunkt_pcs = {(tonic_pc + off) % 12 for off in (-1, -2, -3, -4)}
        bass_motion = semitones_between(first_pitches["bass"], second_pitches["bass"])
        for voice in ("tenor", "alto", "soprano"):
            if pitch_class(first_pitches[voice]) in wendepunkt_pcs:
                continue
            motion = semitones_between(first_pitches[voice], second_pitches[voice])
            if bass_motion == 0 or motion * bass_motion > 0:
                violations.append(
                    _violation(
                        "SCH-CONTRARY",
                        f"{voice} moves with the bass in a no-common-tone connection",
                        index,
                        (voice,),
                    )
                )

    # shortest way: upper voices should not leap beyond a fourth
    for voice in ("tenor", "alto", "soprano"):
        distance = abs(semitones_between(first_pitches[voice], second_pitches[voice]))
        if distance > 5:
            violations.append(
                _violation(
                    "SCH-SHORT",
                    f"{voice} leaps {distance} semitones (beyond a fourth)",
                    index,
                    (voice,),
                )
            )
    return violations


def check_progression(progression: Progression) -> list[Violation]:
    violations = []
    for i, chord in enumerate(progression.chords):
        violations += check_chord(chord, progression.key, i)
    for i in range(len(progression.chords) - 1):
        violations += check_connection(
            progression.chords[i], progression.chords[i + 1], progression.key, i + 1
        )
    violations += check_dim5_treatment(progression)
    violations += check_six_four(progression)
    violations += check_seventh_treatment(progression)
    violations += check_wendepunkte(progression)
    violations += check_secondary_dominants(progression)
    violations += check_borrowed(progression)
    violations += check_neapolitan(progression)
    violations += check_augmented_sixth(progression)
    return violations


_AUG6_LABELS = ("aug6", "aug6/5", "aug4/3")


def check_augmented_sixth(progression: Progression) -> list[Violation]:
    """The augmented sixth resolves outward: bass falls a semitone, the
    raised fourth rises a semitone; the German (6/5) passes through the
    six-four, the others go to V or the six-four."""
    violations = []
    tonic_pc = pitch_class(progression.key[0].upper() + progression.key[1:])
    raised_fourth = (tonic_pc + 6) % 12
    chords = progression.chords
    for i, chord in enumerate(chords):
        if chord.roman not in _AUG6_LABELS:
            continue
        pitches = dict(zip(VOICES, chord.pitches()))
        following = (
            dict(zip(VOICES, chords[i + 1].pitches())) if i + 1 < len(chords) else None
        )
        if following is None or semitones_between(
            pitches["bass"], following["bass"]
        ) != -1:
            violations.append(
                _violation(
                    "SCH-AUG6-BASS",
                    "The bass must fall by semitone to the dominant",
                    i,
                    ("bass",),
                )
            )
        for voice in VOICES:
            if pitch_class(pitches[voice]) != raised_fourth:
                continue
            if following is None or semitones_between(
                pitches[voice], following[voice]
            ) != 1:
                violations.append(
                    _violation(
                        "SCH-AUG6-RAISED",
                        f"{pitches[voice]} in the {voice} must rise by semitone",
                        i,
                        (voice,),
                    )
                )
        next_label = chords[i + 1].roman if i + 1 < len(chords) else None
        allowed = (
            ("I6/4", "i6/4")
            if chord.roman == "aug6/5"
            else ("V", "V7", "I6/4", "i6/4")
        )
        if next_label not in allowed:
            violations.append(
                _violation(
                    "SCH-AUG6-NEXT",
                    f"{chord.roman} must resolve to {' or '.join(allowed)}",
                    i,
                )
            )
    return violations


def check_borrowed(progression: Progression) -> list[Violation]:
    """In major, tones borrowed from the minor subdominant keep their minor
    tendencies: the lowered sixth degree must not ascend."""
    if is_minor(progression.key):
        return []
    violations = []
    tonic_pc = pitch_class(progression.key[0].upper() + progression.key[1:])
    lowered_sixth = (tonic_pc + 8) % 12
    chords = progression.chords
    for i in range(len(chords) - 1):
        current = dict(zip(VOICES, chords[i].pitches()))
        following = dict(zip(VOICES, chords[i + 1].pitches()))
        for voice in VOICES:
            if pitch_class(current[voice]) != lowered_sixth:
                continue
            if semitones_between(current[voice], following[voice]) > 0:
                violations.append(
                    _violation(
                        "SCH-LOW6",
                        f"{current[voice]} (lowered sixth) in the {voice} must not ascend",
                        i + 1,
                        (voice,),
                    )
                )
    return violations


_NEAPOLITAN_NEXT = ("I6/4", "i6/4", "V", "V7")


def check_neapolitan(progression: Progression) -> list[Violation]:
    """The Neapolitan sixth (label ♭II6): bass doubled, followed by I6/4 or
    V, the lowered second descending."""
    violations = []
    chords = progression.chords
    for i, chord in enumerate(chords):
        if chord.roman != "♭II6":
            continue
        from theoria.core.harmony import neapolitan_tones

        pcs, _names = neapolitan_tones(progression.key)
        pitches = dict(zip(VOICES, chord.pitches()))
        bass_pc = pcs[1]
        count = sum(1 for p in chord.pitches() if pitch_class(p) == bass_pc)
        if count != 2:
            violations.append(
                _violation("SCH-NEAP-DBL", "The Neapolitan's bass tone is not doubled", i)
            )
        next_label = chords[i + 1].roman if i + 1 < len(chords) else None
        if next_label not in _NEAPOLITAN_NEXT:
            violations.append(
                _violation(
                    "SCH-NEAP-NEXT",
                    "The Neapolitan must lean on I6/4 or V",
                    i,
                )
            )
        flat_two = pcs[0]
        following = (
            dict(zip(VOICES, chords[i + 1].pitches())) if i + 1 < len(chords) else None
        )
        for voice in VOICES:
            if pitch_class(pitches[voice]) != flat_two:
                continue
            if following is None or not (
                -2 <= semitones_between(pitches[voice], following[voice]) <= -1
            ):
                violations.append(
                    _violation(
                        "SCH-NEAP-B2",
                        f"{pitches[voice]} in the {voice} must fall",
                        i,
                        (voice,),
                    )
                )
    return violations


_SECONDARY_PATTERN = re.compile(r"^V(7)?/(.+)$")


def check_secondary_dominants(progression: Progression) -> list[Violation]:
    """Treatment of secondary dominants (labels V/x, V7/x): resolve to the
    target degree, the artificial leading tone rises by semitone, the
    seventh (if present) falls by step."""
    violations = []
    chords = progression.chords
    for i, chord in enumerate(chords):
        match = _SECONDARY_PATTERN.match(chord.roman or "")
        if not match:
            continue
        target_parts = _roman_parts(match.group(2))
        if target_parts is None:
            continue
        target_degree, _ = target_parts
        has_seventh = match.group(1) == "7"
        pcs, _names = secondary_dominant_tones(
            target_degree, progression.key, seventh=has_seventh
        )
        pitches = dict(zip(VOICES, chord.pitches()))
        following = (
            dict(zip(VOICES, chords[i + 1].pitches())) if i + 1 < len(chords) else None
        )
        # resolution: the next chord stands on the target degree
        next_label = chords[i + 1].roman if i + 1 < len(chords) else None
        next_parts = _roman_parts(next_label) if next_label else None
        if next_parts is None or next_parts[0] != target_degree:
            violations.append(
                _violation(
                    "SCH-SECDOM-RES",
                    f"{chord.roman} does not resolve to its target degree",
                    i,
                )
            )
        # the artificial leading tone rises by semitone
        leading_pc = pcs[1]
        for voice in VOICES:
            if pitch_class(pitches[voice]) != leading_pc:
                continue
            if following is None or semitones_between(
                pitches[voice], following[voice]
            ) != 1:
                violations.append(
                    _violation(
                        "SCH-SECDOM-LT",
                        f"{pitches[voice]} in the {voice} must rise by semitone",
                        i,
                        (voice,),
                    )
                )
        # the seventh falls by step
        if has_seventh:
            seventh_pc = pcs[3]
            for voice in VOICES:
                if pitch_class(pitches[voice]) != seventh_pc:
                    continue
                if following is None or not (
                    -2 <= semitones_between(pitches[voice], following[voice]) <= -1
                ):
                    violations.append(
                        _violation(
                            "SCH-SECDOM-7",
                            f"{pitches[voice]} in the {voice} does not fall by step",
                            i,
                            (voice,),
                        )
                    )
    return violations


def check_wendepunkte(progression: Progression) -> list[Violation]:
    """Minor-mode turning points (pp. 122-131): the raised 6th/7th degrees
    ascend, the natural forms descend (a tone may also be held over), and no
    voice sings a melodic augmented second. No-op in major keys."""
    if not is_minor(progression.key):
        return []
    violations = []
    tonic_pc = pitch_class(progression.key[0].upper() + progression.key[1:])
    raised = {(tonic_pc - 1) % 12: "raised 7th", (tonic_pc - 3) % 12: "raised 6th"}
    natural = {(tonic_pc - 2) % 12: "natural 7th", (tonic_pc - 4) % 12: "natural 6th"}
    chords = progression.chords
    for i in range(len(chords) - 1):
        current = dict(zip(VOICES, chords[i].pitches()))
        following = dict(zip(VOICES, chords[i + 1].pitches()))
        for voice in VOICES:
            tone, next_tone = current[voice], following[voice]
            move = semitones_between(tone, next_tone)
            klass = pitch_class(tone)
            if klass in raised and not 0 <= move <= 2:
                violations.append(
                    _violation(
                        "SCH-WEND-RAISED",
                        f"{tone} ({raised[klass]}) in the {voice} must ascend",
                        i + 1,
                        (voice,),
                    )
                )
            # natural forms must not ascend (stepwise descent is the model,
            # but a descending leap to another chord tone is allowed — e.g.
            # the doubled root of VI moving into iv)
            if klass in natural and move > 0:
                violations.append(
                    _violation(
                        "SCH-WEND-NATURAL",
                        f"{tone} ({natural[klass]}) in the {voice} must not ascend",
                        i + 1,
                        (voice,),
                    )
                )
            if abs(move) == 3 and _is_second(tone, next_tone):
                violations.append(
                    _violation(
                        "SCH-AUG2",
                        f"Augmented second {tone} to {next_tone} in the {voice}",
                        i + 1,
                        (voice,),
                    )
                )
    return violations


_LETTERS = "CDEFGAB"


def _is_second(tone_a: str, tone_b: str) -> bool:
    """True when the two pitches are a generic second apart (letter neighbors)."""
    index_a = _LETTERS.index(tone_a[0])
    index_b = _LETTERS.index(tone_b[0])
    return (index_a - index_b) % 7 in (1, 6)


def check_seventh_treatment(progression: Progression) -> list[Violation]:
    """Treatment of the seventh in seventh chords (labels with 7/6-5/4-3/2
    figures): prepared in the same voice, resolved down by step, never
    doubled."""
    violations = []
    chords = progression.chords
    for i, chord in enumerate(chords):
        parts = _roman_parts(chord.roman)
        if parts is None or parts[1] not in _SEVENTH_FIGURES:
            continue
        degree, _ = parts
        pcs, _names = chord_tones(degree, progression.key, seventh=True)
        seventh_pc = pcs[3]
        enters_free = degree == 7  # the fully diminished vii°7 is a vagrant
        pitches = dict(zip(VOICES, chord.pitches()))
        carriers = [v for v in VOICES if pitch_class(pitches[v]) == seventh_pc]
        if len(carriers) > 1:
            violations.append(
                _violation("SCH-7-DBL", "The seventh is doubled", i, carriers)
            )
        for voice in carriers:
            tone = pitches[voice]
            if not enters_free and (
                i == 0 or dict(zip(VOICES, chords[i - 1].pitches()))[voice] != tone
            ):
                violations.append(
                    _violation(
                        "SCH-7-PREP",
                        f"{tone} in the {voice} enters unprepared",
                        i,
                        (voice,),
                    )
                )
            next_tone = (
                dict(zip(VOICES, chords[i + 1].pitches()))[voice]
                if i + 1 < len(chords)
                else None
            )
            if next_tone is None or not -2 <= semitones_between(tone, next_tone) <= -1:
                violations.append(
                    _violation(
                        "SCH-7-RES",
                        f"{tone} in the {voice} does not fall by step",
                        i,
                        (voice,),
                    )
                )
    return violations


def check_six_four(progression: Progression) -> list[Violation]:
    """The pupil's six-four conventions (chords labeled with "6/4"):
    bass doubled, bass approached by common tone or step, next chord over the
    same bass tone."""
    violations = []
    chords = progression.chords
    for i, chord in enumerate(chords):
        if not (chord.roman or "").endswith("6/4"):
            continue
        bass_pc = pitch_class(chord.bass)
        count = sum(1 for p in chord.pitches() if pitch_class(p) == bass_pc)
        if count != 2:
            violations.append(
                _violation("SCH-64-DBL", "The six-four's bass tone is not doubled", i)
            )
        approached_ok = i > 0 and (
            pitch_class(chords[i - 1].bass) == bass_pc  # common tone (any octave)
            or abs(semitones_between(chords[i - 1].bass, chord.bass)) <= 2  # step
        )
        if not approached_ok:
            violations.append(
                _violation(
                    "SCH-64-PREP",
                    "The six-four's bass is not approached by common tone or step",
                    i,
                    ("bass",),
                )
            )
        if i + 1 >= len(chords) or pitch_class(chords[i + 1].bass) != bass_pc:
            violations.append(
                _violation(
                    "SCH-64-NEXT",
                    "The chord after the six-four does not keep the same bass",
                    i,
                    ("bass",),
                )
            )
    return violations


def check_dim5_treatment(progression: Progression) -> list[Violation]:
    """Treatment of the diminished fifth in root-position VII (labels VII or
    vii°): prepared in the same voice, resolved down by step, never doubled."""
    violations = []
    tonic = progression.key[0].upper() + progression.key[1:]
    dim5_pc = (pitch_class(tonic) + 5) % 12  # the subdominant tone
    chords = progression.chords
    for i, chord in enumerate(chords):
        parts = _roman_parts(chord.roman)
        if parts != (7, ""):
            continue
        pitches = dict(zip(VOICES, chord.pitches()))
        carriers = [v for v in VOICES if pitch_class(pitches[v]) == dim5_pc]
        if len(carriers) > 1:
            violations.append(
                _violation("SCH-DIM5-DBL", "The diminished fifth is doubled", i, carriers)
            )
        for voice in carriers:
            tone = pitches[voice]
            if i == 0 or dict(zip(VOICES, chords[i - 1].pitches()))[voice] != tone:
                violations.append(
                    _violation(
                        "SCH-DIM5-PREP",
                        f"{tone} in the {voice} enters unprepared",
                        i,
                        (voice,),
                    )
                )
            next_tone = (
                dict(zip(VOICES, chords[i + 1].pitches()))[voice]
                if i + 1 < len(chords)
                else None
            )
            if next_tone is None or not -2 <= semitones_between(tone, next_tone) <= -1:
                violations.append(
                    _violation(
                        "SCH-DIM5-RES",
                        f"{tone} in the {voice} does not fall by step",
                        i,
                        (voice,),
                    )
                )
    return violations


ROOT_PROGRESSION_CITATION = Citation(
    pages="140-153",
    note="Stark/steigend: Quart aufwärts, Terz abwärts. Schwach/fallend: Quart "
    "abwärts, Terz aufwärts. Sekundschritte: kein harmonisches Band "
    "(later called 'superstrong' in Structural Functions, 1954).",
)


def classify_root_progression(degree_from: int, degree_to: int) -> str:
    """Schoenberg's classification of a root progression between scale degrees
    (1-7): "ascending" (strong), "descending" (weak), "step", or "static"."""
    diff = (degree_to - degree_from) % 7
    return {
        0: "static",
        1: "step",
        6: "step",
        3: "ascending",  # fourth up
        5: "ascending",  # third down
        4: "descending",  # fourth down
        2: "descending",  # third up
    }[diff]
