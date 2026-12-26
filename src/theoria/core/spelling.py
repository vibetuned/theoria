"""Letter-and-accidental spelling for lesson videos — pure Python, no music21.

Pitch names use music21's spelling ('C4', 'F#4', 'B-3', 'F##4', 'B--4');
an explicit natural is spelled with 'n' ('Bn4' — NoteRow then draws the
natural sign). Keys are named as in music21: upper case major ('F#',
'B-'), lower case minor ('f#', 'b-').

`scale_of` spells any of Gehrkens' thirty keys (fifteen major, fifteen
minor) and the three minor forms straight from the signature, so a scene
can draw and sound a scale without asking music21.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

LETTERS = "CDEFGAB"
_PITCH_CLASS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# the fifteen positions of the major scale and their relative minors:
# signature size, + sharps / - flats
SIGNATURES = {
    "C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7,
    "F": -1, "B-": -2, "E-": -3, "A-": -4, "D-": -5, "G-": -6, "C-": -7,
    "a": 0, "e": 1, "b": 2, "f#": 3, "c#": 4, "g#": 5, "d#": 6, "a#": 7,
    "d": -1, "g": -2, "c": -3, "f": -4, "b-": -5, "e-": -6, "a-": -7,
}
SHARP_ORDER, FLAT_ORDER = "FCGDAEB", "BEADGCF"


def split_pitch(pitch: str) -> tuple[str, str, int | None]:
    """'F#4' -> ('F', '#', 4); 'B-' -> ('B', '-', None); 'Bn4' -> ('B', 'n', 4)."""
    letter, rest = pitch[0].upper(), pitch[1:]
    digits = len(rest) - len(rest.rstrip("0123456789"))
    accidental = rest[: len(rest) - digits] if digits else rest
    octave = int(rest[len(rest) - digits :]) if digits else None
    return letter, accidental, octave


def alter_of(accidental: str) -> int:
    """Semitones an accidental string adds: '#' 1, '##' 2, '-' -1, 'n' 0."""
    return accidental.count("#") - accidental.count("-")


def midi_number(pitch: str) -> int:
    """'C4' -> 60, 'F#4' -> 66, 'B--4' -> 69, 'Bn4' -> 71."""
    letter, accidental, octave = split_pitch(pitch)
    return 12 * ((4 if octave is None else octave) + 1) + _PITCH_CLASS[letter] + alter_of(accidental)


def signature_letters(key: str) -> tuple[str, str]:
    """(letters in signature order, '#' or '-') for a key: 'D' -> ('FC', '#')."""
    n = SIGNATURES[key]
    return (SHARP_ORDER[:n], "#") if n >= 0 else (FLAT_ORDER[:-n], "-")


def raised(pitch: str) -> str:
    """A half step up, same letter: G4 -> G#4, B-4 -> B4, F#4 -> F##4."""
    letter, accidental, octave = pitch[0], pitch[1:-1], pitch[-1]
    up = {"": "#", "n": "#", "#": "##", "-": "", "--": "-"}[accidental]
    return f"{letter}{up}{octave}"


def scale_pitches(tonic: str, octave: int, accidentals: Mapping[str, str] | None = None) -> list[str]:
    """Eight letters up from `tonic` with the given accidentals ({'F': '#',
    'B': '-'}): scale_pitches('G', 4, {'F': '#'}) -> G4 A4 ... F#5 G5."""
    start = LETTERS.index(tonic)
    pitches = []
    for i in range(8):
        letter = LETTERS[(start + i) % 7]
        octave_ = octave + (start + i) // 7
        pitches.append(f"{letter}{(accidentals or {}).get(letter, '')}{octave_}")
    return pitches


def scale_of(key: str, form: str = "primitive", octave: int = 4) -> list[str]:
    """Eight tones up from the tonic, spelled from the key's signature;
    minor forms raise 7 ('harmonic') or 6 and 7 ('melodic', going up).
    scale_of('g#', 'harmonic') -> G#4 A#4 B4 C#5 D#5 E5 F##5 G#5."""
    letters, sign = signature_letters(key)
    pitches = scale_pitches(key[0].upper(), octave, {letter: sign for letter in letters})
    if form in ("harmonic", "melodic"):
        pitches[6] = raised(pitches[6])
    if form == "melodic":
        pitches[5] = raised(pitches[5])
    return pitches


_SIGN_TEXT = {"#": "♯", "-": "♭", "n": "♮"}


def pitch_label(pitch: str, names: Mapping[str, str] | Sequence[str] | None = None) -> str:
    """A pitch's printed name without octave: 'B-4' -> 'B♭', 'F##4' -> 'F♯♯'.
    `names` translates the letters — a mapping ({'B': 'H'}) or seven
    names in C D E F G A B order (from a content file) — so on-screen
    letter names can come from the lesson's language."""
    letter, accidental, _ = split_pitch(pitch)
    if names is not None:
        if isinstance(names, Mapping):
            letter = names.get(letter, letter)
        else:
            letter = list(names)[LETTERS.index(letter)]
    return letter + "".join(_SIGN_TEXT.get(c, c) for c in accidental)
