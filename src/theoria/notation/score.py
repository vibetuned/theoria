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
        self._x_fractions = engrave.note_x_fractions(svg)
        self.background = _Fragment(engrave.without_notes(svg))
        self._notes = {
            note_id: _Fragment(engrave.isolate(svg, note_id))
            for note_id in self.note_ids
        }
        self.add(self.background, *self._notes.values())

    def note(self, note_id: str) -> SVGMobject:
        return self._notes[note_id]

    def note_scene_x(self, note_id: str) -> float:
        """The note's horizontal scene position. Every fragment shares the
        sentinel's full-canvas bounding box (they stay registered that
        way), so this maps the note's SVG x-fraction through the group's
        CURRENT bounding box instead of asking the fragment."""
        fraction = self._x_fractions.get(note_id, 0.5)
        return self.get_left()[0] + fraction * self.get_width()

    def onset_note_ids(self) -> list[tuple[float, list[str]]]:
        """(onset_QUARTERS, note_ids) for each timemap event that starts
        notes. Quarter positions (Verovio's qstamp) share a clock with
        `example_events`, so sync survives tempo marks inside the file —
        a tstamp-based clock drifts whenever the MusicXML carries its own
        tempo (the Gardner scale plates say 80, not Verovio's default 120)."""
        return [
            (
                event["qstamp"]
                if event.get("qstamp") is not None
                else event["tstamp"] / 500.0,
                event["on"],
            )
            for event in self.timemap
            if event.get("on")
        ]


def scroll_play(
    scene,
    score: EngravedScore,
    events=None,
    seconds_per_quarter: float = 0.5,
    height: float = 3.0,
    usable_width: float = 12.5,
    center_y: float = 0.4,
    playhead_x: float = -3.0,
    highlight_hex: str | None = None,
    tail_seconds: float = 0.8,
) -> None:
    """Present a score at a READABLE size: scale to `height`, light each
    note at its onset, and — when the system is wider than the frame —
    scroll it leftward so the sounding notes ride near `playhead_x`.

    `events` (from `example_events(xml, seconds_per_quarter)`) are queued
    AFTER the fade-in, so the sound starts exactly when the first onset
    lights. Onsets come from the same Verovio timemap, rescaled from its
    native 0.5 s/quarter — sound and light stay together. Notes are lit
    instantly at their onset (the previous onset's return to ink) while
    the scroll advances at constant speed between onsets."""
    from manimlib import LEFT, FadeIn, linear

    from theoria.audio import add_events_sound
    from theoria.theme import HIGHLIGHT

    highlight = highlight_hex or HIGHLIGHT
    score.set_height(height)
    scrolling = score.get_width() > usable_width
    if scrolling:
        # left edge at the frame's left, vertically centred on center_y
        left_edge = -usable_width / 2
        score.shift(
            (left_edge - score.get_left()[0], center_y - score.get_center()[1], 0.0)
        )
    else:
        score.move_to((0.0, center_y, 0.0))
    scene.play(FadeIn(score), run_time=0.6)
    if events:
        add_events_sound(scene, events)

    # onsets are quarter positions — the same clock example_events uses
    onsets = [(t * seconds_per_quarter, ids) for t, ids in score.onset_note_ids()]
    if not onsets:
        return

    # scroll targets, one per onset, measured at the INITIAL placement:
    # onset i's notes reach the playhead exactly when they light, because
    # each inter-onset gap glides from target[i] to target[i+1] — the
    # scroll speed IS the music's note spacing over its note timing
    targets = [0.0] * len(onsets)
    if scrolling:
        # uncapped: even the final note rides into the playhead (karaoke
        # style) — blank paper trailing in beats a scroll that stalls
        for index, (_, ids) in enumerate(onsets):
            head = max(score.note_scene_x(i) for i in ids)
            targets[index] = max(head - playhead_x, 0.0)

    if onsets[0][0] > 0.02:
        scene.wait(onsets[0][0])
    shifted = 0.0
    previous_ids: list[str] = []
    for index, (t, ids) in enumerate(onsets):
        for note_id in previous_ids:
            score.note(note_id).set_color(INK)
        for note_id in ids:
            score.note(note_id).set_color(highlight)
        previous_ids = ids
        next_t = onsets[index + 1][0] if index + 1 < len(onsets) else t + tail_seconds
        gap = max(next_t - t, 0.0)
        delta = (
            max(targets[index + 1] - shifted, 0.0)
            if index + 1 < len(onsets)
            else 0.0
        )
        if delta > 0.01 and gap > 0.02:
            scene.play(
                score.animate.shift(LEFT * delta), run_time=gap, rate_func=linear
            )
            shifted += delta
        elif gap > 0.02:
            scene.wait(gap)
    for note_id in previous_ids:
        score.note(note_id).set_color(INK)
    scene.wait(tail_seconds)
