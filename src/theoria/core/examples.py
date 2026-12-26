"""Book examples: OMR'd MusicXML from the 1922 edition, as scene material.

A module keeps the examples it uses under its own `examples/` directory
(sourced from the public-domain scan). Scenes engrave them through Tier 2
(EngravedScore) and play them through events derived here — music21 stays
behind this wrapper.
"""

from __future__ import annotations

import re
from pathlib import Path

from music21 import converter

Event = tuple[float, tuple[str, ...], float]


def load_example(path: str | Path) -> str:
    """The example's MusicXML text (feed to EngravedScore)."""
    return Path(path).read_text()


# Old-style cancellations (♮♯ after a double sharp, ♮♭ after a double flat):
# music21 maps these accidental names to alter 0 and silently drops the
# sharp/flat that <alter> carries — G# minor's descending F# came out as F
# natural in answer keys and lesson audio. Verovio reads <alter> correctly,
# so only the music21 side needs the plain modern accidental.
_COMPOUND_ACCIDENTALS = {
    "<accidental>natural-sharp</accidental>": "<accidental>sharp</accidental>",
    "<accidental>natural-flat</accidental>": "<accidental>flat</accidental>",
}


def parse_example(musicxml: str):
    """music21 score of an example's MusicXML, with compound accidentals
    normalized so every pitch keeps its <alter>."""
    for old, new in _COMPOUND_ACCIDENTALS.items():
        musicxml = musicxml.replace(old, new)
    return converter.parseData(musicxml)


def example_pitches(musicxml: str) -> list[str]:
    """All pitches of an example in time order (chords bottom to top)."""
    score = parse_example(musicxml)
    return [
        p.nameWithOctave
        for element in score.chordify().flatten().notes
        for p in sorted(element.pitches, key=lambda q: q.ps)
    ]


def example_events(musicxml: str, seconds_per_quarter: float = 0.5) -> list[Event]:
    """(start, pitches, duration) playback events for an example, all parts
    merged. The default 0.5 s/quarter matches Verovio's timemap tempo, so
    highlights driven by EngravedScore.onset_note_ids() stay in sync."""
    score = parse_example(musicxml)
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


def snippet(spec: str, clef: str = "treble", key: str | None = None) -> str:
    """MusicXML for a short lesson example written in music21 tinyNotation
    ('4/4 c4 d e f g1': c = C4, cc = C5, C = C3; 2 = half, 8. = dotted
    eighth, r4 = rest, c2~ c4 = tie, c#4 / b-4 = accidentals; the octave
    mark comes BEFORE the accidental: c'#4 is C#5, c#'4 silently gives C#4). For
    lesson videos: a few measures, engraved by Verovio (Tier 2), so dots,
    ties, rests and beams come out right without hand placement."""
    from music21 import clef as m21_clef
    from music21 import key as m21_key
    from music21.musicxml.m21ToXml import GeneralObjectExporter

    part = converter.parse(f"tinyNotation: {spec}")
    measures = list(part.getElementsByClass("Measure"))
    first = measures[0]
    for old in first.getElementsByClass("Clef"):
        first.remove(old)
    first.insert(0, m21_clef.BassClef() if clef == "bass" else m21_clef.TrebleClef())
    if key:
        first.insert(0, m21_key.Key(key))
    part.makeNotation(inPlace=True)
    return GeneralObjectExporter().parse(part).decode("utf-8")


def example_measures(musicxml: str, first: int, last: int) -> str:
    """A measure range of an example, re-exported as MusicXML — for showing
    a long schematic table one readable slice at a time."""
    from music21.musicxml.m21ToXml import GeneralObjectExporter

    score = parse_example(musicxml)
    sliced = score.measures(first, last)
    return GeneralObjectExporter().parse(sliced).decode("utf-8")


# ---------------------------------------------------------------------------
# Lesson snippets: tinyNotation tokens, and MusicXML touch-ups for what
# tinyNotation cannot say (articulations, ornaments, slurs, grace notes,
# beaming, printed accidentals, time-signature symbols). Plain text/lxml
# edits, so scenes never touch MusicXML (or music21) themselves.

_TOKEN_BEATS = {"1": 4.0, "2": 2.0, "4": 1.0, "8": 0.5, "16": 0.25, "32": 0.125}


def token_beats(duration: str) -> float:
    """Quarter beats of a token duration: '4' -> 1, '2.' -> 3, '8..' -> 0.875."""
    base = duration.rstrip(".")
    dots = len(duration) - len(base)
    return _TOKEN_BEATS[base] * (2 - 0.5**dots)


def token_spec(time: str, tokens: list[str]) -> str:
    """Pitch:duration tokens -> a tinyNotation spec for `snippet`:
    token_spec('4/4', ['G4:2~', 'G4:4', 'r:4', 'C#5:8.']) ->
    "4/4 g2~ g4 r4 c'#8.". Tokens spell pitches the music21 way ('B-4',
    'F#5'), so they also drive `token_events`; '~' ties to the next. The
    octave mark goes BEFORE the accidental (tinyNotation reads c#'4 as
    C#4)."""
    parts = [time]
    for token in tokens:
        pitch, duration = token.split(":")
        if pitch == "r":
            parts.append(f"r{duration}")
            continue
        letter, middle, octave = pitch[0], pitch[1:-1], int(pitch[-1])
        name = letter.lower() + "'" * (octave - 4) + middle if octave >= 4 else letter.upper() * (4 - octave) + middle
        parts.append(name + duration)
    return " ".join(parts)


VelocityEvent = tuple[float, tuple[str, ...], float, int]


def token_events(
    tokens: list[str],
    spb: float,
    start: float = 0.0,
    velocity: int = 72,
    length: float = 0.92,
    per: dict[int, dict] | None = None,
) -> tuple[list[VelocityEvent], list[tuple[float, list[int]]], float]:
    """(events, cues, end) for a token list at `spb` seconds per beat
    (quarter). events are (start s, pitches, length s, velocity) for
    theoria.audio.add_events_sound; cues are (start s, [note indices]) —
    indices count notes, not rests, in engraving order, so a tie merges
    into one sound that lights every note of the tie. `length` is the
    sounding fraction of each note (staccato is short, legato ≥ 1);
    `per` overrides {note index: {'velocity': v, 'length': f}}."""
    per = per or {}
    events, cues = [], []
    t, index, pending = start, 0, None
    for token in tokens:
        pitch, duration = token.split(":")
        tie = duration.endswith("~")
        beats = token_beats(duration.rstrip("~"))
        if pitch == "r":
            t += beats * spb
            continue
        if pending is None:
            options = per.get(index, {})
            pending = [t, pitch, beats, [index], options.get("velocity", velocity), options.get("length", length)]
        else:
            pending[2] += beats
            pending[3].append(index)
        t += beats * spb
        index += 1
        if not tie:
            t0, p, b, indices, v, fraction = pending
            events.append((t0, (p,), b * spb * fraction, v))
            cues.append((t0, indices))
            pending = None
    return events, cues, t


ORNAMENTS = ("trill-mark", "mordent", "inverted-mordent", "turn")


def decorate(xml: str, marks: dict[int, list[str]] | None = None, slurs=(), graces=()) -> str:
    """Add what tinyNotation cannot write to snippet MusicXML.

    `marks` {note index: [names]}: ornament signs ('trill-mark',
    'mordent', 'inverted-mordent', 'turn'), 'wavy' (a trill's wavy line),
    'fermata', or articulations ('staccato', 'tenuto', 'accent',
    'strong-accent', ...). `slurs` [(first, last)]. `graces` [(index,
    pitch, slashed)]: a small eighth before note `index`, slurred to it
    (slashed = acciaccatura). Indices count the snippet's notes (not
    rests), before any grace note is inserted."""
    import copy

    from lxml import etree

    root = etree.fromstring(xml.encode())
    notes = [n for n in root.iter("note") if n.find("rest") is None]

    def notations(note):
        found = note.find("notations")
        return found if found is not None else etree.SubElement(note, "notations")

    def child(parent, tag):
        found = parent.find(tag)
        return found if found is not None else etree.SubElement(parent, tag)

    for index, names in (marks or {}).items():
        holder = notations(notes[index])
        for name in names:
            if name == "fermata":
                etree.SubElement(holder, "fermata").set("type", "upright")
            elif name in ORNAMENTS:
                etree.SubElement(child(holder, "ornaments"), name)
            elif name == "wavy":
                for kind in ("start", "stop"):
                    line = etree.SubElement(child(holder, "ornaments"), "wavy-line")
                    line.set("type", kind)
                    line.set("number", "1")
            else:
                mark = etree.SubElement(child(holder, "articulations"), name)
                if name == "strong-accent":
                    mark.set("type", "up")
    number = 1
    for first, last in slurs:
        for index, kind in ((first, "start"), (last, "stop")):
            slur = etree.SubElement(notations(notes[index]), "slur")
            slur.set("type", kind)
            slur.set("number", str(number))
        number += 1
    for index, pitch, slashed in graces:
        principal = notes[index]
        grace = copy.deepcopy(principal)
        for tag in ("duration", "notations", "tie", "beam", "dot", "time-modification", "accidental"):
            for el in grace.findall(tag):
                grace.remove(el)
        flag = etree.Element("grace")
        if slashed:
            flag.set("slash", "yes")
        grace.insert(0, flag)
        written = grace.find("pitch")
        written.find("step").text = pitch[0]
        written.find("octave").text = pitch[-1]
        if written.find("alter") is not None:
            written.remove(written.find("alter"))
        grace.find("type").text = "eighth"
        for target, kind in ((grace, "start"), (principal, "stop")):
            slur = etree.SubElement(notations(target), "slur")
            slur.set("type", kind)
            slur.set("number", str(number))
        number += 1
        principal.addprevious(grace)
    # keep the XML declaration and DOCTYPE: music21 (example_events) needs
    # them to recognize MusicXML text; Verovio does not care
    start = re.search(r"<score-(partwise|timewise)", xml)
    prolog = xml[: start.start()] if start else ""
    return prolog + etree.tostring(root, encoding="unicode")


def set_time_symbol(xml: str, symbol: str) -> str:
    """Print the time signature as a sign: 'common' (C) or 'cut' (C|)."""
    return xml.replace("<time>", f'<time symbol="{symbol}">', 1)


_NOTE = re.compile(r"<note>.*?</note>", re.S)


def rebeam(xml: str, groups: list[tuple[int, str]]) -> str:
    """Re-group the beams of a snippet's notes: `groups` is a list of
    (notes in the group, stem direction 'up'/'down'). music21 beams 4/4
    eighths in pairs; groups of four make the stem-direction rule visible."""
    plan = []
    for size, direction in groups:
        for i in range(size):
            kind = "begin" if i == 0 else ("end" if i == size - 1 else "continue")
            plan.append((kind, direction))
    out, last = [], 0
    for match, (kind, direction) in zip(_NOTE.finditer(xml), plan):
        note = match.group(0)
        note = re.sub(r"\s*<stem>\w+</stem>", "", note)
        note = re.sub(r"\s*<beam[^>]*>\w+</beam>", "", note)
        note = note.replace("</type>", f"</type><stem>{direction}</stem><beam number=\"1\">{kind}</beam>", 1)
        out += [xml[last : match.start()], note]
        last = match.end()
    out.append(xml[last:])
    return "".join(out)


def set_accidentals(xml: str, marks: list[str | None]) -> str:
    """Decide which notes of a snippet SHOW an accidental: music21 prints
    one on every altered note, but a lesson may need the second C sharp of
    a measure bare, or a courtesy natural. `marks[i]` is a MusicXML
    accidental name ('sharp', 'natural', ...) or None; 'hidden:sharp'
    writes it with print-object="no" (a tie-stop note: Verovio drops a tie
    whose start shows an accidental and whose stop has none — but it then
    prints the sign anyway, see lesson.hide_accidental). The sounding
    pitch (<alter>) is kept."""
    out, last = [], 0
    for match, mark in zip(_NOTE.finditer(xml), marks):
        note = re.sub(r"\s*<accidental[^>]*>[^<]*</accidental>", "", match.group(0))
        if mark:
            attrs = ' print-object="no"' if mark.startswith("hidden:") else ""
            name = mark.removeprefix("hidden:")
            note = re.sub(r"(</type>(\s*<dot\s*/>)*)", rf"\1<accidental{attrs}>{name}</accidental>", note, count=1)
        out += [xml[last : match.start()], note]
        last = match.end()
    out.append(xml[last:])
    return "".join(out)
