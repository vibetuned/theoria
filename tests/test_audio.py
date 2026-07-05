"""Audio pipeline: progression to WAV via FluidSynth."""

import wave

from theoria.audio import progression_to_wav


def test_wav_render(progression, tmp_path):
    wav_path = progression_to_wav(progression, tmp_path / "prog.wav")
    assert wav_path.exists()
    with wave.open(str(wav_path)) as w:
        duration = w.getnframes() / w.getframerate()
    # 4 seconds of chords plus the instrument's release tail
    assert 4.0 <= duration <= 10.0
