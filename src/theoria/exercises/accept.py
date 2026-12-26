"""Accepted answers: every legal way to fill a four-part exercise's slots.

The practice app used to accept exactly one answer — the model — although
most four-part tasks admit many legal realizations (other doublings, other
octaves of an inner voice): correct work was marked wrong. This module
enumerates, per chord position, the four-voice voicings the course's OWN
rule checker accepts, plus which voicings of neighbouring chords may follow
each other, and writes them as `accepted.json` next to the answer key.

Criterion — "no worse than the model": an alternative is accepted when,
checked under the same assumptions (key, roman label, previous chord), it
triggers no ERROR-level rule the model itself doesn't trigger there. That
makes the accepted set a superset of today's (the model is always in it)
and keeps the export safe where our context reconstruction is imperfect
(an approximate local key in modulations, the seam between independent
cells where the model's own connection is not meant to be checked).
Warnings (style preferences) never reject an answer. A generic spacing
limit (an octave between soprano/alto and alto/tenor, or the model's own
spacing if wider) applies on top.

Only chord positions where the answer is a plain four-voice sonority are
expanded; everything else (passing notes, suspensions, melodies, the
beginner build tasks — all unique by construction) keeps exact matching.

JSON shape (version 1), slot indexes as the app derives them
(theoria.exercises.slots):

    {"version": 1,
     "groups": [{"slots": [3, 4],                 # app slots of this chord
                 "options": [{"1": [64, 67, 72], "2": [48]}, ...],
                 "model": 0}, ...],               # MIDI per staff number
     "links": [{"from": 0, "to": 1, "pairs": [[0, 0], [0, 2], ...]}]}

A group is correct when the given + entered pitches of its slots equal
one option's pitches; a link lists the option pairs allowed between two
consecutive slot groups (absent link = no constraint).
"""

from __future__ import annotations

import inspect
import itertools
import re
from dataclasses import dataclass

from theoria.core import FourPartChord
from theoria.exercises.slots import Note, app_slots, measure_events, measures
from theoria.rules import Severity

MAX_OPTIONS = 160  # per chord position, closest to the model first


@dataclass
class _Position:
    measure: int
    onset: int
    voices: list[Note]  # bass, tenor, alto, soprano (the model)
    fixed: list[bool]  # voice given on the worksheet
    label: str | None
    key: str
    slots: list[int]


def _course(exercise_type: str):
    """(rules module, voice compass) for the generator's course, or None."""
    from theoria.exercises.generators import GENERATORS as schoenberg
    from theoria.exercises.kitson import KITSON_GENERATORS
    from theoria.exercises.kitson2 import KITSON2_GENERATORS

    if exercise_type in KITSON2_GENERATORS:
        from theoria.rules import kitson2 as rules
        from theoria.rules.kitson import VOICE_COMPASS as compass
    elif exercise_type in KITSON_GENERATORS:
        from theoria.rules import kitson as rules
        from theoria.rules.kitson import VOICE_COMPASS as compass
    elif exercise_type in schoenberg:
        from theoria.exercises.realize import VOICE_RANGES as compass
        from theoria.rules import schoenberg as rules
    else:
        return None
    return rules, compass


_KEY_NAME = re.compile(r"(?:to )?([A-G])([#b♯♭-]?) (major|minor):\s*(.*)$")


def _music21_key(letter: str, accidental: str, mode: str) -> str:
    accidental = {"b": "-", "♭": "-", "♯": "#"}.get(accidental, accidental)
    tonic = letter + accidental
    return tonic if mode == "major" else tonic.lower()


class _KeyTracker:
    """Best-effort local key from the labels the generators print:
    'F major: vii°6' (harmony-1: the key from here on), 'to F# minor: i'
    (Kitson II: a new cell in the home key, heading for F# minor), and a
    pivot 'III = VI' (the chord after it is in the other key)."""

    def __init__(self, home: str):
        self.home = self.current = home
        self.destination: str | None = None
        self._switch_after = False

    def read(self, label: str | None) -> tuple[str, str | None]:
        if self._switch_after:
            self.current = (
                self.destination if self.current == self.home and self.destination else self.home
            )
            self._switch_after = False
        if not label:
            return self.current, None
        match = _KEY_NAME.match(label.strip())
        if match:
            key = _music21_key(*match.group(1, 2, 3))
            if label.strip().startswith("to "):
                self.current, self.destination = self.home, key
            else:
                self.current = key
            label = match.group(4)
        if "=" in label:
            self._switch_after = True
            label = label.split("=")[0]
        return self.current, label.strip() or None


def _measure_labels(xml: str) -> list[list[str]]:
    from lxml import etree

    root = etree.fromstring(xml.encode())
    return [
        [w.text or "" for w in m.iter("words")]
        for m in root.find("part").iter("measure")
    ]


def _positions(exercise) -> list[_Position]:
    """Every plain four-voice chord of the answer, in time order."""
    slots = app_slots(exercise.worksheet_musicxml, exercise.answer_musicxml)
    a_measures = measures(exercise.answer_musicxml)
    w_measures = measures(exercise.worksheet_musicxml)
    labels = _measure_labels(exercise.answer_musicxml)
    tracker = _KeyTracker(exercise.key)
    positions = []
    for m, (a_measure, w_measure) in enumerate(zip(a_measures, w_measures)):
        a_events, w_events = measure_events(a_measure), measure_events(w_measure)
        onsets = sorted({e.onset for e in a_events if e.notes})
        measure_labels = labels[m]
        for k, onset in enumerate(onsets):
            label = measure_labels[k] if len(onsets) == len(measure_labels) else (
                measure_labels[0] if len(onsets) == 1 and measure_labels else None
            )
            key, label = tracker.read(label)
            notes = [n for e in a_events if e.onset == onset for n in e.notes]
            if len(notes) != 4:
                continue
            voices = sorted(notes, key=lambda n: n.midi)
            given = [n.midi for e in w_events if e.onset == onset for n in e.notes]
            fixed = []
            for voice in voices:
                hit = voice.midi in given
                if hit:
                    given.remove(voice.midi)
                fixed.append(hit)
            here = [s.index for s in slots if s.measure == m and s.onset == onset]
            positions.append(_Position(m, onset, voices, fixed, label, key, here))
    return positions


def _roman(label: str | None) -> str | None:
    from theoria.rules.schoenberg import _roman_parts

    return label if label and _roman_parts(label) is not None else None


def _chord(voices: list[str], roman: str | None) -> FourPartChord:
    bass, tenor, alto, soprano = voices
    return FourPartChord(soprano, alto, tenor, bass, roman=roman)


def _errors(violations) -> set[str]:
    return {v.rule_id for v in violations if v.severity == Severity.ERROR}


def _midi(name: str) -> int:
    from theoria.core.pitches import semitones_between

    return 12 + semitones_between("C0", name)


def _voicings(position: _Position, compass: dict, rules) -> list[list[str]]:
    """Legal voicings of the position's chord (model first)."""
    model = [v.name for v in position.voices]
    model_midis = [v.midi for v in position.voices]
    spelling = {v.midi % 12: re.sub(r"-?\d+$", "", v.name) for v in position.voices}
    pcs = set(spelling)
    roman = _roman(position.label)
    model_errors = _errors(rules.check_chord(_chord(model, roman), position.key))
    spacing = (
        max(12, model_midis[3] - model_midis[2]),
        max(12, model_midis[2] - model_midis[1]),
    )
    choices = []
    for i, voice_name in enumerate(("bass", "tenor", "alto", "soprano")):
        if position.fixed[i]:
            choices.append([(model[i], model_midis[i])])
            continue
        low, high = (_midi(p) for p in compass[voice_name])
        allowed_pcs = {model_midis[0] % 12} if i == 0 else pcs
        options = [
            (f"{spelling[m % 12]}{m // 12 - 1}", m)
            for m in range(low, high + 1)
            if m % 12 in allowed_pcs
        ]
        if (model[i], model_midis[i]) not in options:  # the model is always legal
            options.append((model[i], model_midis[i]))
        choices.append(options)
    found = []
    for combo in itertools.product(*choices):
        midis = [m for _, m in combo]
        if midis != sorted(midis):
            continue
        if {m % 12 for m in midis} != pcs:
            continue
        if midis[3] - midis[2] > spacing[0] or midis[2] - midis[1] > spacing[1]:
            continue
        names = [n for n, _ in combo]
        if names != model and not _errors(rules.check_chord(_chord(names, roman), position.key)) <= model_errors:
            continue
        found.append(names)
    found.sort(key=lambda v: (v != model, sum(abs(_midi(a) - b) for a, b in zip(v, model_midis))))
    return found[:MAX_OPTIONS]


def _connection_errors(rules, first, second, key) -> set[str]:
    parameters = inspect.signature(rules.check_connection).parameters
    kwargs = {"previous": None} if "previous" in parameters else {}
    return _errors(rules.check_connection(first, second, key, **kwargs))


def accepted_answers(exercise) -> dict | None:
    """The accepted-answers document for an exercise, or None when there is
    nothing to add to exact matching (no four-voice slot with options)."""
    course = _course(exercise.type)
    if course is None:
        return None
    rules, compass = course
    positions = _positions(exercise)
    if not any(p.slots for p in positions):
        return None

    options = [_voicings(p, compass, rules) for p in positions]
    chords = [
        [_chord(v, _roman(p.label)) for v in opts] for p, opts in zip(positions, options)
    ]

    # consecutive positions (same time order, nothing between them in the
    # answer) constrain each other; the model's own connection errors are
    # tolerated, so seams between independent cells don't over-constrain
    allowed: dict[int, set[tuple[int, int]]] = {}
    for i in range(len(positions) - 1):
        a, b = positions[i], positions[i + 1]
        tolerated = _connection_errors(rules, chords[i][0], chords[i + 1][0], b.key)
        allowed[i] = {
            (x, y)
            for x, first in enumerate(chords[i])
            for y, second in enumerate(chords[i + 1])
            if _connection_errors(rules, first, second, b.key) <= tolerated
        }

    # positions without slots are fixed at the model: prune their
    # neighbours to options that connect to the model chord
    keep = [set(range(len(o))) for o in options]
    for i, p in enumerate(positions):
        if p.slots:
            continue
        keep[i] = {0}
        if i > 0:
            keep[i - 1] &= {x for x, y in allowed[i - 1] if y == 0}
        if i + 1 < len(positions):
            keep[i + 1] &= {y for x, y in allowed[i] if x == 0}

    groups, index_of = [], {}
    for i, p in enumerate(positions):
        if not p.slots:
            continue
        kept = sorted(keep[i] | {0})
        index_of[i] = {old: new for new, old in enumerate(kept)}
        groups.append(
            {
                "slots": p.slots,
                "options": [_staff_split(options[i][k], p) for k in kept],
                "model": 0,
                "_position": i,
            }
        )
    if all(len(g["options"]) == 1 for g in groups):
        return None

    links = []
    for g, (first, second) in enumerate(zip(groups, groups[1:])):
        i, j = first["_position"], second["_position"]
        if j != i + 1:
            continue
        pairs = sorted(
            (index_of[i][x], index_of[j][y])
            for x, y in allowed[i]
            if x in index_of[i] and y in index_of[j]
        )
        if len(pairs) < len(first["options"]) * len(second["options"]):
            links.append({"from": g, "to": g + 1, "pairs": [list(p) for p in pairs]})
    for group in groups:
        del group["_position"]
    return {"version": 1, "groups": groups, "links": links}


def _staff_split(voicing: list[str], position: _Position) -> dict[str, list[int]]:
    """MIDI per staff for one voicing: each voice stays on its model staff
    (the grand-staff split puts voices, not pitches, on staves)."""
    split: dict[str, set[int]] = {}
    for model_voice, name in zip(position.voices, voicing):
        split.setdefault(model_voice.staff or "1", set()).add(_midi(name))
    return {staff: sorted(midis) for staff, midis in sorted(split.items())}
