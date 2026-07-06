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
from theoria.core.harmony import chord_tones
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
    )
}

_ROMAN_TO_DEGREE = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}
_ROMAN_PATTERN = re.compile(r"^([IV]+)(7|6/5|6/4|4/3|6|2)?$")
_SEVENTH_FIGURES = ("7", "6/5", "4/3", "2")


def _roman_parts(label: str | None) -> tuple[int, str] | None:
    match = _ROMAN_PATTERN.match(label or "")
    if not match or match.group(1) not in _ROMAN_TO_DEGREE:
        return None
    return _ROMAN_TO_DEGREE[match.group(1)], match.group(2) or ""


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
    return violations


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
        pitches = dict(zip(VOICES, chord.pitches()))
        carriers = [v for v in VOICES if pitch_class(pitches[v]) == seventh_pc]
        if len(carriers) > 1:
            violations.append(
                _violation("SCH-7-DBL", "The seventh is doubled", i, carriers)
            )
        for voice in carriers:
            tone = pitches[voice]
            if i == 0 or dict(zip(VOICES, chords[i - 1].pitches()))[voice] != tone:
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
    """Treatment of the diminished fifth in VII (chords labeled "VII"):
    prepared in the same voice, resolved down by step, never doubled."""
    violations = []
    tonic = progression.key[0].upper() + progression.key[1:]
    dim5_pc = (pitch_class(tonic) + 5) % 12  # the subdominant tone
    chords = progression.chords
    for i, chord in enumerate(chords):
        if chord.roman != "VII":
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
