"""Kitson's beginner rules from Elementary Harmony, Part I, as checkable
functions — the lettered points (a)-(i) of ch. II §11 plus the arrangement
rules of §§4-5. Citations give printed pages of the 1920 Oxford edition.

His doctrine differs from Schoenberg's where it matters: exposed fifths and
octaves between the extreme parts are real errors unless the soprano moves
by step, the leading note must rise, and (from ch. I) the fourth counts as
a dissonance. Severities keep his own wording: plain imperatives are errors,
"generally"/"should" recommendations are warnings.
"""

from __future__ import annotations

from music21 import interval as m21_interval
from music21 import note as m21_note
from music21 import pitch as m21_pitch
from music21 import voiceLeading

from theoria.core import FourPartChord, Progression
from theoria.core.harmony import chord_tones, is_minor
from theoria.core.pitches import pitch_class, semitones_between
from theoria.rules.model import Citation, Rule, Severity, Violation
from theoria.rules.schoenberg import _roman_parts

VOICES = ("bass", "tenor", "alto", "soprano")

# ch. II §4: "The compass of the various voices is approximately" (Ex. 14)
VOICE_COMPASS = {
    "soprano": ("C4", "G5"),
    "alto": ("G3", "D5"),
    "tenor": ("C3", "A4"),
    "bass": ("F2", "D4"),
}


def _cite(pages: str, note: str | None = None) -> Citation:
    from theoria.rules.model import ELEMENTARY_HARMONY_1920

    return Citation(source=ELEMENTARY_HARMONY_1920, pages=pages, note=note)


RULES: dict[str, Rule] = {
    rule.rule_id: rule
    for rule in (
        Rule(
            rule_id="KIT-CROSS",
            title="Parts cross",
            severity=Severity.ERROR,
            citation=_cite("17", "§7: the parts must not cross — S above A above T above B."),
        ),
        Rule(
            rule_id="KIT-RANGE",
            title="Voice outside its compass",
            severity=Severity.WARNING,
            citation=_cite("16", "§4: the (approximate) compass of the four voices."),
        ),
        Rule(
            rule_id="KIT-SPACING",
            title="Adjacent upper parts more than an octave apart",
            severity=Severity.ERROR,
            citation=_cite("16", "§5: adjacent parts within an octave, except the two lowest."),
        ),
        Rule(
            rule_id="KIT-DBL-LN",
            title="Leading note doubled",
            severity=Severity.ERROR,
            citation=_cite("16", "§5: the leading note should not be doubled."),
        ),
        Rule(
            rule_id="KIT-DBL-3RD",
            title="Major third doubled",
            severity=Severity.WARNING,
            citation=_cite("16", "§5: doubling the major third is generally inadvisable — double the root or fifth."),
        ),
        Rule(
            rule_id="KIT-COMMON-TONE",
            title="Common tone not kept in the same part",
            severity=Severity.WARNING,
            citation=_cite("19", "§11(a)."),
        ),
        Rule(
            rule_id="KIT-NEAREST",
            title="Upper part passes over a nearer chord tone",
            severity=Severity.WARNING,
            citation=_cite("19", "§11(b): a part should generally move to the next nearest note."),
        ),
        Rule(
            rule_id="KIT-OVERLAP",
            title="Parts overlap between chords",
            severity=Severity.ERROR,
            citation=_cite("19", "§11(c); positions of the same chord are exempt."),
        ),
        Rule(
            rule_id="KIT-LEAP-7TH",
            title="Leap of a seventh or a compound interval",
            severity=Severity.ERROR,
            citation=_cite("20", "§11(d), including a compound interval outlined with one note between."),
        ),
        Rule(
            rule_id="KIT-AUG4",
            title="Leap of an augmented fourth (or unreturned diminished fifth)",
            severity=Severity.ERROR,
            citation=_cite("20", "§11(e): no augmented fourth; a diminished fifth only if the next move is inside the interval."),
        ),
        Rule(
            rule_id="KIT-8VE-LEAP",
            title="Octave leap not approached and quitted inside the interval",
            severity=Severity.WARNING,
            citation=_cite("20", "§11(f); the same often applies to the leap of a sixth."),
        ),
        Rule(
            rule_id="KIT-LN-RISE",
            title="Leading note does not rise",
            severity=Severity.ERROR,
            citation=_cite("20", "§11(g); exempt between positions of one chord or coming down the scale."),
        ),
        Rule(
            rule_id="KIT-PAR-5",
            title="Parallel perfect fifths",
            severity=Severity.ERROR,
            citation=_cite("20-21", "§11(h)."),
        ),
        Rule(
            rule_id="KIT-PAR-8",
            title="Parallel octaves or unisons",
            severity=Severity.ERROR,
            citation=_cite("20-21", "§11(h)."),
        ),
        Rule(
            rule_id="KIT-EXPOSED",
            title="Exposed fifth or octave between the extreme parts",
            severity=Severity.ERROR,
            citation=_cite("21", "§11(i): S and B reach a fifth or octave in similar motion only if S moves by step."),
        ),
        Rule(
            rule_id="KIT-AUG2",
            title="Melodic augmented second",
            severity=Severity.ERROR,
            citation=_cite("26", "ch. III §3: the melodic augmented second is forbidden — VI and VII of the harmonic minor cannot be consecutive in one part."),
        ),
        Rule(
            rule_id="KIT-TRITONE-STEP",
            title="Consecutive major thirds a whole tone apart (tritone false relation)",
            severity=Severity.WARNING,
            citation=_cite("32", "ch. IV §2: avoid two parts moving by a tone in consecutive major thirds — the false relation of the tritone."),
        ),
        Rule(
            rule_id="KIT-EXPOSED-2ND",
            title="Outer voices reach a fifth or octave in similar motion at a secondary triad",
            severity=Severity.WARNING,
            citation=_cite("32-33", "ch. IV §4: at present inadvisable when either chord is a secondary triad; the fifth reached from IIa to Va is generally allowed."),
        ),
        Rule(
            rule_id="KIT-II-I",
            title="IIa proceeds to Ia",
            severity=Severity.ERROR,
            citation=_cite("33", "ch. IV §5: among Ia, IIa, IVa, Va, VIa the only really bad progression."),
        ),
        Rule(
            rule_id="KIT-VIIB-V",
            title="VIIb proceeds to Va",
            severity=Severity.ERROR,
            citation=_cite("46", "ch. V §15: do not use VIIb to Va — the one kills the other (Va to VIIb is good)."),
        ),
        Rule(
            rule_id="KIT-5-D5",
            title="Perfect and diminished fifths in parallel motion",
            severity=Severity.ERROR,
            citation=_cite("45", "ch. V §10: allowed only between two upper parts with the lower moving by semitone (Ib-VIIb, not VIb-VIIb)."),
        ),
        Rule(
            rule_id="KIT-6-LEAP",
            title="Bass leaps a fourth or fifth at a first inversion",
            severity=Severity.WARNING,
            citation=_cite("46", "ch. V §14: when the bass leaps a fourth or fifth both chords should generally be in root position."),
        ),
        Rule(
            rule_id="KIT-CROSS-REL",
            title="False relation of the melodic-minor sixth or seventh",
            severity=Severity.ERROR,
            citation=_cite("57-58", "ch. VII §§3-4: minor and major sixth (or minor and major seventh) must not occur in consecutive chords; nor the major sixth, nor the minor seventh, in two chords running."),
        ),
        Rule(
            rule_id="KIT-PASS-STEP",
            title="Passing note does not fill a third by step",
            severity=Severity.ERROR,
            citation=_cite("60", "ch. VIII §1: a passing note fills the step between harmony notes a third apart — approached and quitted by step in one direction."),
        ),
        Rule(
            rule_id="KIT-PASS-5",
            title="Passing note produces consecutive fifths or octaves",
            severity=Severity.ERROR,
            citation=_cite("63", "ch. VIII §7: if a passing note produces fifths it must be eliminated, or the passage re-arranged."),
        ),
        Rule(
            rule_id="KIT-64-USE",
            title="Six-four outside its classified uses",
            severity=Severity.ERROR,
            citation=_cite("73-76", "ch. X: a six-four must be cadential, passing, auxiliary, or arpeggio — nothing else."),
        ),
        Rule(
            rule_id="KIT-64-CAD",
            title="Cadential six-four badly resolved",
            severity=Severity.ERROR,
            citation=_cite("73", "ch. X §3: the sixth falls to the fifth, the fourth to the third, the bass note doubled in both chords."),
        ),
        Rule(
            rule_id="KIT-64-APPROACH",
            title="Cadential six-four approached by leap from an inversion",
            severity=Severity.ERROR,
            citation=_cite("74", "ch. X §3: the bass of the cadential six-four cannot be approached by leap from an inversion of another chord."),
        ),
        Rule(
            rule_id="KIT-APN-STEP",
            title="Accented passing note does not resolve by step",
            severity=Severity.ERROR,
            citation=_cite("82", "ch. XI §1: struck with the chord, it resolves into it — one step."),
        ),
        Rule(
            rule_id="KIT-APN-STRIKE",
            title="Accented passing note struck against its resolution",
            severity=Severity.ERROR,
            citation=_cite("82", "ch. XI §2: do not strike the discord against the note into which it resolves, unless that note is in the bass."),
        ),
        Rule(
            rule_id="KIT-APN-43",
            title="The fourth struck against the third",
            severity=Severity.ERROR,
            citation=_cite("82", "ch. XI §2: the fourth of the chord struck against its third is very harsh."),
        ),
        Rule(
            rule_id="KIT-7-RESOLVE",
            title="The seventh does not fall by step",
            severity=Severity.ERROR,
            citation=_cite("86-88", "ch. XII §§1, 6: the seventh is a discord and proceeds one step downwards — only in the second inversion may it rise in parallels with the bass."),
        ),
        Rule(
            rule_id="KIT-7-OCT",
            title="Similar motion from a seventh to an octave",
            severity=Severity.ERROR,
            citation=_cite("86", "ch. XII §2: no two parts may proceed in similar motion from a seventh to an octave."),
        ),
        Rule(
            rule_id="KIT-7-9TH",
            title="The ninth of the dominant seventh approached in similar motion",
            severity=Severity.WARNING,
            citation=_cite("88", "ch. XII §6(h): the root under the seventh should not be approached by two parts in similar motion."),
        ),
        Rule(
            rule_id="KIT-DIM5-PREP",
            title="Diminished fifth over the bass not prepared",
            severity=Severity.ERROR,
            citation=_cite("94", "ch. XIII §2: the diminished fifth from the bass must stand in the same part in the previous chord."),
        ),
        Rule(
            rule_id="KIT-DIM5-RES",
            title="Diminished fifth over the bass does not fall by step",
            severity=Severity.ERROR,
            citation=_cite("94", "ch. XIII §2: it must resolve one step downwards into a concord (vii° to I, ii° to V)."),
        ),
        Rule(
            rule_id="KIT-DIM5-DBL",
            title="Diminished or augmented fifth over the bass doubled",
            severity=Severity.ERROR,
            citation=_cite("94", "ch. XIII §2: the diminished fifth must not be doubled."),
        ),
        Rule(
            rule_id="KIT-AUG5-PREP",
            title="Augmented fifth over the bass not prepared",
            severity=Severity.ERROR,
            citation=_cite("95", "ch. XIII §4: the augmented fifth should be prepared."),
        ),
        Rule(
            rule_id="KIT-AUG5-RES",
            title="Augmented fifth over the bass does not rise by step",
            severity=Severity.ERROR,
            citation=_cite("95", "ch. XIII §4: being the leading note, it resolves one step upwards into I or VI."),
        ),
        Rule(
            rule_id="KIT-III",
            title="Mediant triad beside a chord with no common tone",
            severity=Severity.WARNING,
            citation=_cite("98", "ch. XIV §1: the root-position mediant keeps a common tone with its neighbours — except falling to IV in the descending scale."),
        ),
        Rule(
            rule_id="KIT-AUX-RETURN",
            title="Auxiliary note does not return by step",
            severity=Severity.ERROR,
            citation=_cite("101", "ch. XV §1: an auxiliary note is taken by step between two statements of the same harmony note."),
        ),
        Rule(
            rule_id="KIT-AUX-UP",
            title="Upper auxiliary note not diatonic",
            severity=Severity.ERROR,
            citation=_cite("101", "ch. XV §§2-3: upper auxiliary notes are diatonic; in minor the harmonic scale serves, the minor seventh standing in where the augmented second would gape."),
        ),
        Rule(
            rule_id="KIT-AUX-LOW",
            title="Lower auxiliary note at the wrong distance",
            severity=Severity.ERROR,
            citation=_cite("101-102", "ch. XV §4: a semitone below the root and below the fifth; a tone or semitone below the third (and below the fifth when the third is minor); over IV, semitones."),
        ),
    )
}

# secondary triads of ch. IV (iii and vii° stay 'edged tools' for now)
_SECONDARY_DEGREES = {2, 3, 6, 7}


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


def _leading_tone_pc(key: str) -> int:
    tonic = key[0].upper() + key[1:]
    return (pitch_class(tonic) - 1) % 12


def check_chord(chord: FourPartChord, key: str, index: int = 0) -> list[Violation]:
    """Arrangement rules for a single sonority (§§4-5, 7)."""
    violations = []
    pitches = dict(zip(VOICES, chord.pitches()))

    order = [semitones_between("C0", p) for p in chord.pitches()]
    if order != sorted(order):  # unisons are allowed (§5), crossing is not
        violations.append(_violation("KIT-CROSS", "Parts are crossed", index))

    for voice, (low, high) in VOICE_COMPASS.items():
        if not 0 <= semitones_between(low, pitches[voice]) <= semitones_between(low, high):
            violations.append(
                _violation("KIT-RANGE", f"{voice} {pitches[voice]} is outside its compass", index, (voice,))
            )

    for lower, upper in (("tenor", "alto"), ("alto", "soprano")):
        if semitones_between(pitches[lower], pitches[upper]) > 12:
            violations.append(
                _violation("KIT-SPACING", f"{lower} and {upper} are more than an octave apart", index, (lower, upper))
            )

    ln = _leading_tone_pc(key)
    ln_voices = [v for v in VOICES if pitch_class(pitches[v]) == ln]
    if len(ln_voices) > 1:
        violations.append(
            _violation("KIT-DBL-LN", f"Leading note doubled in {' and '.join(ln_voices)}", index, ln_voices)
        )

    parts = _roman_parts(chord.roman)
    if parts is not None:
        pcs, _ = chord_tones(parts[0], key)
        root_pc, third_pc = pcs[0], pcs[1]
        is_major_third = (third_pc - root_pc) % 12 == 4
        doubled = [
            v for v in VOICES if pitch_class(pitches[v]) == third_pc
        ]
        if is_major_third and len(doubled) > 1 and third_pc != ln:
            violations.append(
                _violation("KIT-DBL-3RD", f"Major third doubled in {' and '.join(doubled)}", index, doubled)
            )

    # ch. XIII §2: the diminished (or augmented) fifth over the bass is a
    # discord — never doubled
    for quality in ("d5", "A5"):
        discord_voices = [
            v
            for v in ("tenor", "alto", "soprano")
            if m21_interval.Interval(
                m21_pitch.Pitch(pitches["bass"]), m21_pitch.Pitch(pitches[v])
            ).simpleName
            == quality
        ]
        if len(discord_voices) > 1:
            violations.append(
                _violation("KIT-DIM5-DBL", f"The {'diminished' if quality == 'd5' else 'augmented'} fifth is doubled", index, discord_voices)
            )
    return violations


def _generic_leap(first_pitch: str, second_pitch: str) -> m21_interval.Interval:
    return m21_interval.Interval(
        m21_pitch.Pitch(first_pitch), m21_pitch.Pitch(second_pitch)
    )


def check_connection(
    first: FourPartChord,
    second: FourPartChord,
    key: str,
    index: int = 1,
    previous: FourPartChord | None = None,
) -> list[Violation]:
    """The lettered rules of §11 for one chord-to-chord move (violations
    anchored at `index`, the arrival chord). `previous` — the chord before
    `first`, when known — unlocks the descending-scale exemption of (g)."""
    violations = []
    first_pitches = dict(zip(VOICES, first.pitches()))
    second_pitches = dict(zip(VOICES, second.pitches()))
    same_chord = (
        first.roman is not None
        and second.roman is not None
        and first.roman == second.roman
    )

    # (h) parallels, (i) exposed fifth/octave in the extreme parts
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
                    _violation("KIT-PAR-5", f"Parallel fifths between {lower} and {upper}", index, pair)
                )
            if quartet.parallelUnisonOrOctave():
                violations.append(
                    _violation("KIT-PAR-8", f"Parallel octaves between {lower} and {upper}", index, pair)
                )
    soprano_move = semitones_between(first_pitches["soprano"], second_pitches["soprano"])
    bass_move = semitones_between(first_pitches["bass"], second_pitches["bass"])
    arrival = semitones_between(second_pitches["bass"], second_pitches["soprano"]) % 12
    if arrival in (7, 0) and soprano_move * bass_move > 0:  # similar motion into 5th/8ve
        which = "fifth" if arrival == 7 else "octave"
        first_parts = _roman_parts(first.roman)
        second_parts = _roman_parts(second.roman)
        degrees = {
            parts[0] for parts in (first_parts, second_parts) if parts is not None
        }
        # ch. IV §4: the fifth reached from IIa to Va is generally allowed —
        # the book's one licence, even for a leaping soprano
        allowed_ii_v = (
            first_parts == (2, "") and second_parts == (5, "") and arrival == 7
        )
        if not allowed_ii_v:
            if abs(soprano_move) > 2:  # the soprano leaps — an error
                violations.append(
                    _violation("KIT-EXPOSED", f"Exposed {which}: outer voices leap in similar motion", index, ("bass", "soprano"))
                )
            elif degrees & _SECONDARY_DEGREES:
                # ch. IV §4: even by step it is inadvisable at a secondary triad
                violations.append(
                    _violation("KIT-EXPOSED-2ND", f"Outer voices reach a {which} in similar motion at a secondary triad", index, ("bass", "soprano"))
                )

    # ch. IV §5: IIa to Ia, both in root position, is the one really bad move
    first_parts = _roman_parts(first.roman)
    second_parts = _roman_parts(second.roman)
    if (
        first_parts == (2, "")
        and second_parts == (1, "")
    ):
        violations.append(_violation("KIT-II-I", "IIa proceeds to Ia", index))

    # ch. V §15: VIIb must not proceed to Va
    if first_parts == (7, "6") and second_parts == (5, ""):
        violations.append(_violation("KIT-VIIB-V", "VIIb proceeds to Va", index))

    # ch. XIII: the diminished/augmented fifth over the bass of a
    # ROOT-POSITION TRIAD is prepared on the way in and resolves by step on
    # the way out. Inversions of seventh chords also put a d5 over the bass
    # (V6/5) but keep their own, freer ch. XII discipline — so the check is
    # scoped to chords whose figure is empty (or whose roman, like III+,
    # carries no figure at all).
    second_is_plain = second_parts is None or second_parts[1] == ""
    first_is_plain = first_parts is None or first_parts[1] == ""
    for voice in ("tenor", "alto", "soprano"):
        if second_is_plain:
            arriving = m21_interval.Interval(
                m21_pitch.Pitch(second_pitches["bass"]),
                m21_pitch.Pitch(second_pitches[voice]),
            ).simpleName
            if arriving == "d5" and first_pitches[voice] != second_pitches[voice]:
                violations.append(
                    _violation("KIT-DIM5-PREP", f"The diminished fifth in the {voice} is not prepared", index, (voice,))
                )
            if arriving == "A5" and first_pitches[voice] != second_pitches[voice]:
                violations.append(
                    _violation("KIT-AUG5-PREP", f"The augmented fifth in the {voice} is not prepared", index, (voice,))
                )
        if first_is_plain:
            leaving = m21_interval.Interval(
                m21_pitch.Pitch(first_pitches["bass"]),
                m21_pitch.Pitch(first_pitches[voice]),
            ).simpleName
            move = semitones_between(first_pitches[voice], second_pitches[voice])
            if leaving == "d5" and move not in (-1, -2):
                violations.append(
                    _violation("KIT-DIM5-RES", f"The diminished fifth in the {voice} does not fall by step", index, (voice,))
                )
            if leaving == "A5" and move not in (1, 2):
                violations.append(
                    _violation("KIT-AUG5-RES", f"The augmented fifth in the {voice} does not rise by step", index, (voice,))
                )

    # ch. XIV §1: the root-position mediant of the major key keeps a common
    # tone with its neighbours — falling to IVa (the descending scale) exempt
    if not is_minor(key):
        mediant_first = first_parts == (3, "")
        mediant_second = second_parts == (3, "")
        if mediant_first or mediant_second:
            common_tone = {pitch_class(p) for p in first.pitches()} & {
                pitch_class(p) for p in second.pitches()
            }
            descending_exception = mediant_first and second_parts == (4, "")
            if not common_tone and not descending_exception:
                violations.append(
                    _violation("KIT-III", "The mediant stands beside a chord with no common tone", index)
                )

    # ch. XII: the seventh of a dominant-seventh chord falls one step —
    # except in the second inversion, where it may rise in parallels with
    # a rising bass (the passing 4/3)
    _SEVENTH_FIGURES = ("7", "6/5", "4/3", "2")
    if first_parts is not None and first_parts[1] in _SEVENTH_FIGURES:
        seventh_pc = chord_tones(first_parts[0], key, seventh=True)[0][3]
        bass_move = semitones_between(first_pitches["bass"], second_pitches["bass"])
        for voice in VOICES:
            if pitch_class(first_pitches[voice]) != seventh_pc:
                continue
            move = semitones_between(first_pitches[voice], second_pitches[voice])
            rising_in_parallels = (
                first_parts[1] == "4/3"
                and move in (1, 2)
                and bass_move in (1, 2)
            )
            if move not in (-1, -2) and not rising_in_parallels:
                violations.append(
                    _violation("KIT-7-RESOLVE", f"The seventh in the {voice} does not fall by step", index, (voice,))
                )

    # ch. XII §2 and §6(h): interval-pair motion around the seventh chord
    for i, upper in enumerate(VOICES):
        for lower in VOICES[:i]:
            first_interval = m21_interval.Interval(
                m21_pitch.Pitch(first_pitches[lower]),
                m21_pitch.Pitch(first_pitches[upper]),
            ).generic.simpleUndirected
            second_interval = m21_interval.Interval(
                m21_pitch.Pitch(second_pitches[lower]),
                m21_pitch.Pitch(second_pitches[upper]),
            ).generic.simpleUndirected
            lower_move = semitones_between(first_pitches[lower], second_pitches[lower])
            upper_move = semitones_between(first_pitches[upper], second_pitches[upper])
            similar = lower_move * upper_move > 0
            if first_interval == 7 and second_interval in (1, 8) and similar:
                violations.append(
                    _violation("KIT-7-OCT", f"{lower} and {upper} move in similar motion from a seventh to an octave", index, (lower, upper))
                )
            if (
                similar
                and second_parts is not None
                and second_parts[1] in _SEVENTH_FIGURES
                and second_interval == 2
            ):
                arrival_seventh_pc = chord_tones(
                    second_parts[0], key, seventh=True
                )[0][3]
                arrival_root_pc = chord_tones(second_parts[0], key, seventh=True)[0][0]
                if (
                    pitch_class(second_pitches[lower]) == arrival_root_pc
                    and pitch_class(second_pitches[upper]) == arrival_seventh_pc
                ):
                    violations.append(
                        _violation("KIT-7-9TH", f"{lower} and {upper} approach the ninth in similar motion", index, (lower, upper))
                    )

    # ch. V §14: a first inversion in a connection whose bass leaps a 4th/5th
    has_sixth = "6" in {
        parts[1] for parts in (first_parts, second_parts) if parts is not None
    }
    if has_sixth and not same_chord:
        bass_leap = _generic_leap(first_pitches["bass"], second_pitches["bass"])
        if abs(bass_leap.generic.directed) in (4, 5):
            violations.append(
                _violation("KIT-6-LEAP", "Bass leaps a fourth or fifth at a first inversion", index, ("bass",))
            )

    # ch. V §10: perfect and diminished fifths in parallel motion — allowed
    # only between upper parts when the lower of the pair steps a semitone
    for i, upper in enumerate(VOICES):
        for lower in VOICES[:i]:
            names = tuple(
                m21_interval.Interval(
                    m21_pitch.Pitch(pitches[lower]), m21_pitch.Pitch(pitches[upper])
                ).simpleName
                for pitches in (first_pitches, second_pitches)
            )
            if set(names) != {"P5", "d5"}:
                continue
            lower_move = semitones_between(first_pitches[lower], second_pitches[lower])
            upper_move = semitones_between(first_pitches[upper], second_pitches[upper])
            if lower_move * upper_move <= 0:  # not parallel motion
                continue
            if lower != "bass" and abs(lower_move) == 1:
                continue  # the book's licence: Ib-VIIb style, semitone below
            violations.append(
                _violation("KIT-5-D5", f"Perfect and diminished fifths between {lower} and {upper}", index, (lower, upper))
            )

    # ch. VII §§3-4: in a minor key the two forms of the sixth (or seventh)
    # degree must not meet in consecutive chords, and the raised sixth (or
    # the flattened seventh) must not stand in two chords running
    if is_minor(key) and not same_chord:
        tonic_pc = pitch_class(key[0].upper() + key[1:])
        first_pcs = {pitch_class(p) for p in first.pitches()}
        second_pcs = {pitch_class(p) for p in second.pitches()}
        minor_sixth = (tonic_pc + 8) % 12
        major_sixth = (tonic_pc + 9) % 12
        minor_seventh = (tonic_pc + 10) % 12
        major_seventh = (tonic_pc + 11) % 12
        clashes = (
            (minor_sixth, major_sixth, "minor and major sixth in consecutive chords"),
            (major_sixth, minor_sixth, "major and minor sixth in consecutive chords"),
            (minor_seventh, major_seventh, "minor and major seventh in consecutive chords"),
            (major_seventh, minor_seventh, "major and minor seventh in consecutive chords"),
            (major_sixth, major_sixth, "the raised sixth in two chords running"),
            (minor_seventh, minor_seventh, "the flattened seventh in two chords running"),
        )
        for in_first, in_second, message in clashes:
            if in_first in first_pcs and in_second in second_pcs:
                violations.append(_violation("KIT-CROSS-REL", message, index))
                break

    # ch. IV §2: consecutive major thirds a whole tone apart (F-B tritone relation)
    for i, upper in enumerate(VOICES):
        for lower in VOICES[:i]:
            first_third = semitones_between(first_pitches[lower], first_pitches[upper]) % 12
            second_third = semitones_between(second_pitches[lower], second_pitches[upper]) % 12
            if (
                first_third == 4
                and second_third == 4
                and abs(semitones_between(first_pitches[lower], second_pitches[lower])) == 2
                and abs(semitones_between(first_pitches[upper], second_pitches[upper])) == 2
            ):
                violations.append(
                    _violation("KIT-TRITONE-STEP", f"{lower} and {upper} move by a tone in consecutive major thirds", index, (lower, upper))
                )

    # (c) overlap — exempt between positions of the same chord
    if not same_chord:
        for lower, upper in zip(VOICES, VOICES[1:]):
            if semitones_between(second_pitches[lower], first_pitches[upper]) < 0:
                violations.append(
                    _violation("KIT-OVERLAP", f"{lower} arrives above where {upper} was", index, (lower, upper))
                )
            if semitones_between(second_pitches[upper], first_pitches[lower]) > 0:
                violations.append(
                    _violation("KIT-OVERLAP", f"{upper} arrives below where {lower} was", index, (lower, upper))
                )

    # (a) common tone kept in the same part
    common = {pitch_class(p) for p in first.pitches()} & {
        pitch_class(p) for p in second.pitches()
    }
    held = {
        pitch_class(first_pitches[v])
        for v in VOICES
        if first_pitches[v] == second_pitches[v]
    }
    if common - held:
        violations.append(
            _violation("KIT-COMMON-TONE", "Common tone not kept in the same part", index)
        )

    # per-voice leap rules: (b), (d), (e), and the strict core of (g)
    ln = _leading_tone_pc(key)
    for voice in VOICES:
        leap = _generic_leap(first_pitches[voice], second_pitches[voice])
        size = abs(leap.generic.directed)
        if size == 7 or size > 8:
            violations.append(
                _violation("KIT-LEAP-7TH", f"{voice} leaps a {leap.niceName.lower()}", index, (voice,))
            )
        if leap.name == "A4":
            violations.append(
                _violation("KIT-AUG4", f"{voice} leaps an augmented fourth", index, (voice,))
            )
        if leap.name == "A2":
            violations.append(
                _violation("KIT-AUG2", f"{voice} moves by an augmented second", index, (voice,))
            )
        if voice != "bass" and not same_chord and abs(leap.semitones) > 7:
            violations.append(
                _violation("KIT-NEAREST", f"{voice} leaps beyond a fifth", index, (voice,))
            )

        if pitch_class(first_pitches[voice]) == ln and not same_chord:
            move = semitones_between(first_pitches[voice], second_pitches[voice])
            came_down_the_scale = (
                previous is not None
                and semitones_between(
                    first_pitches[voice], dict(zip(VOICES, previous.pitches()))[voice]
                )
                in (1, 2)
                and move in (-1, -2)
            )
            # move == 0: the leading note held as a common tone (e.g. its
            # preparation as the augmented fifth of III+, ch. XIII §4) —
            # the duty to rise applies when the note leaves its pitch
            if move not in (0, 1) and not came_down_the_scale:
                violations.append(
                    _violation("KIT-LN-RISE", f"Leading note in {voice} does not rise", index, (voice,))
                )
    return violations


def _context_checks(progression: Progression) -> list[Violation]:
    """Rules that need three consecutive chords: the return after a
    diminished-fifth leap (e), the approach/quit of an octave leap (f), and
    a compound interval outlined with one note between (d)."""
    violations = []
    chords = progression.chords
    for i in range(len(chords) - 1):
        for voice_index, voice in enumerate(VOICES):
            here = chords[i].pitches()[voice_index]
            there = chords[i + 1].pitches()[voice_index]
            leap = _generic_leap(here, there)
            after = (
                chords[i + 2].pitches()[voice_index] if i + 2 < len(chords) else None
            )
            before = chords[i - 1].pitches()[voice_index] if i > 0 else None

            def _inside(pitch: str) -> bool:
                low, high = sorted((here, there), key=lambda p: m21_pitch.Pitch(p).ps)
                return (
                    semitones_between(low, pitch) > 0
                    and semitones_between(pitch, high) > 0
                )

            if leap.name == "d5" and after is not None and not _inside(after):
                violations.append(
                    _violation("KIT-AUG4", f"{voice} leaps a diminished fifth without returning inside it", i + 1, (voice,))
                )
            if leap.name == "P8":
                if (before is not None and not _inside(before)) or (
                    after is not None and not _inside(after)
                ):
                    violations.append(
                        _violation("KIT-8VE-LEAP", f"{voice}'s octave leap is not approached and quitted inside the interval", i + 1, (voice,))
                    )
            if after is not None:
                first_move = leap.semitones
                second_move = semitones_between(there, after)
                if (
                    first_move * second_move > 0
                    and abs(first_move) > 2
                    and abs(second_move) > 2
                    and abs(semitones_between(here, after)) > 12
                ):
                    violations.append(
                        _violation("KIT-LEAP-7TH", f"{voice} outlines a compound interval with one note between", i + 2, (voice,))
                    )
    return violations


def check_progression(progression: Progression) -> list[Violation]:
    violations = []
    for i, chord in enumerate(progression.chords):
        violations += check_chord(chord, progression.key, i)
    for i in range(len(progression.chords) - 1):
        violations += check_connection(
            progression.chords[i],
            progression.chords[i + 1],
            progression.key,
            i + 1,
            previous=progression.chords[i - 1] if i > 0 else None,
        )
    violations += _context_checks(progression)
    violations += check_six_four(progression)
    return violations


def check_six_four(progression: Progression) -> list[Violation]:
    """The ch. X classification: every six-four must be cadential, passing,
    auxiliary, or arpeggio; the cadential kind resolves 6-5 and 4-3 over a
    doubled, honestly-approached bass."""
    violations = []
    chords = progression.chords
    key = progression.key
    tonic_pc = pitch_class(key[0].upper() + key[1:])
    for i, chord in enumerate(chords):
        parts = _roman_parts(chord.roman)
        if parts is None or parts[1] != "6/4":
            continue
        pitches = dict(zip(VOICES, chord.pitches()))
        previous = chords[i - 1] if i > 0 else None
        following = chords[i + 1] if i + 1 < len(chords) else None
        prev_parts = _roman_parts(previous.roman) if previous else None
        next_parts = _roman_parts(following.roman) if following else None

        bass_degree_pc = pitch_class(pitches["bass"])
        cadential_bass = bass_degree_pc in (tonic_pc, (tonic_pc + 7) % 12)
        is_cadential = (
            following is not None
            and next_parts is not None
            and next_parts[1] == ""
            and pitch_class(following.pitches()[0]) == bass_degree_pc
            and cadential_bass
        )
        if is_cadential:
            next_pitches = dict(zip(VOICES, following.pitches()))
            for voice in ("tenor", "alto", "soprano"):
                above = _generic_leap(pitches["bass"], pitches[voice])
                interval_class = abs(above.generic.simpleUndirected)
                move = semitones_between(pitches[voice], next_pitches[voice])
                if interval_class == 6 and not -2 <= move <= -1:
                    violations.append(
                        _violation("KIT-64-CAD", f"The sixth in the {voice} does not fall to the fifth", i, (voice,))
                    )
                if interval_class == 4 and not -2 <= move <= -1:
                    violations.append(
                        _violation("KIT-64-CAD", f"The fourth in the {voice} does not fall to the third", i, (voice,))
                    )
            for spot, label in ((chord, "six-four"), (following, "resolution")):
                doubled = sum(
                    1
                    for p in spot.pitches()
                    if pitch_class(p) == bass_degree_pc
                )
                if doubled < 2:
                    violations.append(
                        _violation("KIT-64-CAD", f"The bass note is not doubled in the {label}", i)
                    )
            if (
                previous is not None
                and prev_parts is not None
                and prev_parts[1] in ("6", "6/4")
                and prev_parts[0] != parts[0]
                and abs(
                    semitones_between(previous.pitches()[0], pitches["bass"])
                )
                > 2
            ):
                violations.append(
                    _violation("KIT-64-APPROACH", "Cadential six-four approached by leap from an inversion of another chord", i)
                )
            continue

        outer_same = (
            previous is not None
            and following is not None
            and prev_parts is not None
            and next_parts is not None
            and prev_parts[0] == next_parts[0]
        )
        is_passing = (
            outer_same
            and {prev_parts[1], next_parts[1]} == {"", "6"}
            and 0
            < abs(semitones_between(previous.pitches()[0], pitches["bass"]))
            <= 2
            and 0
            < abs(semitones_between(pitches["bass"], following.pitches()[0]))
            <= 2
        )
        is_auxiliary = (
            outer_same
            and prev_parts[1] == ""
            and next_parts[1] == ""
            and previous.pitches()[0] == pitches["bass"]
            and following.pitches()[0] == pitches["bass"]
        )
        is_arpeggio = (
            previous is not None
            and prev_parts is not None
            and prev_parts[0] == parts[0]
            and prev_parts[1] in ("", "6")
            and (
                following is None
                or (
                    next_parts is not None
                    and (
                        next_parts[0] == parts[0]  # on within the same chord
                        or (
                            next_parts[1] in ("", "6")
                            and abs(
                                semitones_between(
                                    pitches["bass"], following.pitches()[0]
                                )
                            )
                            <= 2
                        )
                    )
                )
            )
        )
        if not (is_passing or is_auxiliary or is_arpeggio):
            violations.append(
                _violation("KIT-64-USE", "Six-four outside its classified uses (cadential, passing, auxiliary, arpeggio)", i)
            )
    return violations


def check_passing_note(
    first: FourPartChord,
    second: FourPartChord,
    voice: str,
    passing: str,
    key: str,
    index: int = 1,
) -> list[Violation]:
    """Rules for one unaccented passing note in `voice`, sounding between
    `first` (whose other tones hold against it) and `second` (ch. VIII)."""
    violations = []
    first_pitches = dict(zip(VOICES, first.pitches()))
    second_pitches = dict(zip(VOICES, second.pitches()))

    into = _generic_leap(first_pitches[voice], passing)
    out_of = _generic_leap(passing, second_pitches[voice])
    same_direction = into.semitones * out_of.semitones > 0
    both_steps = (
        abs(into.generic.directed) == 2 and abs(out_of.generic.directed) == 2
    )
    if not (both_steps and same_direction):
        violations.append(
            _violation("KIT-PASS-STEP", f"The passing note in the {voice} does not fill a third by step", index, (voice,))
        )
    for leap in (into, out_of):
        if leap.name == "A2":
            violations.append(
                _violation("KIT-AUG2", f"The passing note in the {voice} moves by an augmented second", index, (voice,))
            )

    # §7: the passing tone against a held part, then the arrival against
    # that part's next tone, must not spell successive fifths or octaves
    for other in VOICES:
        if other == voice:
            continue
        during = m21_interval.Interval(
            m21_pitch.Pitch(first_pitches[other]), m21_pitch.Pitch(passing)
        ).simpleName
        after = m21_interval.Interval(
            m21_pitch.Pitch(second_pitches[other]),
            m21_pitch.Pitch(second_pitches[voice]),
        ).simpleName
        if during == after and during in ("P5", "P8", "P1"):
            violations.append(
                _violation("KIT-PASS-5", f"The passing note makes consecutive {'fifths' if during == 'P5' else 'octaves'} with the {other}", index, (other, voice))
            )
    return violations


def check_auxiliary(
    chord: FourPartChord,
    voice: str,
    auxiliary: str,
    key: str,
    index: int = 0,
) -> list[Violation]:
    """Rules for one auxiliary note: `auxiliary` is taken by step in `voice`
    between two statements of that voice's written tone (ch. XV)."""
    violations = []
    pitches = dict(zip(VOICES, chord.pitches()))
    tone = pitches[voice]

    step = _generic_leap(tone, auxiliary)
    if step.name == "A2":
        violations.append(
            _violation("KIT-AUG2", f"The auxiliary in the {voice} lies an augmented second away", index, (voice,))
        )
        return violations
    if abs(step.generic.directed) != 2 or abs(step.semitones) > 2:
        violations.append(
            _violation("KIT-AUX-RETURN", f"The auxiliary in the {voice} is not a step from its harmony note", index, (voice,))
        )
        return violations

    above = step.semitones > 0
    tonic = key[0].upper() + key[1:]
    if above:
        # upper auxiliaries are diatonic; in minor the harmonic scale plus
        # the minor seventh (where the raised form would gape)
        if is_minor(key):
            scale_pcs = {
                (pitch_class(tonic) + offset) % 12
                for offset in (0, 2, 3, 5, 7, 8, 10, 11)
            }
        else:
            scale_pcs = {
                (pitch_class(tonic) + offset) % 12
                for offset in (0, 2, 4, 5, 7, 9, 11)
            }
        if pitch_class(auxiliary) not in scale_pcs:
            violations.append(
                _violation("KIT-AUX-UP", f"The upper auxiliary in the {voice} is not diatonic", index, (voice,))
            )
        return violations

    # lower auxiliaries: distance depends on the chord factor decorated
    parts = _roman_parts(chord.roman)
    if parts is None:
        return violations
    pcs, _ = chord_tones(parts[0], key)
    root_pc, third_pc, fifth_pc = pcs[0], pcs[1], pcs[2]
    minor_third = (third_pc - root_pc) % 12 == 3
    distance = abs(step.semitones)
    tone_pc = pitch_class(tone)
    if tone_pc == root_pc and distance != 1:
        violations.append(
            _violation("KIT-AUX-LOW", "The auxiliary below the root must lie a semitone away", index, (voice,))
        )
    elif tone_pc == fifth_pc:
        semitone_only = not minor_third or parts[0] == 4
        if semitone_only and distance != 1:
            violations.append(
                _violation("KIT-AUX-LOW", "The auxiliary below the fifth must lie a semitone away", index, (voice,))
            )
    return violations


def check_accented_passing(
    chord: FourPartChord,
    voice: str,
    accented: str,
    key: str,
    index: int = 0,
) -> list[Violation]:
    """Rules for an accented passing note: `accented` is struck in `voice`
    together with the other parts of `chord`, then resolves onto that
    voice's written tone (ch. XI §§1-2)."""
    violations = []
    pitches = dict(zip(VOICES, chord.pitches()))
    resolution = pitches[voice]

    step = _generic_leap(accented, resolution)
    if abs(step.generic.directed) != 2:
        violations.append(
            _violation("KIT-APN-STEP", f"The accented passing note in the {voice} does not resolve by step", index, (voice,))
        )
    if step.name == "A2":
        violations.append(
            _violation("KIT-AUG2", f"The accented passing note in the {voice} resolves by an augmented second", index, (voice,))
        )

    # §2: the resolution tone must not sound in another part while the
    # discord strikes — unless that part is the bass
    for other in VOICES:
        if other == voice or other == "bass":
            continue
        if pitch_class(pitches[other]) == pitch_class(resolution):
            violations.append(
                _violation("KIT-APN-STRIKE", f"The resolution tone already sounds in the {other}", index, (other, voice))
            )

    # §2: the fourth of the chord struck while its third sounds is harsh
    parts = _roman_parts(chord.roman)
    if parts is not None:
        pcs, _ = chord_tones(parts[0], key)
        root_pc, third_pc = pcs[0], pcs[1]
        if pitch_class(accented) == (root_pc + 5) % 12 and any(
            pitch_class(pitches[v]) == third_pc for v in VOICES
        ):
            violations.append(
                _violation("KIT-APN-43", "The fourth is struck against the third of the chord", index, (voice,))
            )
    return violations
