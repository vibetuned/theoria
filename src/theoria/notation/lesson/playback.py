"""Sound and light in sync: every helper here queues ONE sound at the
scene's current time and then lights the matching notes as the music
reaches them (each note lit from its onset to the next).

- `play_row`: a NoteRow's notes in order (and their piano keys);
- `light`: lighting only, at a fixed rate (queue the sound yourself);
- `lit_play`: an EngravedScore already on screen, from its own timemap;
- `perform`: the general form — velocity events (dynamics, accents,
  staccato lengths) plus cues (time, mobjects) and timed actions;
- `walk_beats`: an engraved score with beat counts lighting beat by beat.
"""

from __future__ import annotations

from collections.abc import Callable

from theoria.audio import add_events_sound, add_sequence_sound
from theoria.notation.lesson.rows import Keyboard, NoteRow
from theoria.theme import HIGHLIGHT, INK

TICK = "C7"  # a quiet high piano tick on every beat


def _snapshot(mob) -> list:
    """Every drawn part's colours, to put back exactly (a sharp lit blue
    beside an ink head stays that way)."""
    return [(m, m.get_fill_color(), m.get_stroke_color()) for m in mob.family_members_with_points()]


def _put_back(snapshot) -> None:
    for m, fill, stroke in snapshot:
        m.set_fill(fill, recurse=False)
        m.set_stroke(stroke, recurse=False)


def _settle_note(mob, snapshot, after, keep: bool, i: int) -> None:
    """Return a lit note to its earlier colours (`keep`), to `after` (a
    colour or a function of the index), or to ink."""
    if keep:
        _put_back(snapshot)
    else:
        mob.set_color(after(i) if callable(after) else (after or INK))


def light(scene, row: NoteRow, indices: list[int], seconds_each: float, color=HIGHLIGHT, back=INK, keep: bool = False):
    """Light notes one after another (sound is queued separately, at the
    same rate, just before calling this). Each note goes back to `back`
    — or, with `keep=True`, to the colours it had before."""
    previous, saved = None, None
    for i in indices:
        if previous is not None and row.notes[previous] is not None:
            _settle_note(row.notes[previous], saved, back, keep, previous)
        if row.notes[i] is not None:
            saved = _snapshot(row.notes[i])
            row.notes[i].set_color(color)
        previous = i
        scene.wait(seconds_each)
    if previous is not None and row.notes[previous] is not None:
        _settle_note(row.notes[previous], saved, back, keep, previous)


def play_row(
    scene,
    row: NoteRow,
    pitches: list[str],
    keyboard: Keyboard | None = None,
    seconds: float = 0.6,
    order=None,
    after: str | Callable[[int], str] | None = None,
    keep: bool = False,
    color=HIGHLIGHT,
):
    """Sound the notes (in `order`, default left to right), lighting each
    note — and its key — while it sounds. Afterwards a note returns to
    ink, to `after` (a colour, or a function of the note index), or with
    `keep=True` to the colour it had before (a blue raised note stays blue)."""
    order = list(order if order is not None else range(len(pitches)))
    add_sequence_sound(scene, [pitches[i] for i in order], note_duration=1.0, qpm=60 / seconds)
    for i in order:
        saved = _snapshot(row.notes[i]) if keep else None
        row.notes[i].set_color(color)
        if keyboard is not None:
            keyboard.press(pitches[i])
        scene.wait(seconds)
        _settle_note(row.notes[i], saved, after, keep, i)
        if keyboard is not None:
            keyboard.release(pitches[i])


def lit_play(scene, score, events, seconds_per_quarter: float = 0.5, color=HIGHLIGHT, tail: float = 0.6):
    """Play an EngravedScore that is already on screen: sound + each onset
    lit at its time (no fade-in, no scroll — lesson snippets fit). Events
    may carry velocities (see theoria.audio.add_events_sound)."""
    add_events_sound(scene, events)
    onsets = [(t * seconds_per_quarter, ids) for t, ids in score.onset_note_ids()]
    clock = 0.0
    previous: list[str] = []
    for t, ids in onsets:
        if t > clock + 0.01:
            scene.wait(t - clock)
            clock = t
        for note_id in previous:
            score.note(note_id).set_color(INK)
        for note_id in ids:
            score.note(note_id).set_color(color)
        previous = ids
    end = max((e[0] + e[2] for e in events), default=clock)
    scene.wait(max(end - clock, 0.0) + tail)
    for note_id in previous:
        score.note(note_id).set_color(INK)


def perform(scene, events, cues, actions=(), tail: float = 0.5, color=HIGHLIGHT, rest=INK):
    """Sound `events` — (start s, pitches, length s[, velocity]); 'click'
    is a wood block — and, in sync, light each cue's mobjects from its
    time to the next cue: cues are (time s, [mobjects]). `actions` are
    (time s, callable) run at their time (move a box, light a count).
    Holds until the last sound ends + `tail`."""
    add_events_sound(scene, events)
    timeline = [(t, 0, mobs) for t, mobs in cues] + [(t, 1, fn) for t, fn in actions]
    timeline.sort(key=lambda item: (item[0], item[1]))
    clock, lit = 0.0, []
    for t, kind, payload in timeline:
        if t > clock + 1e-3:
            scene.wait(t - clock)
            clock = t
        if kind == 1:
            payload()
            continue
        for mob in lit:
            mob.set_color(rest)
        for mob in payload:
            mob.set_color(color)
        lit = list(payload)
    end = max(e[0] + e[2] for e in events)
    scene.wait(max(end - clock, 0.0) + tail)
    for mob in lit:
        mob.set_color(rest)


def walk_beats(scene, score, counts, base_colors, notes, first_q, last_q, spq, velocity_of, tick: str | None = TICK):
    """Sound `notes` (start q, pitch, length q) between quarters first_q and
    last_q with accent velocities `velocity_of(start, length)`, a quiet
    `tick` on every beat, and walk the beat `counts` (from `counts_at`):
    each count lights on its beat (then returns to `base_colors[i]`),
    each note at its onset."""
    chosen = [(s, p, d) for s, p, d in notes if first_q <= s < last_q]
    events = [(s - first_q, (p,), d * 0.95, velocity_of(s, d)) for s, p, d in chosen]
    if tick:
        events += [(b - first_q, (tick,), 0.1, 34) for b in range(int(first_q), int(last_q))]
    add_events_sound(scene, events, qpm=60 / spq)
    by_onset = {round(q, 4): ids for q, ids in score.onset_note_ids()}
    lit: list[str] = []
    t = first_q
    while t < last_q - 1e-6:
        if abs(t - round(t)) < 1e-6 and counts is not None:
            counts[int(round(t))].set_color(HIGHLIGHT)
        ids = by_onset.get(round(t, 4))
        if ids:
            for i in lit:
                score.note(i).set_color(INK)
            for i in ids:
                score.note(i).set_color(HIGHLIGHT)
            lit = ids
        scene.wait(spq / 2)
        t += 0.5
        if abs(t - round(t)) < 1e-6 and counts is not None and int(round(t)) - 1 < len(counts):
            counts[int(round(t)) - 1].set_color(base_colors[int(round(t)) - 1])
    for i in lit:
        score.note(i).set_color(INK)


def countdown(scene, seconds: int = 3, y: float = 0.6, size: float = 110) -> None:
    """A big 3-2-1 on the stage: the student's turn to answer (ear quizzes)."""
    from theoria.notation.lesson.base import words
    from theoria.theme import MUTED

    for k in range(seconds, 0, -1):
        number = words(str(k), size, MUTED, weight="BOLD").move_to((0.0, y, 0.0))
        scene.add(number)
        scene.wait(1.0)
        scene.remove(number)
