"""Book examples: OMR'd MusicXML from the 1922 edition, as scene material.

A module keeps the examples it uses under its own `examples/` directory
(sourced from the public-domain scan). Scenes engrave them through Tier 2
(EngravedScore) and play them through events derived here — music21 stays
behind this wrapper.
"""

from __future__ import annotations

from pathlib import Path

from music21 import converter

Event = tuple[float, tuple[str, ...], float]


def load_example(path: str | Path) -> str:
    """The example's MusicXML text (feed to EngravedScore)."""
    return Path(path).read_text()


def example_events(musicxml: str, seconds_per_quarter: float = 0.5) -> list[Event]:
    """(start, pitches, duration) playback events for an example, all parts
    merged. The default 0.5 s/quarter matches Verovio's timemap tempo, so
    highlights driven by EngravedScore.onset_note_ids() stay in sync."""
    score = converter.parseData(musicxml)
    events = []
    for element in score.chordify().flatten().notes:
        events.append(
            (
                float(element.offset) * seconds_per_quarter,
                tuple(p.nameWithOctave for p in element.pitches),
                float(element.quarterLength) * seconds_per_quarter,
            )
        )
    return events


def example_measures(musicxml: str, first: int, last: int) -> str:
    """A measure range of an example, re-exported as MusicXML — for showing
    a long schematic table one readable slice at a time."""
    from music21.musicxml.m21ToXml import GeneralObjectExporter

    score = converter.parseData(musicxml)
    sliced = score.measures(first, last)
    return GeneralObjectExporter().parse(sliced).decode("utf-8")
