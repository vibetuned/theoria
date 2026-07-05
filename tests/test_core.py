"""Domain layer: MusicXML round-trip through music21."""

from music21 import converter


def test_musicxml_roundtrip(progression):
    xml = progression.to_musicxml()
    score = converter.parse(xml)
    chords = list(score.recurse().getElementsByClass("Chord"))
    assert len(chords) == 4
    first = chords[0]
    assert {p.nameWithOctave for p in first.pitches} == {"C3", "C4", "G4", "E5"}


def test_onsets_at_default_tempo(progression):
    assert progression.onsets_seconds() == [0.0, 1.0, 2.0, 3.0]
