import pytest

from theoria.core import FourPartChord, Progression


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
