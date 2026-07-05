"""Audio rendering: progression → MIDI (music21) → WAV (FluidSynth CLI)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from theoria.core import Progression
from theoria.paths import DEFAULT_SOUNDFONT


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
    return wav_path
