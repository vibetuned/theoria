"""Kitson's rules from Elementary Harmony, Part II, as checkable functions,
layered over the Part I rule set (`theoria.rules.kitson`): every Part I rule
still holds, with the licences ch. I of Part II grants — the seventh of a
diatonic seventh chord falls even when it is the leading note, it may be held
into the cadential six-four, and a sequence may double the leading note.
Citations give printed pages of the 1920 Oxford edition (scan page − 3).

Ch. II widens ch. I for its catalogued "particular uses" (`_PARTICULAR_USES`):
the added sixth (II7b resolving to Ia with the seventh standing still), the
freed resolutions IV7-V, VI7-V7, VII7-V7/I, and the borrowed diminished
seventh in the tonic major. In those uses the seventh may enter unprepared
(§3) — generators opt in with `free_sevenths=True` — and the quitted bass
must move by step or stand still (p. 20).
"""

from __future__ import annotations

from theoria.core import FourPartChord, Progression
from theoria.core.harmony import chord_tones, diatonic_seventh_tones, is_minor
from theoria.core.pitches import pitch_class, semitones_between
from theoria.rules import kitson as part1
from theoria.rules.model import (
    ELEMENTARY_HARMONY_1920_PART2,
    Citation,
    Rule,
    Severity,
    Violation,
)
from theoria.rules.schoenberg import _roman_parts

VOICES = ("bass", "tenor", "alto", "soprano")
_SEVENTH_FIGURES = ("7", "6/5", "4/3", "2")


def _cite(pages: str, note: str | None = None) -> Citation:
    return Citation(source=ELEMENTARY_HARMONY_1920_PART2, pages=pages, note=note)


RULES: dict[str, Rule] = {
    rule.rule_id: rule
    for rule in (
        Rule(
            rule_id="KIT2-7-PREP",
            title="Diatonic seventh not prepared",
            severity=Severity.ERROR,
            citation=_cite("7", "ch. I §2(a): the discord of the seventh must be prepared by occurring in the same part in the previous chord."),
        ),
        Rule(
            rule_id="KIT2-7-THIRD",
            title="Diatonic seventh does not resolve one step down onto the third of the next chord",
            severity=Severity.ERROR,
            citation=_cite("7", "ch. I §2(b): the discord must resolve one step downwards into a chord of which such resolution is the third; §10: it may first be held into the cadential six-four as the fourth from the bass."),
        ),
        Rule(
            rule_id="KIT2-7-64",
            title="Diatonic seventh in second inversion",
            severity=Severity.WARNING,
            citation=_cite("8", "ch. I §5: second inversions are rare, because of the difficulty of satisfactory approach — the beginner is recommended to leave them alone."),
        ),
        Rule(
            rule_id="KIT2-MINOR-7",
            title="Minor-key diatonic seventh outside II7, VI7, and the diminished seventh",
            severity=Severity.WARNING,
            citation=_cite("9", "ch. I §9: sevenths involving the leading note are practically useless, the flattened form is not for elementary work — II7 and VI7 are the only diatonic sevenths considered (ch. II §2(c) later admits the diminished seventh)."),
        ),
        Rule(
            rule_id="KIT2-7-BASS",
            title="Bass quits a freed seventh by leap",
            severity=Severity.ERROR,
            citation=_cite("20", "ch. II §2: in all these particular uses a correct bass will move by step or remain stationary in quitting the chord of the seventh."),
        ),
        Rule(
            rule_id="KIT2-7-ABOVE",
            title="Seventh sounded below the root in a first inversion",
            severity=Severity.WARNING,
            citation=_cite("18-19", "ch. II §2(a), (c): in the first inversion of IV7 (and of VII7 in the major key) the seventh should be sounded above the root, else the effect is unpleasant."),
        ),
        Rule(
            rule_id="KIT2-CHG-PAIR",
            title="Changing notes not one above and one below the harmony note",
            severity=Severity.ERROR,
            citation=_cite("24", "ch. III §1: two statements of the same harmony note may be separated by the unessential notes a step above and below, in either order."),
        ),
        Rule(
            rule_id="KIT2-ANT",
            title="Anticipation does not sound the coming harmony note",
            severity=Severity.ERROR,
            citation=_cite("28", "ch. III §9: when two harmony notes are a step apart, the second may be anticipated over the harmony of the first — the anticipation IS the coming note."),
        ),
        Rule(
            rule_id="KIT2-ANT-TOP",
            title="Anticipation outside the top part",
            severity=Severity.WARNING,
            citation=_cite("28", "ch. III §9: generally used in the top part, or in the top part combined with another."),
        ),
        Rule(
            rule_id="KIT2-CHROM",
            title="Chromatic passing note does not proceed by semitones to a harmony note",
            severity=Severity.ERROR,
            citation=_cite("28-29", "ch. III §11: once a chromatic passing note is introduced, the part must proceed in semitones till a harmony note is reached."),
        ),
        Rule(
            rule_id="KIT2-CHROM-3RD",
            title="Chromatic note a semitone below the chord's major third",
            severity=Severity.WARNING,
            citation=_cite("28", "ch. III §11: care must be taken that the chromatic semitone below the major third (passing, appoggiatura, or auxiliary) has not the effect of being the minor third."),
        ),
        Rule(
            rule_id="KIT2-FALSE-REL",
            title="False relation: a chromatic alteration changes voice",
            severity=Severity.ERROR,
            citation=_cite("41-42", "ch. IV §14: the chromatically altered third (or any altered note) must occur in the same part; adding a minor seventh to a major chord creates no false relation."),
        ),
        Rule(
            rule_id="KIT2-MOD-FOREIGN",
            title="The new key's confirmation carries no foreign note",
            severity=Severity.ERROR,
            citation=_cite("34", "ch. IV §1: a new key is established when its dominant is followed by its tonic, provided either contains a note foreign to the key quitted."),
        ),
        Rule(
            rule_id="KIT2-MOD-PIVOT",
            title="Pivot chord is a tonic or the new dominant",
            severity=Severity.WARNING,
            citation=_cite("35-36", "ch. IV §§4, 6: the pivot ideally has the dual relation, being neither the tonic of the first key nor the tonic or dominant of the second — except the forced cases of §6."),
        ),
        Rule(
            rule_id="KIT2-TRANS-NOTE",
            title="Transition without a common note",
            severity=Severity.ERROR,
            citation=_cite("39", "ch. IV §11: in a transition there is no common chord — the connecting link is a common note, kept in its part."),
        ),
        Rule(
            rule_id="KIT2-SUS-PREP",
            title="Suspension not prepared",
            severity=Severity.ERROR,
            citation=_cite("53", "ch. VI §§1-2: the suspended note must stand in the same part in the previous chord — a part that would fall one step retards its motion."),
        ),
        Rule(
            rule_id="KIT2-SUS-STEP",
            title="Suspension does not resolve one step downwards",
            severity=Severity.ERROR,
            citation=_cite("53", "ch. VI §2: the retarded part moves to its note after the rest of the chord has struck — one step down (§11 whitelists the upward exceptions)."),
        ),
        Rule(
            rule_id="KIT2-SUS-STRIKE",
            title="Suspension struck against its note of resolution",
            severity=Severity.ERROR,
            citation=_cite("54", "ch. VI §6: the discord must not be sounded against its note of resolution, except when the resolution is in the bass."),
        ),
        Rule(
            rule_id="KIT2-SUS-ACCENT",
            title="Suspension not on a stronger accent than its resolution",
            severity=Severity.ERROR,
            citation=_cite("54", "ch. VI §7: the discord must fall on a stronger accent than its resolution."),
        ),
        Rule(
            rule_id="KIT2-SUS-PAR",
            title="Consecutives hidden behind a suspension",
            severity=Severity.ERROR,
            citation=_cite("54-55", "ch. VI §8: suspensions do not remove consecutive fifths or octaves — the underlying progression must stand on its own."),
        ),
        Rule(
            rule_id="KIT2-SUS-UP",
            title="Upward suspension outside the 7-8 whitelist",
            severity=Severity.ERROR,
            citation=_cite("56", "ch. VI §11: upward resolution (retardation) only where the suspended note lies a semitone below its resolution — 7-8 with the MAJOR seventh (and its first inversion, incl. the minor-key form); never in the bass."),
        ),
        Rule(
            rule_id="KIT2-SUS-BASS",
            title="Bass suspension outside 5/2 and 4/2",
            severity=Severity.ERROR,
            citation=_cite("55", "ch. VI §9: the only satisfactory bass suspensions are 5/2 and 4/2 (5/2 much the better); no upper part may sound the note of resolution."),
        ),
        Rule(
            rule_id="KIT2-9-FIVE",
            title="Dominant ninth with its fifth present in four parts",
            severity=Severity.ERROR,
            citation=_cite("70", "ch. VII §2 (Ex. 86): in four parts the fifth of the true dominant ninth is omitted."),
        ),
        Rule(
            rule_id="KIT2-9-ABOVE",
            title="Major ninth sounded below the third",
            severity=Severity.ERROR,
            citation=_cite("69-70", "ch. VII §2: the major ninth must be sounded above the third."),
        ),
        Rule(
            rule_id="KIT2-9-RES",
            title="The ninth does not fall one step",
            severity=Severity.ERROR,
            citation=_cite("69-70", "ch. VII §§1-2: the ninth resolves one step downwards — over sustained dominant harmony as an embellishment, or onto a different chord as the true ninth."),
        ),
        Rule(
            rule_id="KIT2-9-8VE",
            title="Two parts in similar motion from a ninth to an octave",
            severity=Severity.ERROR,
            citation=_cite("71", "ch. VII §6: no two parts may proceed in similar motion from 7 to 8 or from 9 to 8."),
        ),
        Rule(
            rule_id="KIT2-11",
            title="The eleventh treated as a chord",
            severity=Severity.ERROR,
            citation=_cite("75", "ch. VIII §1: there is no chord of the dominant eleventh — the fourth over dominant harmony is always a suspension or appoggiatura, and the third is never struck against it."),
        ),
        Rule(
            rule_id="KIT2-13-ABOVE",
            title="Thirteenth sounded below the seventh",
            severity=Severity.ERROR,
            citation=_cite("76", "ch. VIII §2: the thirteenth must not be sounded below the seventh — the effect is ugly."),
        ),
        Rule(
            rule_id="KIT2-13-SEVENTH",
            title="Dominant thirteenth without the seventh",
            severity=Severity.ERROR,
            citation=_cite("80", "ch. VIII §8: a true dominant discord should contain the seventh."),
        ),
        Rule(
            rule_id="KIT2-13-RES",
            title="Thirteenth neither falls to the fifth, leaps to the tonic root, nor holds as a common tone",
            severity=Severity.ERROR,
            citation=_cite("76-78", "ch. VIII §§2-4: as decoration the thirteenth falls one step to the fifth while the harmony stands; as a true chord it leaps down direct to the tonic root; it may also remain as a common tone of the next chord."),
        ),
        Rule(
            rule_id="KIT2-PERIOD-P1",
            title="Modulation in the first phrase",
            severity=Severity.ERROR,
            citation=_cite("47", "ch. V §2(a): establish the tonic first — no modulation in the first phrase."),
        ),
        Rule(
            rule_id="KIT2-PERIOD-P2",
            title="Second phrase closes on the flat side",
            severity=Severity.ERROR,
            citation=_cite("47", "ch. V §2(b): the second phrase ends with a full close in a key not on the flat side of the tonic."),
        ),
        Rule(
            rule_id="KIT2-PERIOD-FLAT",
            title="Flat-side key outside the third phrase",
            severity=Severity.WARNING,
            citation=_cite("47", "ch. V §2(c): the third phrase — often two sequential sub-sections — is the place for flat-side modulation."),
        ),
        Rule(
            rule_id="KIT2-PERIOD-HOME",
            title="Final phrase does not re-establish the tonic",
            severity=Severity.ERROR,
            citation=_cite("47", "ch. V §2(d): the fourth phrase may open with modulation but must give time to re-establish the tonic gradually."),
        ),
    )
}


def _signature_sharps(key: str) -> int:
    from music21 import key as m21_key

    return m21_key.Key(key).sharps


def flat_side(target: str, home: str) -> bool:
    """True when `target` lies on the flat (subdominant) side of `home` —
    its signature carries fewer sharps; relatives share a signature and
    sit on neither side."""
    return _signature_sharps(target) < _signature_sharps(home)


def check_period_scheme(scheme: list, home: str) -> list[Violation]:
    """ch. V §2: the modulation scheme of a 16-bar period, one entry per
    phrase — `scheme[2]` may be a list of keys (the sequential
    sub-sections). Checks the phrase disciplines, not the notes."""
    violations = []
    phrase1, phrase2, phrase3, phrase4 = scheme
    if phrase1 != home:
        violations.append(
            _violation("KIT2-PERIOD-P1", f"The first phrase leaves {home}", 0)
        )
    if flat_side(phrase2, home):
        violations.append(
            _violation("KIT2-PERIOD-P2", f"{phrase2} lies on the flat side of {home}", 1)
        )
    if phrase4 != home:
        violations.append(
            _violation("KIT2-PERIOD-HOME", f"The final phrase settles in {phrase4}, not {home}", 3)
        )
    return violations

# ch. II's catalogue of particular uses: (degree, figure) of the seventh
# chord → the resolutions it may take. Inside a use the seventh enters free
# (§3) and needs no fifth-fall; the added-sixth chords (first two rows, §1)
# even let the seventh stand still. (1, "6/4") rows are the six-four
# decorating the resolution chord's bass — the discord holds through it.
_PARTICULAR_USES = {
    (2, "6/5"): {(1, "")},  # the chord of the added sixth (§1)
    (6, "6/5"): {(5, "")},  # the same procedure on VI7b (§1; minor: raised 6th)
    (4, "7"): {(5, ""), (1, "6/4")},  # IV7 to V, plain or decorated (§2a)
    (4, "6/5"): {(5, ""), (1, "6/4")},
    # VI7 into a dominant seventh (§2b); the book's minor figure lands on V6/5
    (6, "7"): {(5, "7"), (5, "6/5"), (5, "")},
    (7, "7"): {(5, "6/5"), (1, ""), (1, "6")},  # leading/diminished seventh (§2c)
    (7, "6/5"): {(1, ""), (1, "6")},
}
# in the added-sixth uses the discord is re-read as an added sixth and does
# not fall at all
_ADDED_SIXTH_USES = {(2, "6/5"), (6, "6/5")}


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


def _diatonic_seventh_parts(chord: FourPartChord, key: str):
    """(degree, figure, seventh pc, third pc) when `chord` is labelled as a
    diatonic seventh chord other than V7 — None otherwise (V7 keeps its own
    Part I discipline; unlabelled chords cannot be checked). Degree 7 in a
    major key may be the borrowed diminished seventh (ch. II §4) — detected
    by its flattened seventh actually sounding in the chord."""
    parts = _roman_parts(chord.roman)
    if parts is None or parts[1] not in _SEVENTH_FIGURES or parts[0] == 5:
        return None
    try:
        pcs, _ = diatonic_seventh_tones(parts[0], key)
    except KeyError:
        # a minor-key degree outside Kitson's table: fall back to the triad
        # tones so the vocabulary warning can still name the chord
        pcs = chord_tones(parts[0], key)[0] + (None,)
    seventh_pc = pcs[3]
    if parts[0] == 7 and not is_minor(key) and seventh_pc is not None:
        chord_pcs = {pitch_class(p) for p in chord.pitches()}
        borrowed_pc = (seventh_pc - 1) % 12
        if seventh_pc not in chord_pcs and borrowed_pc in chord_pcs:
            seventh_pc = borrowed_pc  # vii°7 borrowed into the tonic major
    return parts[0], parts[1], seventh_pc, pcs[1]


def _seventh_voice(chord: FourPartChord, seventh_pc: int | None) -> str | None:
    if seventh_pc is None:
        return None
    for voice, pitch in zip(VOICES, chord.pitches()):
        if pitch_class(pitch) == seventh_pc:
            return voice
    return None


def check_chord(
    chord: FourPartChord, key: str, index: int = 0, sequence: bool = False
) -> list[Violation]:
    """Part I arrangement rules plus the ch. I chord-level points. In a
    sequence the doubled leading note is allowable (§3(a)) — pattern
    repetition outranks the doubling rule."""
    violations = part1.check_chord(chord, key, index)
    if sequence:
        violations = [v for v in violations if v.rule_id != "KIT-DBL-LN"]

    seventh = _diatonic_seventh_parts(chord, key)
    if seventh is not None:
        degree, figure, seventh_pc, _ = seventh
        if figure == "4/3":
            violations.append(
                _violation("KIT2-7-64", "Diatonic seventh in second inversion — leave them alone", index)
            )
        if is_minor(key) and degree in (1, 3):  # the leading note is inside
            violations.append(
                _violation("KIT2-MINOR-7", f"Diatonic seventh on degree {degree} in a minor key", index)
            )
        # ch. II §2(a), (c): in the first inversion of IV7 (and VII7 in the
        # major key) the seventh sounds above the root
        if (
            figure == "6/5"
            and (degree == 4 or (degree == 7 and not is_minor(key)))
            and seventh_pc is not None
        ):
            pitches = list(chord.pitches())
            root_pc = chord_tones(degree, key)[0][0]
            root_positions = [
                i for i, p in enumerate(pitches) if pitch_class(p) == root_pc
            ]
            seventh_positions = [
                i for i, p in enumerate(pitches) if pitch_class(p) == seventh_pc
            ]
            if (
                root_positions
                and seventh_positions
                and max(seventh_positions) < min(root_positions)
            ):
                violations.append(
                    _violation("KIT2-7-ABOVE", "The seventh sounds below the root", index)
                )
    return violations


def _held_into_six_four(
    first: FourPartChord, second: FourPartChord, voice: str
) -> bool:
    """ch. I §10 / ch. II §2(a): the seventh may remain into the cadential
    six-four — as its fourth from the bass (II7) or its sixth (IV7) — and
    fall when the six-four resolves (the six-four rules police that fall)."""
    second_parts = _roman_parts(second.roman)
    if second_parts is None or second_parts[1] != "6/4":
        return False
    first_pitches = dict(zip(VOICES, first.pitches()))
    second_pitches = dict(zip(VOICES, second.pitches()))
    if first_pitches[voice] != second_pitches[voice]:
        return False
    above_bass = semitones_between(second_pitches["bass"], second_pitches[voice])
    return above_bass % 12 in (5, 8, 9)  # the fourth, or the (minor/major) sixth


def check_connection(
    first: FourPartChord,
    second: FourPartChord,
    key: str,
    index: int = 1,
    previous: FourPartChord | None = None,
    sequence: bool = False,
    free_sevenths: bool = False,
) -> list[Violation]:
    """Part I connection rules with the Part II amendments: the diatonic
    seventh's own resolution rule replaces KIT-7-RESOLVE, its falling seventh
    is exempt from the leading-note duty (the discord must fall, ch. I §2(b)),
    a sequence may let the leading note follow the pattern (§3(a)), and the
    ch. II particular uses widen the resolution (and, with `free_sevenths`,
    waive the preparation, §3)."""
    violations = part1.check_connection(first, second, key, index, previous=previous)

    leaving = _diatonic_seventh_parts(first, key)
    first_parts = _roman_parts(first.roman)
    second_parts = _roman_parts(second.roman)
    in_particular_use = (
        leaving is not None
        and second_parts in _PARTICULAR_USES.get(first_parts, set())
    )
    if leaving is not None:
        _, _, seventh_pc, _ = leaving
        voice = _seventh_voice(first, seventh_pc)
        exempt = {"KIT-7-RESOLVE"}  # KIT2-7-THIRD takes over below
        if voice is not None:
            exempt.add("KIT-LN-RISE")  # only for the seventh's own voice
        violations = [
            v
            for v in violations
            if not (
                v.rule_id in exempt
                and (v.rule_id == "KIT-7-RESOLVE" or v.voices == (voice,))
            )
        ]
        if voice is not None and not _held_into_six_four(first, second, voice):
            first_pitches = dict(zip(VOICES, first.pitches()))
            second_pitches = dict(zip(VOICES, second.pitches()))
            move = semitones_between(first_pitches[voice], second_pitches[voice])
            falls = move in (-1, -2)
            lands_on_third = second_parts is None or pitch_class(
                second_pitches[voice]
            ) == chord_tones(second_parts[0], key)[0][1]
            strict_ok = falls and lands_on_third
            # ch. II §2: inside a particular use any stepwise fall serves;
            # the added-sixth reading (§1) lets the discord stand still
            freed_ok = in_particular_use and (
                falls or (first_parts in _ADDED_SIXTH_USES and move == 0)
            )
            if not (strict_ok or freed_ok):
                violations.append(
                    _violation("KIT2-7-THIRD", f"The seventh in the {voice} must fall one step onto the third of the next chord", index, (voice,))
                )
        # ch. II §2: quitting a freed seventh, the bass steps or stands still
        if in_particular_use and first_parts not in _ADDED_SIXTH_USES:
            bass_move = semitones_between(first.pitches()[0], second.pitches()[0])
            if not -2 <= bass_move <= 2:
                violations.append(
                    _violation("KIT2-7-BASS", "The bass quits the seventh by leap", index, ("bass",))
                )

    arriving = _diatonic_seventh_parts(second, key)
    if arriving is not None and not free_sevenths:
        _, _, seventh_pc, _ = arriving
        voice = _seventh_voice(second, seventh_pc)
        first_pitches = dict(zip(VOICES, first.pitches()))
        second_pitches = dict(zip(VOICES, second.pitches()))
        if voice is None or first_pitches[voice] != second_pitches[voice]:
            violations.append(
                _violation(
                    "KIT2-7-PREP",
                    "The seventh is not prepared in the same part",
                    index,
                    (voice,) if voice else (),
                )
            )

    if sequence:
        violations = [v for v in violations if v.rule_id != "KIT-LN-RISE"]
    return violations


def check_changing_notes(
    chord: FourPartChord,
    voice: str,
    upper: str,
    lower: str,
    key: str,
    index: int = 0,
) -> list[Violation]:
    """ch. III §1: two statements of one harmony note separated by the
    unessential notes a step above and below it, in either order. Each
    neighbour obeys the Part I auxiliary distances (upper diatonic; lower a
    semitone below a root or fifth, a tone or semitone below a third)."""
    violations = []
    tone = dict(zip(VOICES, chord.pitches()))[voice]
    above = semitones_between(tone, upper)
    below = semitones_between(tone, lower)
    if not (above > 0 > below):
        violations.append(
            _violation("KIT2-CHG-PAIR", f"The changing notes in the {voice} do not surround the harmony note", index, (voice,))
        )
    violations += part1.check_auxiliary(chord, voice, upper, key, index)
    violations += part1.check_auxiliary(chord, voice, lower, key, index)
    return violations


def check_anticipation(
    first: FourPartChord,
    second: FourPartChord,
    voice: str,
    anticipation: str,
    key: str,
    index: int = 1,
) -> list[Violation]:
    """ch. III §9: the voice's coming tone sounded early, over the harmony
    of the first chord — harmony notes a step apart, the anticipation
    identical to the arrival, best in the top part."""
    violations = []
    first_pitches = dict(zip(VOICES, first.pitches()))
    second_pitches = dict(zip(VOICES, second.pitches()))
    move = semitones_between(first_pitches[voice], second_pitches[voice])
    if abs(move) not in (1, 2):
        violations.append(
            _violation("KIT2-ANT", f"The harmony notes in the {voice} are not a step apart", index, (voice,))
        )
    if anticipation != second_pitches[voice]:
        violations.append(
            _violation("KIT2-ANT", f"The anticipation in the {voice} is not the coming harmony note", index, (voice,))
        )
    if voice != "soprano":
        violations.append(
            _violation("KIT2-ANT-TOP", f"Anticipation in the {voice}", index, (voice,))
        )
    return violations


def check_chromatic_passing(
    first: FourPartChord,
    second: FourPartChord,
    voice: str,
    passing: str,
    key: str,
    index: int = 1,
) -> list[Violation]:
    """ch. III §11: a chromatic passing note fills a whole tone — a semitone
    in, a semitone out, one direction — and must not shadow the minor third
    of the sounding chord."""
    violations = []
    first_pitches = dict(zip(VOICES, first.pitches()))
    second_pitches = dict(zip(VOICES, second.pitches()))
    into = semitones_between(first_pitches[voice], passing)
    out_of = semitones_between(passing, second_pitches[voice])
    if abs(into) != 1 or abs(out_of) != 1 or into * out_of <= 0:
        violations.append(
            _violation("KIT2-CHROM", f"The chromatic passing note in the {voice} does not proceed by semitones", index, (voice,))
        )
    parts = _roman_parts(first.roman)
    if parts is not None:
        pcs = chord_tones(parts[0], key)[0]
        major_third = (pcs[1] - pcs[0]) % 12 == 4
        if major_third and pitch_class(passing) == (pcs[0] + 3) % 12:
            violations.append(
                _violation("KIT2-CHROM-3RD", f"The chromatic note in the {voice} shadows the minor third of the chord", index, (voice,))
            )
    return violations


def _scale_pcs(key: str) -> set[int]:
    """Pitch classes of the key's scale (harmonic form in minor, the
    pupil's default)."""
    tonic_pc = pitch_class(key[0].upper() + key[1:])
    offsets = (0, 2, 3, 5, 7, 8, 11) if is_minor(key) else (0, 2, 4, 5, 7, 9, 11)
    return {(tonic_pc + o) % 12 for o in offsets}


def has_foreign_note(chord: FourPartChord, key: str) -> bool:
    """True when the chord carries a tone outside the key's scale."""
    return any(pitch_class(p) not in _scale_pcs(key) for p in chord.pitches())


def check_false_relation(
    first: FourPartChord, second: FourPartChord, index: int = 1
) -> list[Violation]:
    """ch. IV §14: when a letter is chromatically altered from one chord to
    the next (F then F sharp), the alteration must happen inside one voice.
    Key-independent — it guards the seams of modulations and transitions."""
    violations = []
    first_pitches = dict(zip(VOICES, first.pitches()))
    second_pitches = dict(zip(VOICES, second.pitches()))
    for letter in "CDEFGAB":
        first_names = {
            v: p[: len(p) - 1] for v, p in first_pitches.items() if p[0] == letter
        }
        second_names = {
            v: p[: len(p) - 1] for v, p in second_pitches.items() if p[0] == letter
        }
        for name_a in set(first_names.values()):
            for name_b in set(second_names.values()):
                if name_a == name_b:
                    continue
                carried = any(
                    first_names.get(v) == name_a and second_names.get(v) == name_b
                    for v in VOICES
                )
                if not carried:
                    violations.append(
                        _violation("KIT2-FALSE-REL", f"{name_a} against {name_b} in different parts", index)
                    )
    return violations


def check_key_establishment(
    dominant: FourPartChord, tonic: FourPartChord, from_key: str, index: int = 1
) -> list[Violation]:
    """ch. IV §1: the confirming dominant-tonic of the new key must carry a
    note foreign to the key quitted, or nothing has modulated."""
    if has_foreign_note(dominant, from_key) or has_foreign_note(tonic, from_key):
        return []
    return [
        _violation("KIT2-MOD-FOREIGN", f"The confirmation contains no note foreign to {from_key}", index)
    ]


def check_transition_link(
    first: FourPartChord, second: FourPartChord, index: int = 1
) -> list[Violation]:
    """ch. IV §11: a transition's juxtaposed chords are linked by a common
    note, kept in its part."""
    held = any(a == b for a, b in zip(first.pitches(), second.pitches()))
    if held:
        return []
    return [
        _violation("KIT2-TRANS-NOTE", "No common note is kept between the juxtaposed chords", index)
    ]


def check_suspension(
    prep: FourPartChord,
    chord: FourPartChord,
    voice: str,
    suspended: str,
    key: str,
    index: int = 1,
) -> list[Violation]:
    """Rules for one suspension (ch. VI): `suspended` is struck in `voice`
    together with the other parts of `chord` (whose written tone in that
    voice is the resolution), held over from `prep`. The accent rule (§7)
    and the hidden-consecutive rule (§8) are structural: generators strike
    on the strong half and realize the plain connection first."""
    violations = []
    prep_pitches = dict(zip(VOICES, prep.pitches()))
    pitches = dict(zip(VOICES, chord.pitches()))
    resolution = pitches[voice]

    if prep_pitches[voice] != suspended:
        violations.append(
            _violation("KIT2-SUS-PREP", f"The suspension in the {voice} is not prepared", index, (voice,))
        )

    step = semitones_between(suspended, resolution)
    if step in (-1, -2):
        pass  # the normal downward resolution
    elif step == 1 and voice != "bass":
        # §11: upward only from a semitone below (the major-seventh 7-8
        # family, incl. the minor-key first inversion)
        pass
    elif step > 0:
        violations.append(
            _violation("KIT2-SUS-UP", f"The suspension in the {voice} rises from a whole tone below (or in the bass)", index, (voice,))
        )
    else:
        violations.append(
            _violation("KIT2-SUS-STEP", f"The suspension in the {voice} does not resolve by step", index, (voice,))
        )

    if voice == "bass":
        # §9: only 5/2 and 4/2 — a second above the suspended bass plus a
        # fourth or fifth, and never the note of resolution above it
        intervals = set()
        resolution_pc = pitch_class(resolution)
        for other in ("tenor", "alto", "soprano"):
            if pitch_class(pitches[other]) == resolution_pc:
                violations.append(
                    _violation("KIT2-SUS-BASS", f"The {other} sounds the bass's note of resolution", index, (other, voice))
                )
            generic = abs(
                _generic(suspended, pitches[other])
            )
            intervals.add((generic - 1) % 7 + 1)
        if not (2 in intervals and intervals <= {2, 4, 5}):
            violations.append(
                _violation("KIT2-SUS-BASS", "The parts above the suspended bass do not figure 5/2 or 4/2", index, (voice,))
            )
    else:
        # §6: the resolution must not sound in another part — bass excepted
        for other in VOICES:
            if other == voice or other == "bass":
                continue
            if pitch_class(pitches[other]) == pitch_class(resolution):
                violations.append(
                    _violation("KIT2-SUS-STRIKE", f"The resolution tone already sounds in the {other}", index, (other, voice))
                )
    return violations


def check_ninth(
    chord: FourPartChord,
    second: FourPartChord,
    key: str,
    index: int = 1,
) -> list[Violation]:
    """Rules for a dominant ninth chord (ch. VII): `chord` carries the
    dominant root in the bass with the ninth above; `second` receives the
    resolution. The fifth stays out in four parts, the major ninth sounds
    above the third, the ninth falls one step, and no two parts run in
    similar motion from a ninth (or seventh) to an octave."""
    violations = []
    pitches = list(chord.pitches())
    second_pitches = list(second.pitches())
    dominant_pcs, _ = chord_tones(5, key, seventh=True)
    root_pc, third_pc, fifth_pc = dominant_pcs[0], dominant_pcs[1], dominant_pcs[2]
    # the diatonic ninth: major in a major key, minor in (harmonic) minor
    ninth_pc = (root_pc + (14 if not is_minor(key) else 13)) % 12

    if any(pitch_class(p) == fifth_pc for p in pitches):
        violations.append(
            _violation("KIT2-9-FIVE", "The fifth sounds in a four-part ninth chord", index)
        )

    ninth_positions = [i for i, p in enumerate(pitches) if pitch_class(p) == ninth_pc]
    third_positions = [i for i, p in enumerate(pitches) if pitch_class(p) == third_pc]
    major_ninth = (ninth_pc - root_pc) % 12 == 2
    if (
        major_ninth
        and ninth_positions
        and third_positions
        and max(ninth_positions) < min(third_positions)
    ):
        violations.append(
            _violation("KIT2-9-ABOVE", "The major ninth sounds below the third", index)
        )

    for i in ninth_positions:
        move = semitones_between(pitches[i], second_pitches[i])
        if move not in (-1, -2):
            violations.append(
                _violation("KIT2-9-RES", f"The ninth in the {VOICES[i]} does not fall one step", index, (VOICES[i],))
            )

    for i in range(4):
        for j in range(i + 1, 4):
            before = abs(_generic(pitches[i], pitches[j]))
            after = abs(_generic(second_pitches[i], second_pitches[j]))
            move_low = semitones_between(pitches[i], second_pitches[i])
            move_high = semitones_between(pitches[j], second_pitches[j])
            similar = move_low * move_high > 0
            if (
                similar
                and (before - 1) % 7 + 1 == 2
                and (after - 1) % 7 + 1 == 1
                and after > 1  # arriving at an octave, not a unison hold
            ):
                violations.append(
                    _violation("KIT2-9-8VE", f"{VOICES[i]} and {VOICES[j]} run from a ninth to an octave", index, (VOICES[i], VOICES[j]))
                )
    return violations


def check_thirteenth(
    chord: FourPartChord,
    second: FourPartChord,
    key: str,
    index: int = 1,
) -> list[Violation]:
    """Rules for a dominant thirteenth in four parts (ch. VIII): dominant
    root in the bass; the seventh present (§8); the thirteenth above the
    seventh (§2); and one of the three exits — a step down to the fifth
    over standing harmony (§2), the direct leap to the tonic root (§3), or
    held as a common tone of the next chord (§4)."""
    violations = []
    pitches = list(chord.pitches())
    second_pitches = list(second.pitches())
    dominant_pcs, _ = chord_tones(5, key, seventh=True)
    root_pc, fifth_pc, seventh_pc = dominant_pcs[0], dominant_pcs[2], dominant_pcs[3]
    tonic_pc = pitch_class(key[0].upper() + key[1:])
    # the diatonic thirteenth: the third degree of the key (major 13th in
    # major, minor 13th in minor)
    thirteenth_pc = (tonic_pc + (4 if not is_minor(key) else 3)) % 12

    chord_pcs = [pitch_class(p) for p in pitches]
    if seventh_pc not in chord_pcs:
        violations.append(
            _violation("KIT2-13-SEVENTH", "The thirteenth chord lacks its seventh", index)
        )
    thirteenth_positions = [
        i for i, pc in enumerate(chord_pcs) if pc == thirteenth_pc
    ]
    seventh_positions = [i for i, pc in enumerate(chord_pcs) if pc == seventh_pc]
    if (
        thirteenth_positions
        and seventh_positions
        and max(thirteenth_positions) < min(seventh_positions)
    ):
        violations.append(
            _violation("KIT2-13-ABOVE", "The thirteenth sounds below the seventh", index)
        )

    second_pcs = {pitch_class(p) for p in second_pitches}
    harmony_stands = pitch_class(second_pitches[0]) == root_pc
    for i in thirteenth_positions:
        move = semitones_between(pitches[i], second_pitches[i])
        lands_pc = pitch_class(second_pitches[i])
        decorative = harmony_stands and move in (-1, -2) and lands_pc == fifth_pc
        true_leap = (
            not harmony_stands
            and move in (-3, -4)
            and lands_pc == tonic_pc
        )
        common_tone = move == 0 and thirteenth_pc in second_pcs
        if not (decorative or true_leap or common_tone):
            violations.append(
                _violation("KIT2-13-RES", f"The thirteenth in the {VOICES[i]} has no lawful exit", index, (VOICES[i],))
            )
    return violations


def _generic(low: str, high: str) -> int:
    from music21 import interval as m21_interval
    from music21 import pitch as m21_pitch

    return m21_interval.Interval(
        m21_pitch.Pitch(low), m21_pitch.Pitch(high)
    ).generic.directed


def check_progression(
    progression: Progression, sequence: bool = False, free_sevenths: bool = False
) -> list[Violation]:
    """The whole Part I battery run through the Part II chord and connection
    checks (the six-four classification also polices the §10 deferral: the
    held seventh is the six-four's fourth or sixth, which must fall)."""
    violations = []
    for i, chord in enumerate(progression.chords):
        violations += check_chord(chord, progression.key, i, sequence=sequence)
    for i in range(len(progression.chords) - 1):
        violations += check_connection(
            progression.chords[i],
            progression.chords[i + 1],
            progression.key,
            i + 1,
            previous=progression.chords[i - 1] if i > 0 else None,
            sequence=sequence,
            free_sevenths=free_sevenths,
        )
    violations += part1._context_checks(progression)
    violations += part1.check_six_four(progression)
    return violations
