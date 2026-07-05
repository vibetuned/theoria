"""Pitch helpers (music21-backed, kept behind the core layer)."""

from __future__ import annotations

from music21 import pitch as m21_pitch


def diatonic_steps_from(pitch_name: str, reference: str = "E4") -> int:
    """Diatonic steps from `reference` to `pitch_name` (positive = above).

    With the default reference E4 this is a note's staff step on a treble
    staff: 0 = bottom line, 1 = first space, 2 = G line, and so on.
    """
    return (
        m21_pitch.Pitch(pitch_name).diatonicNoteNum
        - m21_pitch.Pitch(reference).diatonicNoteNum
    )
