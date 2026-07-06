"""Audio rendering: note events → MIDI (music21) → WAV (FluidSynth CLI).

Scene-facing helpers (`add_pitches_sound`, `add_sequence_sound`) cache WAVs by
content hash under media/audio/, then anchor them at the current scene time
with `Scene.add_sound` — each sound is anchored at its own call, so there is
no cumulative drift to manage.
"""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

from music21 import chord as m21_chord
from music21 import note as m21_note
from music21 import stream, tempo

from theoria.core import Progression
from theoria.paths import DEFAULT_SOUNDFONT, MEDIA_DIR

Event = tuple[float, tuple[str, ...], float]  # offset_quarters, pitches, duration


def events_to_wav(
    events: list[Event],
    wav_path: Path,
    qpm: float = 60.0,
    soundfont: Path = DEFAULT_SOUNDFONT,
    gain: float = 0.8,
) -> Path:
    """Render arbitrary (possibly overlapping) note events to a WAV file."""
    part = stream.Part()
    part.insert(0, tempo.MetronomeMark(number=qpm))
    for offset, pitches, duration in events:
        if len(pitches) > 1:
            element = m21_chord.Chord(list(pitches), quarterLength=duration)
        else:
            element = m21_note.Note(pitches[0], quarterLength=duration)
        part.insert(offset, element)
    wav_path = Path(wav_path)
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    midi_path = wav_path.with_suffix(".mid")
    part.write("midi", fp=midi_path)
    _fluidsynth(midi_path, wav_path, soundfont, gain)
    return wav_path


def _cached_wav(events: list[Event], qpm: float) -> Path:
    digest = hashlib.md5(repr((events, qpm)).encode()).hexdigest()[:16]
    wav_path = MEDIA_DIR / "audio" / f"{digest}.wav"
    if not wav_path.exists():
        events_to_wav(events, wav_path, qpm=qpm)
    return wav_path


def add_pitches_sound(scene, pitches: list[str], duration: float = 1.0, qpm: float = 60.0) -> None:
    """Play one note/chord at the scene's current time (cached by content)."""
    scene.add_sound(str(_cached_wav([(0.0, tuple(pitches), duration)], qpm)))


def add_events_sound(scene, events: list[Event], qpm: float = 60.0) -> None:
    """Play explicit (start, pitches, duration) events (cached by content) —
    for sub-chord rhythm: suspensions, passing tones, anticipations."""
    scene.add_sound(str(_cached_wav([(s, tuple(p), d) for s, p, d in events], qpm)))


def add_sequence_sound(
    scene, pitches: list[str], note_duration: float = 0.5, qpm: float = 60.0
) -> None:
    """Play a run of single notes back-to-back (cached by content)."""
    events = [
        (i * note_duration, (pitch,), note_duration)
        for i, pitch in enumerate(pitches)
    ]
    scene.add_sound(str(_cached_wav(events, qpm)))


def add_chord_sequence_sound(
    scene, chords: list[list[str]], chord_duration: float = 1.0, qpm: float = 60.0
) -> None:
    """Play a run of chords back-to-back (cached by content)."""
    events = [
        (i * chord_duration, tuple(chord), chord_duration)
        for i, chord in enumerate(chords)
    ]
    scene.add_sound(str(_cached_wav(events, qpm)))


def progression_to_wav(
    progression: Progression,
    wav_path: Path,
    soundfont: Path = DEFAULT_SOUNDFONT,
    gain: float = 0.8,
    sample_rate: int = 44100,
) -> Path:
    wav_path = Path(wav_path)
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    midi_path = wav_path.with_suffix(".mid")
    progression.to_music21().write("midi", fp=midi_path)
    _fluidsynth(midi_path, wav_path, soundfont, gain, sample_rate)
    return wav_path


def _fluidsynth(
    midi_path: Path,
    wav_path: Path,
    soundfont: Path,
    gain: float,
    sample_rate: int = 44100,
) -> None:
    subprocess.run(
        [
            "fluidsynth",
            "-ni",
            "-g",
            str(gain),
            "-r",
            str(sample_rate),
            "-F",
            str(wav_path),
            str(soundfont),
            str(midi_path),
        ],
        check=True,
        capture_output=True,
    )
