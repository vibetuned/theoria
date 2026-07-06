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

# music21 figures per degree in major (quality-correct); Schoenberg labels all
# degrees with plain uppercase Roman numerals.
MAJOR_FIGURES = {1: "I", 2: "ii", 3: "iii", 4: "IV", 5: "V", 6: "vi", 7: "viio"}
DEGREE_LABELS = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII"}


def chord_tones(
    degree: int, key: str, seventh: bool = False
) -> tuple[tuple[int, ...], dict[int, str]]:
    """(pitch classes low-to-high from the root, pc → correctly spelled name)
    of a diatonic triad or seventh chord in a major key."""
    if seventh and degree == 7:
        raise ValueError("Seventh chords on VII are postponed (freer treatment)")
    figure = MAJOR_FIGURES[degree] + ("7" if seventh else "")
    rn = roman.RomanNumeral(figure, key)
    tones = [rn.root(), rn.third, rn.fifth]
    if seventh:
        tones.append(rn.seventh)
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
