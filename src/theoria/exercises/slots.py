"""The practice app's slot model, mirrored so the build can check it.

The Midi Stroke theory app (scripts/build-course-manifest.mjs `countSlots`,
src/utils/musicxml.ts `parseExercise`) turns a worksheet/answer pair into
SLOTS: chord-events the student must complete by playing pitches. It has no
text entry, so an exercise with zero slots can't be answered at all (the
old interval- and cadence-naming sheets shipped that way). Keep this in
sync with the app — slot indexes here are the app's slot indexes, which is
what `accepted.json` (theoria.exercises.accept) refers to.

Per measure: when worksheet and answer have the same number of events and
each worksheet event is a pitch-subset of its counterpart (a rest is the
empty set), every incomplete event is a slot ("pairwise"). Otherwise the
"union fallback" applies: an answer event is a slot when it holds a pitch
absent from the whole worksheet measure.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from lxml import etree

_STEP_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_ALTER_TEXT = {-2: "--", -1: "-", 0: "", 1: "#", 2: "##"}


@dataclass
class Note:
    midi: int
    name: str  # music21 spelling, e.g. "F#4", "B-3"
    staff: str | None


@dataclass
class Event:
    """One chord-event of a measure (the app's unit), with its onset in
    divisions from the measure start (per-voice cursor, as the app's
    playback computes it)."""

    notes: list[Note]
    staff: str | None
    onset: int
    duration: int

    @property
    def midis(self) -> set[int]:
        return {n.midi for n in self.notes}


@dataclass
class Slot:
    index: int
    measure: int  # 0-based
    event: int  # 0-based within the measure
    staff: str | None
    onset: int
    given: set[int] = field(default_factory=set)
    answer: set[int] = field(default_factory=set)


def _note(el) -> Note | None:
    pitch = el.find("pitch")
    if pitch is None:
        return None
    step = pitch.findtext("step", "C")
    alter = int(float(pitch.findtext("alter", "0") or 0))
    octave = int(pitch.findtext("octave", "4"))
    return Note(
        midi=(octave + 1) * 12 + _STEP_PC[step] + alter,
        name=f"{step}{_ALTER_TEXT.get(alter, '')}{octave}",
        staff=el.findtext("staff"),
    )


def measure_events(measure) -> list[Event]:
    """The measure's chord-events in document order, with onsets."""
    groups: list[list] = []
    for el in measure.findall("note"):  # direct children, as the app does
        if el.find("chord") is not None and groups:
            groups[-1].append(el)
        else:
            groups.append([el])
    cursor: dict[str, int] = {}
    events = []
    for group in groups:
        first = group[0]
        voice = first.findtext("voice", "")
        duration = int(first.findtext("duration", "0") or 0)
        onset = cursor.get(voice, 0)
        cursor[voice] = onset + duration
        notes = [n for n in map(_note, group) if n is not None]
        events.append(Event(notes, first.findtext("staff"), onset, duration))
    return events


def measures(xml: str) -> list:
    root = etree.fromstring(xml.encode())
    part = root.find("part")
    return list(part.iter("measure"))


def app_slots(worksheet_xml: str, answer_xml: str) -> list[Slot]:
    """The app's slots, in the app's order (see module docstring)."""
    worksheet, answer = measures(worksheet_xml), measures(answer_xml)
    if len(worksheet) != len(answer):
        raise ValueError(f"measure count {len(worksheet)} != {len(answer)}")
    slots: list[Slot] = []
    for m, (w_measure, a_measure) in enumerate(zip(worksheet, answer)):
        w_events = [e.midis for e in measure_events(w_measure)]
        a_events = measure_events(a_measure)
        pairwise = len(w_events) == len(a_events) and all(
            w <= a.midis for w, a in zip(w_events, a_events)
        )
        union = set().union(*w_events) if w_events else set()
        for j, event in enumerate(a_events):
            answer_set = event.midis
            given = w_events[j] if pairwise else answer_set & union
            if answer_set and len(given) < len(answer_set):
                slots.append(
                    Slot(len(slots), m, j, event.staff, event.onset, set(given), answer_set)
                )
    return slots


def count_slots(worksheet_xml: str, answer_xml: str) -> int:
    """Number of fillable slots the app derives (see module docstring)."""
    return len(app_slots(worksheet_xml, answer_xml))
