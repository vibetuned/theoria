"""Audio rendering: note events → MIDI (music21) → WAV (FluidSynth CLI).

Scene-facing helpers (`add_pitches_sound`, `add_sequence_sound`) cache WAVs by
content hash under media/audio/, then anchor them at the current scene time
with `Scene.add_sound` — each sound is anchored at its own call, so there is
no cumulative drift to manage.

Dynamics: `add_events_sound` also takes events with a MIDI velocity —
(start, pitches, duration, velocity) — rendered through mido instead of
music21, so accents, sforzandi and the dynamics ladder are really louder or
softer. The pitch name CLICK is a soft wood block on the drum channel (a
beat you can hear without a pitch).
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


def add_events_sound(scene, events, qpm: float = 60.0, gain: float = 0.8) -> None:
    """Play explicit events at the scene's current time (cached by content) —
    for sub-chord rhythm: suspensions, passing tones, anticipations.

    Events are (start, pitches, duration) or, for dynamics,
    (start, pitches, duration, velocity 1-127); times are quarters at
    `qpm` (the default 60 makes them seconds). Velocity events and the
    CLICK pitch go through the mido renderer; plain events keep the
    music21 one."""
    if any(len(e) > 3 for e in events) or any(p == CLICK for e in events for p in e[1]):
        scene.add_sound(str(velocity_events_wav(events, qpm=qpm, gain=gain)))
        return
    scene.add_sound(str(_cached_wav([(s, tuple(p), d) for s, p, d in events], qpm)))


# ---------------------------------------------------------------------------
# Velocity-aware rendering (mido -> .mid -> FluidSynth)

VelocityEvent = tuple[float, tuple[str, ...], float, int]  # start, pitches, duration, velocity

CLICK = "click"  # a pitch name: wood block on the GM drum channel
_CLICK_NOTE, _DRUM_CHANNEL = 76, 9  # GM Hi Wood Block
DEFAULT_VELOCITY = 80
_TICKS = 960  # per beat; one beat = one second (tempo 1,000,000 us)


def _in_seconds(events, qpm: float) -> list[VelocityEvent]:
    """Events as (start s, pitches, length s, velocity), rounded for caching."""
    k = 60.0 / qpm
    return [
        (
            round(e[0] * k, 4),
            tuple(e[1]),
            round(e[2] * k, 4),
            int(e[3]) if len(e) > 3 else DEFAULT_VELOCITY,
        )
        for e in events
    ]


def events_to_midi(events, qpm: float = 60.0):
    """A mido MidiFile for (start, pitches, duration[, velocity]) events
    (quarters at `qpm`): piano on channel 0, CLICK on the drum channel."""
    import mido

    from theoria.core.spelling import midi_number

    timeline = []
    for start, pitches, seconds, velocity in _in_seconds(events, qpm):
        for pitch in pitches:
            channel, note = (_DRUM_CHANNEL, _CLICK_NOTE) if pitch == CLICK else (0, midi_number(pitch))
            on, off = round(start * _TICKS), round((start + seconds) * _TICKS)
            timeline.append((on, 1, mido.Message("note_on", channel=channel, note=note, velocity=velocity)))
            timeline.append((off, 0, mido.Message("note_off", channel=channel, note=note, velocity=0)))
    timeline.sort(key=lambda item: (item[0], item[1]))
    midi = mido.MidiFile(ticks_per_beat=_TICKS)
    track = mido.MidiTrack()
    midi.tracks.append(track)
    track.append(mido.MetaMessage("set_tempo", tempo=1_000_000))  # one beat = one second
    track.append(mido.Message("program_change", channel=0, program=0))
    now = 0
    for tick, _, message in timeline:
        track.append(message.copy(time=tick - now))
        now = tick
    return midi


def velocity_events_wav(events, qpm: float = 60.0, gain: float = 0.8, soundfont: Path = DEFAULT_SOUNDFONT) -> Path:
    """Render velocity events to a cached WAV (see `events_to_midi`)."""
    key = _in_seconds(events, qpm)
    digest = hashlib.md5(repr(("velocity-v1", key, gain)).encode()).hexdigest()[:16]
    wav_path = MEDIA_DIR / "audio" / f"vel-{digest}.wav"
    if not wav_path.exists():
        wav_path.parent.mkdir(parents=True, exist_ok=True)
        midi_path = wav_path.with_suffix(".mid")
        events_to_midi(events, qpm).save(str(midi_path))
        _fluidsynth(midi_path, wav_path, soundfont, gain)
    return wav_path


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
