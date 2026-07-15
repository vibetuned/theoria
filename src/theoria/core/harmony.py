"""Minimal domain layer over music21.

music21 stays behind this module: notation, exercises, and scenes work with
these types (or MusicXML strings), never with music21 objects directly.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from music21 import chord as m21_chord
from music21 import key as m21_key
from music21 import meter, roman, stream, tempo
from music21.musicxml.m21ToXml import GeneralObjectExporter

# music21 figures per degree (quality-correct); Schoenberg labels all degrees
# with plain uppercase Roman numerals. Minor uses the pupil's harmonic forms:
# V and VII carry the raised leading tone.
MAJOR_FIGURES = {1: "I", 2: "ii", 3: "iii", 4: "IV", 5: "V", 6: "vi", 7: "viio"}
MINOR_FIGURES = {1: "i", 2: "iio", 3: "III", 4: "iv", 5: "V", 6: "VI", 7: "viio"}
MAJOR_SEVENTH_FIGURES = {1: "I7", 2: "ii7", 3: "iii7", 4: "IV7", 5: "V7", 6: "vi7", 7: "viio7"}
MINOR_SEVENTH_FIGURES = {1: "i7", 2: "iiø7", 3: "III7", 4: "iv7", 5: "V7", 6: "VI7", 7: "viio7"}
# display labels use the modern case convention: case shows quality, ° marks
# the diminished triads (Schoenberg's own all-uppercase labels are historic)
MAJOR_LABELS = {1: "I", 2: "ii", 3: "iii", 4: "IV", 5: "V", 6: "vi", 7: "vii°"}
MINOR_LABELS = {1: "i", 2: "ii°", 3: "III", 4: "iv", 5: "V", 6: "VI", 7: "vii°"}


def degree_label(degree: int, key: str) -> str:
    """Mode-aware roman numeral label for a scale degree."""
    labels = MINOR_LABELS if is_minor(key) else MAJOR_LABELS
    return labels[degree]


def is_minor(key: str) -> bool:
    return key[0].islower()


def key_up_fifth(key: str) -> str:
    """One circle-of-fifths step up (C→G, a→e), mode preserved."""
    from music21 import interval as m21_interval
    from music21 import pitch as m21_pitch

    tonic = m21_interval.Interval("P5").transposePitch(
        m21_pitch.Pitch(key[0].upper() + key[1:])
    )
    return tonic.name.lower() if is_minor(key) else tonic.name


def key_down_fifth(key: str) -> str:
    """One circle-of-fifths step down (C→F, a→d), mode preserved."""
    from music21 import interval as m21_interval
    from music21 import pitch as m21_pitch

    tonic = m21_interval.Interval("P-5").transposePitch(
        m21_pitch.Pitch(key[0].upper() + key[1:])
    )
    return tonic.name.lower() if is_minor(key) else tonic.name


def circle_shift(key: str, steps: int) -> str:
    """`steps` circle-of-fifths steps from a key (positive = sharpward)."""
    result = key
    for _ in range(abs(steps)):
        result = key_up_fifth(result) if steps > 0 else key_down_fifth(result)
    return result


def relative_key(key: str) -> str:
    """The relative key sharing the signature (C→a, a→C)."""
    from music21 import interval as m21_interval
    from music21 import pitch as m21_pitch

    tonic = m21_pitch.Pitch(key[0].upper() + key[1:])
    if is_minor(key):
        return m21_interval.Interval("m3").transposePitch(tonic).name
    return m21_interval.Interval("m-3").transposePitch(tonic).name.lower()


def parallel_minor(key: str) -> str:
    """The parallel minor sharing the tonic (C→c). Identity for minor keys."""
    return key if is_minor(key) else key[0].lower() + key[1:]


def borrowed_tones(
    degree: int, key: str, seventh: bool = False
) -> tuple[tuple[int, ...], dict[int, str]]:
    """Tones of a chord borrowed from the parallel minor into a major key
    (the minor-subdominant relations, pp. 270-287)."""
    return chord_tones(degree, parallel_minor(key), seventh=seventh)


def borrowed_label(degree: int, key: str) -> str:
    """Label of a borrowed chord: 'iv' when the root is diatonic, with a
    flat prefix when the borrowed root itself is lowered ('♭VI')."""
    minor = parallel_minor(key)
    label = degree_label(degree, minor)
    diatonic_root = chord_tones(degree, key)[0][0]
    borrowed_root = chord_tones(degree, minor)[0][0]
    return label if diatonic_root == borrowed_root else f"♭{label}"


def neapolitan_tones(key: str) -> tuple[tuple[int, int, int], dict[int, str]]:
    """Tones of the Neapolitan (♭II): the sixth chord won through the
    minor-subdominant relation (pp. 286-288)."""
    rn = roman.RomanNumeral("bII6", key)
    tones = (rn.root(), rn.third, rn.fifth)
    return (
        tuple(t.pitchClass for t in tones),
        {t.pitchClass: t.name for t in tones},
    )


# Schoenberg derives these as alterations on II (and other degrees); the
# nicknames are the modern ones (Italian / German / French)
AUGMENTED_SIXTH_FIGURES = {"aug6": "It6", "aug6/5": "Ger65", "aug4/3": "Fr43"}


def augmented_sixth_tones(kind: str, key: str) -> tuple[tuple[int, ...], dict[int, str]]:
    """Tones of an augmented sixth chord, bass first (the lowered sixth
    degree; the top tone is the raised fourth — the augmented sixth above)."""
    rn = roman.RomanNumeral(AUGMENTED_SIXTH_FIGURES[kind], key)
    tones = list(rn.pitches)  # ordered from the bass
    return (
        tuple(t.pitchClass for t in tones),
        {t.pitchClass: t.name for t in tones},
    )


def augmented_triad_tones(key: str) -> tuple[tuple[int, int, int], dict[int, str]]:
    """Tones of the augmented triad on III in minor (the raised seventh
    degree as its fifth)."""
    if not is_minor(key):
        raise ValueError("The augmented triad's diatonic home is III of minor")
    rn = roman.RomanNumeral("III+", key)
    tones = (rn.root(), rn.third, rn.fifth)
    return (
        tuple(t.pitchClass for t in tones),
        {t.pitchClass: t.name for t in tones},
    )


def dominant_ninth_tones(
    key: str, minor_ninth: bool | None = None
) -> tuple[tuple[int, ...], dict[int, str]]:
    """Tones of the dominant ninth chord, root upward (root, third, fifth,
    seventh, ninth). The diatonic ninth is major in major and minor in minor;
    minor_ninth=True borrows the lowered ninth in a major key (the tone the
    diminished seventh is built from)."""
    if minor_ninth is None:
        minor_ninth = is_minor(key)
    pcs, names = chord_tones(5, key, seventh=True)
    ninth_source = key.lower() if minor_ninth else key
    ninth = m21_key.Key(ninth_source).pitches[5]
    return (
        pcs + (ninth.pitchClass,),
        {**names, ninth.pitchClass: ninth.name},
    )


def secondary_dominant_tones(
    target_degree: int, key: str, seventh: bool = False
) -> tuple[tuple[int, ...], dict[int, str]]:
    """Tones of the secondary dominant V/x (or V7/x) of a scale degree."""
    figures = MINOR_FIGURES if is_minor(key) else MAJOR_FIGURES
    figure = f"V{'7' if seventh else ''}/{figures[target_degree]}"
    rn = roman.RomanNumeral(figure, key)
    tones = [rn.root(), rn.third, rn.fifth]
    if seventh:
        tones.append(rn.seventh)
    return (
        tuple(t.pitchClass for t in tones),
        {t.pitchClass: t.name for t in tones},
    )


def pivot_degree(degree: int, from_key: str, to_key: str) -> int | None:
    """The degree this triad becomes in `to_key`, if it is diatonic there
    (minor keys use the pupil's harmonic forms). None if foreign."""
    pcs = set(chord_tones(degree, from_key)[0])
    for candidate in range(1, 8):
        if set(chord_tones(candidate, to_key)[0]) == pcs:
            return candidate
    return None


def neutral_degrees(from_key: str, to_key: str) -> list[int]:
    """Degrees of `from_key` whose triads are diatonic in both keys —
    Schoenberg's neutral chords, the first phase of a modulation."""
    return [d for d in range(1, 8) if pivot_degree(d, from_key, to_key) is not None]


def chord_tones(
    degree: int, key: str, seventh: bool = False
) -> tuple[tuple[int, ...], dict[int, str]]:
    """(pitch classes low-to-high from the root, pc → correctly spelled name)
    of a diatonic triad or seventh chord in a major or minor key. Degree 7
    with a seventh gives the fully diminished vii°7 (borrowed in major)."""
    if seventh:
        figures = MINOR_SEVENTH_FIGURES if is_minor(key) else MAJOR_SEVENTH_FIGURES
        figure = figures[degree]
    else:
        figures = MINOR_FIGURES if is_minor(key) else MAJOR_FIGURES
        figure = figures[degree]
    rn = roman.RomanNumeral(figure, key)
    tones = [rn.root(), rn.third, rn.fifth]
    if seventh:
        tones.append(rn.seventh)
    return (
        tuple(t.pitchClass for t in tones),
        {t.pitchClass: t.name for t in tones},
    )


# The diatonic sevenths of Kitson's Elementary Harmony II, ch. I: every tone
# stays inside the scale, so degree 7 in major is the HALF-diminished viiø7
# (`chord_tones(7, seventh=True)` gives the borrowed fully diminished chord
# instead). Minor keys use the harmonic form, where degree 7 carries the true
# diminished seventh (ch. II §2c); Kitson's ch. I admits only II7 and VI7 —
# the remaining minor degrees stay out of the table.
MAJOR_DIATONIC_SEVENTH_FIGURES = {
    1: "I7", 2: "ii7", 3: "iii7", 4: "IV7", 5: "V7", 6: "vi7", 7: "viiø7"
}
MINOR_DIATONIC_SEVENTH_FIGURES = {
    2: "iiø7", 4: "iv7", 5: "V7", 6: "VI7", 7: "viio7"
}


def diatonic_seventh_tones(
    degree: int, key: str
) -> tuple[tuple[int, ...], dict[int, str]]:
    """(pitch classes root-third-fifth-seventh, pc → spelled name) of the
    strictly diatonic seventh chord on a degree. Raises KeyError for the
    minor-key degrees Kitson leaves unused."""
    figures = (
        MINOR_DIATONIC_SEVENTH_FIGURES
        if is_minor(key)
        else MAJOR_DIATONIC_SEVENTH_FIGURES
    )
    rn = roman.RomanNumeral(figures[degree], key)
    tones = [rn.root(), rn.third, rn.fifth, rn.seventh]
    return (
        tuple(t.pitchClass for t in tones),
        {t.pitchClass: t.name for t in tones},
    )


@dataclass(frozen=True)
class FourPartChord:
    """One SATB sonority, pitches as note names with octave (e.g. "C4")."""

    soprano: str
    alto: str
    tenor: str
    bass: str
    roman: str | None = None

    def pitches(self) -> tuple[str, str, str, str]:
        """Low to high: bass, tenor, alto, soprano."""
        return (self.bass, self.tenor, self.alto, self.soprano)


@dataclass(frozen=True)
class Progression:
    """A sequence of chords in a key, one chord per beat."""

    key: str
    chords: tuple[FourPartChord, ...]
    quarters_per_chord: float = 1.0
    qpm: float = 60.0

    def to_music21(self) -> stream.Score:
        score = stream.Score()
        part = stream.Part()
        part.append(m21_key.Key(self.key))
        part.append(meter.TimeSignature(f"{len(self.chords)}/4"))
        part.append(tempo.MetronomeMark(number=self.qpm))
        for fpc in self.chords:
            ch = m21_chord.Chord(list(fpc.pitches()))
            ch.quarterLength = self.quarters_per_chord
            if fpc.roman:
                ch.lyric = fpc.roman
            part.append(ch)
        score.append(part)
        return score

    def to_musicxml(self) -> str:
        return GeneralObjectExporter().parse(self.to_music21()).decode("utf-8")

    def onsets_seconds(self) -> list[float]:
        """Start time of each chord at this progression's tempo."""
        seconds_per_chord = self.quarters_per_chord * 60.0 / self.qpm
        return [i * seconds_per_chord for i in range(len(self.chords))]
