"""events_to_wav: overlapping events render, duration matches content."""

import wave

from theoria.audio import events_to_wav


def test_events_to_wav(tmp_path):
    events = [
        (0.0, ("C2",), 2.0),
        (1.0, ("C3", "G3"), 1.0),  # overlaps the fundamental
    ]
    wav_path = events_to_wav(events, tmp_path / "events.wav", qpm=60)
    assert wav_path.exists()
    with wave.open(str(wav_path)) as w:
        duration = w.getnframes() / w.getframerate()
    assert 2.0 <= duration <= 8.0  # 2s of content + release tail
