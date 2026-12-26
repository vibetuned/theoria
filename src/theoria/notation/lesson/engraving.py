"""Tier 2 lesson music: Verovio-engraved snippets (rhythm, dots, ties,
rests, beams, slurs, ornaments come out right without hand placement).

Two ways to size a snippet:

- `engraved(xml, width=...)`: an EngravedScore sized by WIDTH — for a
  phrase that should fill the stage;
- `EngravedSnippet(xml, staff_space=...)`: sized by STAFF SPACE (so two
  snippets share one size) and centred on its staff, not on Verovio's
  page; it knows its staff lines, measures, bar lines and note heads in
  scene coordinates. `side_by_side` / `stacked` lay out a written and a
  played version (ornaments).

Notes are addressed `score.note(id_or_index)`; light them with
`perform`/`lit_play` (theoria.notation.lesson.playback).
"""

from __future__ import annotations

import numpy as np
from manimlib import RIGHT, VGroup

from theoria.notation import engrave
from theoria.notation.lesson.base import LABEL_SIZE, bold, words
from theoria.notation.score import EngravedScore
from theoria.theme import MUTED


def engraved(musicxml: str, width: float = 10.5, max_height: float = 6.0, y: float = 0.6, x: float = 0.0) -> EngravedScore:
    """An EngravedScore sized for a lesson and placed on the stage. Sized by
    WIDTH: Verovio's page carries margins, so a height target leaves short
    snippets tiny. Tall systems are capped at `max_height` (the page's
    margins count: a two-measure beamed line is ~3.6 tall at width 11)."""
    score = EngravedScore(musicxml)
    score.set_width(width)
    if score.get_height() > max_height:
        score.set_height(max_height)
    score.move_to(np.array([x, y, 0.0]))
    return score


def beat_counts(score: EngravedScore, beats_per_measure: int, y: float, size: float = LABEL_SIZE, color=MUTED) -> VGroup:
    """Count numbers ("1 2 3 4") under each note onset that falls on a beat
    (quarter-note beats), at height `y`, centred under the heads."""
    group = VGroup()
    for q, ids in score.onset_note_ids():
        if abs(q - round(q)) > 1e-6:
            continue
        number = int(round(q)) % beats_per_measure + 1
        x = sum(score.head_x(i) for i in ids) / len(ids)
        group.add(words(str(number), size, color).move_to(np.array([x, y, 0.0])))
    return group


# ---------------------------------------------------------------------------
# What is actually drawn (every fragment also holds Verovio's invisible
# full-page frame, so bounding boxes of fragments are the whole page)


def visible_parts(mob) -> list:
    """Drawn parts of an engraved fragment or score (not the page frame)."""
    return [
        m for m in mob.family_members_with_points()
        if (m.get_fill_opacity() > 0 or m.get_stroke_opacity() > 0)
    ]


def content_box(score: EngravedScore) -> tuple[float, float]:
    """(bottom, top) of everything actually drawn in an engraved score."""
    parts = [m for m in visible_parts(score) if m.get_height() < score.get_height() * 0.9]
    return min(m.get_bottom()[1] for m in parts), max(m.get_top()[1] for m in parts)


def note_top(score: EngravedScore, note_id: str) -> float:
    """Top of what is drawn for one note (head, stem, flag...)."""
    return max(m.get_top()[1] for m in visible_parts(score.note(note_id)) if m.get_height() < 2.0)


def hide_accidental(score: EngravedScore, note_id: str) -> None:
    """Make an engraved note's accidental invisible. Verovio prints a
    'hidden:' accidental anyway (it ignores print-object="no"), and a
    tied-over note must not repeat its sharp. The accidental is the
    leftmost visible part of the note's fragment."""
    parts = [m for m in visible_parts(score.note(note_id)) if m.get_width() < 1.0]
    parts.sort(key=lambda m: m.get_left()[0])
    if len(parts) > 1 and parts[0].get_right()[0] < parts[1].get_left()[0]:
        parts[0].set_fill(opacity=0).set_stroke(opacity=0)


# ---------------------------------------------------------------------------
# Counting beats under an engraved score


def onset_xs(score: EngravedScore) -> dict[float, float]:
    """Quarter position -> scene x (head centres) of the notes starting there."""
    return {
        round(q, 4): sum(score.head_x(i) for i in ids) / len(ids)
        for q, ids in score.onset_note_ids()
    }


def beat_xs(score: EngravedScore, n_beats: int, beat_q: float = 1.0, end_q: float | None = None) -> list[float]:
    """x of every beat, sounded or not: an onset's x when a note starts on
    the beat, otherwise interpolated between the neighbouring onsets (and
    the final bar line, at quarter `end_q`, when given)."""
    xs = onset_xs(score)
    if end_q is not None:
        right = max(m.get_right()[0] for m in visible_parts(score.background) if m.get_height() < score.get_height() * 0.9)
        xs[round(end_q, 4)] = right - 0.35
    qs = sorted(xs)
    out = []
    for b in range(n_beats):
        q = round(b * beat_q, 4)
        if q in xs:
            out.append(xs[q])
            continue
        before = max((k for k in qs if k < q), default=qs[0])
        after = min((k for k in qs if k > q), default=None)
        if after is None:  # past the last onset: keep the last spacing
            step = (xs[qs[-1]] - xs[qs[-2]]) / (qs[-1] - qs[-2]) if len(qs) > 1 else 0.5
            out.append(xs[before] + (q - before) * step)
        else:
            out.append(xs[before] + (xs[after] - xs[before]) * (q - before) / (after - before))
    return out


def counts_at(xs: list[float], y: float, per_measure: int, colors=None, size: float = 36) -> VGroup:
    """Count numbers 1..per_measure (repeating) at the given x positions;
    `colors(n)` picks the colour of count n (default muted)."""
    group = VGroup()
    for i, x in enumerate(xs):
        n = i % per_measure + 1
        color = colors(n) if colors else MUTED
        group.add(words(str(n), size, color).move_to(np.array([x, y, 0.0])))
    return group


# ---------------------------------------------------------------------------
# Snippets sized by staff space


class EngravedSnippet(EngravedScore):
    """A Verovio-engraved snippet sized by STAFF SPACE (`staff_space`,
    shrunk to fit `max_width`) and centred (`center`) on its staff, not on
    the page canvas. It knows where its staff lines, note heads, measures
    and bar lines are in scene coordinates (parsed from Verovio's SVG,
    page-margin translate included). `spacing` = (spacingLinear,
    spacingNonLinear) tightens or loosens Verovio's note spacing. Notes
    are addressed by index: `note(i)`, `head(i)`."""

    def __init__(self, xml: str, staff_space: float = 0.42, max_width: float = 12.4, center=(0.0, 0.5), spacing=None):
        options = {} if spacing is None else {"spacingLinear": spacing[0], "spacingNonLinear": spacing[1]}
        super().__init__(xml, options=options)
        self.ids = self.note_ids
        self.fragments = self._notes
        g = self.geometry
        self.view, self.lines, self.unit = g.view, g.lines, g.unit
        self.staff_x, self.measures, self.barlines, self.heads = g.staff_x, g.measures, g.barlines, g.heads
        self.ss = min(staff_space, max_width / g.staff_width_ss())
        self.set_width(self.view[2] * self.ss / self.unit)
        middle = self.point((self.staff_x[0] + self.staff_x[1]) / 2, (self.lines[0] + self.lines[-1]) / 2)
        self.shift(np.array([center[0], center[1], 0.0]) - middle)

    def head(self, i: int) -> np.ndarray:
        """Scene point of note i's head centre."""
        return self.point(*self.heads[self.ids[i]])

    def top(self) -> float:
        """y of the top staff line."""
        return self.point(0, self.lines[0])[1]

    def bottom(self) -> float:
        """y of the bottom staff line."""
        return self.point(0, self.lines[-1])[1]

    def measure_span(self, m: int) -> tuple[float, float]:
        x0, x1 = self.measures[m]
        return self.point(x0, 0)[0], self.point(x1, 0)[0]

    def barline_x(self, k: int) -> float:
        return self.point(sum(self.barlines[k]) / 2, 0)[0]

    def staff_left(self) -> np.ndarray:
        """Scene point of the staff's left end, at its middle line."""
        return self.point(self.staff_x[0], (self.lines[0] + self.lines[-1]) / 2)


def staff_width_ss(xml: str) -> float:
    """How many staff spaces wide a snippet's staff engraves (pure: no mobjects)."""
    raw, _ = engrave.render_svg(xml)
    return engrave.snippet_geometry(raw).staff_width_ss()


def engrave_at(xml: str, staff_space: float, left: float, y: float) -> EngravedSnippet:
    """A snippet at an exact staff space, its staff's left end at x=`left`,
    its middle line at `y`."""
    score = EngravedSnippet(xml, staff_space=staff_space, max_width=99.0, center=(0.0, y))
    score.shift(RIGHT * (left - score.staff_left()[0]))
    return score


def side_by_side(scene, written_xml: str, played_xml: str, y: float = 0.25, gap: float = 1.3, width: float = 12.6,
                 staff_space: float = 0.42, keys=("label-written", "label-played")):
    """(written, played, labels): two staves in a row at one staff size,
    the labels (content keys) above each — Gehrkens' "Written | Played"."""
    w1, w2 = staff_width_ss(written_xml), staff_width_ss(played_xml)
    ss = min(staff_space, (width - gap) / (w1 + w2))
    left = -((w1 + w2) * ss + gap) / 2
    written = engrave_at(written_xml, ss, left, y)
    played = engrave_at(played_xml, ss, left + w1 * ss + gap, y)
    labels = VGroup()
    for key, score, w in ((keys[0], written, w1), (keys[1], played, w2)):
        label = bold(scene.t(key), 36, MUTED)
        labels.add(label.move_to(np.array([score.staff_left()[0] + w * ss / 2, score.top() + 3.4 * ss + 0.15, 0.0])))
    return written, played, labels


def stacked(scene, written_xml: str, played_xml: str, staff_space: float = 0.31, width: float = 11.4, also=(),
            keys=("label-written", "label-played")):
    """(written, played, labels): the written staff above the played one,
    left-aligned, labels (content keys) at the left; sized so `played`
    and any alternative realizations (`also`) fit `width`."""
    ss = min(staff_space, width / max(staff_width_ss(x) for x in (played_xml, *also)))
    left = -width / 2 + 0.75
    played = engrave_at(played_xml, ss, left, -0.95)
    written = engrave_at(written_xml, ss, left, 1.25)
    labels = VGroup()
    for key, score in ((keys[0], written), (keys[1], played)):
        label = bold(scene.t(key), 32, MUTED)
        labels.add(label.move_to(np.array([left - 0.3 - label.get_width() / 2, score.staff_left()[1], 0.0])))
    return written, played, labels


def note_cues(score: EngravedScore, cues, offset: int = 0):
    """Token cues (time, [note indices]) -> mobject cues on `score` for
    `perform` (offset: where the tokens' first note sits in the score)."""
    return [(t, [score.note(i + offset) for i in idx]) for t, idx in cues]
