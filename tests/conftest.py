import sys

import pytest

# manimlib parses sys.argv when first imported; under pytest that's pytest's
# own options (-k, -x, -rA …) and the import dies with SystemExit — the cause
# of "flaky" failures in tests that load scenes.py files. Import it once here
# with a clean argv.
_argv, sys.argv = sys.argv, sys.argv[:1]
try:
    import manimlib  # noqa: F401
finally:
    sys.argv = _argv
from music21 import converter

from theoria.core import FourPartChord, Progression


def sonorities(musicxml: str):
    """Full sonorities of a grand-staff export, in chronological order: the
    treble and bass staves merged per onset (chordify), pitches ascending,
    rests dropped. Lets tests reason about whole chords again after the
    keyboard-style treble/bass split."""
    score = converter.parse(musicxml)
    merged = score.chordify(removeRedundantPitches=False)
    return [
        chord.sortAscending(inPlace=False)
        for chord in merged.recurse().getElementsByClass("Chord")
    ]


@pytest.fixture(scope="session")
def progression() -> Progression:
    return Progression(
        key="C",
        chords=(
            FourPartChord("E5", "G4", "C4", "C3", roman="I"),
            FourPartChord("F5", "A4", "C4", "F3", roman="IV"),
            FourPartChord("D5", "G4", "B3", "G3", roman="V"),
            FourPartChord("E5", "G4", "C4", "C3", roman="I"),
        ),
    )
