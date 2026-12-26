"""Short lesson videos: one idea per video, readable on a phone.

The house style for theoria lesson videos (CLAUDE.md, "Lesson videos —
house style"). Import everything from here: `from theoria.notation.lesson
import LessonScene, NoteRow, ...`.

Scene and text (`base`)
    LessonScene        base scene: `t(key)` content text, `title(tag=False)`,
                       `caption(key)`, `say(key)` ... `settle()` (a caption
                       that runs while music plays, then holds the rest of
                       its reading time), `clear_stage()`, `remember()`.
                       `title(key, tag=True)` shrinks the title into a
                       top-left tag so the stage can use the title band.
    words / italic / bold / big    house text (lesson font, explicit colour)
    wrap, reading_time, split_list
    sizes and zones    TITLE_SIZE CAPTION_SIZE LABEL_SIZE SMALL_SIZE;
                       STAGE_TOP (STAGE_TOP_TAGGED under a tag), STAGE_BOTTOM

Tier 1 — drawn music at known positions (`rows`): pitch lessons
    NoteRow            notes / intervals / chords on one big staff; tidy
                       accidentals ('Bn4' draws a natural); `place(x, y)`,
                       `labels_under` (indexed like the row), `tones(i)`,
                       `signs(i)`, `add_sign(i)`, `label_between`
    row_of             a whole-note NoteRow placed by its staff centre
    note_on            one notehead (+ ledgers) on a bare Staff
    Keyboard           piano keys: press/release/dot/letter(names=...);
                       half_step_count numbers the keys of an interval
    step_marks         W/H marks between scale notes (labels translatable)
    bracket, degree_band, line_glow, time_signature
    scale_pitches, scale_of, raised, signature_letters, SIGNATURES,
    midi_number, pitch_label      spelling without music21 (theoria.core.spelling)

Tier 2 — Verovio engravings (`engraving`): rhythm, beams, ties, slurs,
ornaments, rests — anything with real notation
    engraved           an EngravedScore sized by WIDTH (a phrase)
    EngravedSnippet    sized by STAFF SPACE, centred on its staff; knows
                       its staff lines, heads, measures, bar lines
    engrave_at, side_by_side, stacked, staff_width_ss   written/played layouts
    snippet, token_spec, decorate, set_time_symbol, rebeam, set_accidentals
                       MusicXML for snippets (theoria.core.examples): write
                       tokens ('G4:2~'), then add marks/slurs/graces
    beat_counts, beat_xs, counts_at, content_box, note_top, hide_accidental
    score.dim(0.3)     fade an engraving (score.note(i) too); never through a
                       parent group's set_opacity (Verovio's page frame
                       would show as a dark box)

Sound in sync (`playback`; audio is engine-free theoria.audio)
    play_row           a NoteRow note by note (+ keys); after=/keep= colours
    light              lighting only, at a fixed rate
    lit_play           an EngravedScore lit from its own timemap
    perform            velocity events + cues + timed actions — dynamics,
                       accents, staccato lengths, a 'click' beat
    token_events       (events, cues) from tokens, ties merged, per-note
                       velocity/length; note_cues maps cues onto a snippet
    walk_beats         beat counts lighting beat by beat under a score
    add_events_sound   (theoria.audio) accepts (start, pitches, dur, velocity)

Which tier? Tier 1 when the lesson is about WHERE notes sit (staff
degrees, accidentals, intervals, chords, keys) — you can label and colour
every part. Tier 2 when rhythm or notation itself is the point — Verovio
gets beams, dots, ties and ornaments right.
"""

from theoria.audio import CLICK, add_events_sound
from theoria.core.examples import (
    decorate,
    rebeam,
    set_accidentals,
    set_time_symbol,
    snippet,
    token_beats,
    token_events,
    token_spec,
)
from theoria.core.spelling import (
    SIGNATURES,
    midi_number,
    pitch_label,
    raised,
    scale_of,
    scale_pitches,
    signature_letters,
)
from theoria.notation.lesson.base import (
    CAPTION_CHARS,
    CAPTION_SIZE,
    CAPTION_Y,
    LABEL_SIZE,
    SMALL_SIZE,
    STAGE_BOTTOM,
    STAGE_TOP,
    STAGE_TOP_TAGGED,
    TAG_SIZE,
    TITLE_SIZE,
    TITLE_Y,
    LessonScene,
    big,
    bold,
    italic,
    reading_time,
    split_list,
    words,
    wrap,
)
from theoria.notation.lesson.engraving import (
    EngravedSnippet,
    beat_counts,
    beat_xs,
    content_box,
    counts_at,
    engrave_at,
    engraved,
    hide_accidental,
    note_cues,
    note_top,
    onset_xs,
    side_by_side,
    stacked,
    staff_width_ss,
    visible_parts,
)
from theoria.notation.lesson.playback import (
    TICK,
    countdown,
    light,
    lit_play,
    perform,
    play_row,
    walk_beats,
)
from theoria.notation.lesson.rows import (
    Keyboard,
    NoteRow,
    bracket,
    degree_band,
    half_step_count,
    line_glow,
    note_on,
    row_of,
    step_marks,
    tidy_accidentals,
    time_signature,
)

__all__ = [
    # base
    "CAPTION_CHARS", "CAPTION_SIZE", "CAPTION_Y", "LABEL_SIZE", "SMALL_SIZE", "STAGE_BOTTOM", "STAGE_TOP",
    "STAGE_TOP_TAGGED", "TAG_SIZE", "TITLE_SIZE", "TITLE_Y", "LessonScene", "big", "bold", "italic",
    "reading_time", "split_list", "words", "wrap",
    # rows (Tier 1) and spelling
    "Keyboard", "NoteRow", "bracket", "degree_band", "half_step_count", "line_glow", "note_on", "row_of",
    "step_marks", "tidy_accidentals", "time_signature", "SIGNATURES", "midi_number", "pitch_label", "raised",
    "scale_of", "scale_pitches", "signature_letters",
    # engraving (Tier 2) and snippet MusicXML
    "EngravedSnippet", "beat_counts", "beat_xs", "content_box", "counts_at", "engrave_at", "engraved",
    "hide_accidental", "note_cues", "note_top", "onset_xs", "side_by_side", "stacked", "staff_width_ss",
    "visible_parts", "decorate", "rebeam", "set_accidentals", "set_time_symbol", "snippet", "token_beats",
    "token_events", "token_spec",
    # playback
    "CLICK", "TICK", "add_events_sound", "countdown", "light", "lit_play", "perform", "play_row", "walk_beats",
]
