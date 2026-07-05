"""Golden cases for the Schoenberg rule checkers."""

from theoria.core import FourPartChord
from theoria.rules import (
    Severity,
    check_connection,
    classify_root_progression,
)
from theoria.rules.schoenberg import check_chord

I_C = FourPartChord("C5", "G4", "E4", "C3", roman="I")


def _ids(violations):
    return {v.rule_id for v in violations}


def test_clean_connection_has_no_violations():
    # I -> IV holding the common tone C, upper voices stepping: textbook-clean
    iv = FourPartChord("C5", "A4", "F4", "F3", roman="IV")
    assert check_connection(I_C, iv, "C") == []


def test_parallel_fifths_and_octaves_detected():
    # all four voices shifted up a step: parallels everywhere
    ii = FourPartChord("D5", "A4", "F4", "D3", roman="II")
    ids = _ids(check_connection(I_C, ii, "C"))
    assert "SCH-PAR-5" in ids
    assert "SCH-PAR-8" in ids


def test_harmonic_band_break_is_warning_not_error():
    # I -> vi where the common tones C and E both move to other voices
    vi = FourPartChord("E5", "C5", "A4", "A2", roman="VI")
    violations = check_connection(I_C, vi, "C")
    band = [v for v in violations if v.rule_id == "SCH-BAND"]
    assert band and band[0].severity == Severity.WARNING


def test_hidden_fifths_are_allowed():
    # soprano and bass move in similar motion into a fifth: no violation for
    # hidden fifths under Schoenberg's doctrine (p. 87)
    v = FourPartChord("D5", "B4", "G4", "G3", roman="V")
    ids = _ids(check_connection(FourPartChord("C5", "G4", "E4", "C3"), v, "C"))
    assert "SCH-HID-5" not in ids  # rule intentionally does not exist
    assert not any("hidden" in i.lower() and "5" in i for i in ids)


def test_doubled_leading_tone_detected():
    bad = FourPartChord("B4", "G4", "D4", "B2", roman="V")
    ids = _ids(check_chord(bad, "C"))
    assert "SCH-LT-DBL" in ids


def test_voice_crossing_detected():
    crossed = FourPartChord("E4", "G4", "C4", "C3", roman="I")  # alto above soprano
    ids = _ids(check_chord(crossed, "C"))
    assert "SCH-CROSS" in ids


def test_root_progression_classification():
    # Schoenberg: I->IV ascending, V->I ascending, I->V descending,
    # I->III descending, I->VI ascending, I->II step
    assert classify_root_progression(1, 4) == "ascending"
    assert classify_root_progression(5, 1) == "ascending"
    assert classify_root_progression(1, 5) == "descending"
    assert classify_root_progression(1, 3) == "descending"
    assert classify_root_progression(1, 6) == "ascending"
    assert classify_root_progression(1, 2) == "step"
    assert classify_root_progression(1, 1) == "static"
