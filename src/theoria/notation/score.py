"""Tier 2: engraved scores as Manim mobjects with per-note addressing."""

from __future__ import annotations

from manimlib import VGroup
from manimlib.mobject.svg.svg_mobject import SVGMobject

from theoria.notation import engrave
from theoria.theme import INK


class _Fragment(SVGMobject):
    def __init__(self, svg_string: str):
        # stroke_width=None keeps the SVG's own stroke widths (the default 0.0
        # would erase Verovio's stroked staff lines and stems).
        super().__init__(
            svg_string=svg_string,
            should_center=False,
            stroke_width=None,
        )


class EngravedScore(VGroup):
    """MusicXML engraved by Verovio; each note is its own submobject.

    The whole group scales/shifts as one; individual notes are addressed with
    `note(id)` for highlighting. `note_ids` is in document (left-to-right)
    order, and `timemap` carries Verovio's playback events (`tstamp` in ms,
    `on`/`off` note-id lists) for audio-synchronized animation.
    """

    def __init__(self, musicxml: str, color_hex: str = INK, **kwargs):
        super().__init__(**kwargs)
        raw_svg, self.timemap = engrave.render_svg(musicxml)
        svg = engrave.preprocess(raw_svg, color_hex)
        self.note_ids: list[str] = engrave.note_ids(svg)
        self.background = _Fragment(engrave.without_notes(svg))
        self._notes = {
            note_id: _Fragment(engrave.isolate(svg, note_id))
            for note_id in self.note_ids
        }
        self.add(self.background, *self._notes.values())

    def note(self, note_id: str) -> SVGMobject:
        return self._notes[note_id]

    def onset_note_ids(self) -> list[tuple[float, list[str]]]:
        """(onset_seconds, note_ids) for each timemap event that starts notes."""
        return [
            (event["tstamp"] / 1000.0, event["on"])
            for event in self.timemap
            if event.get("on")
        ]
