# theoria — music theory learning platform

Manim-animated concept videos + exercise generators, organized as courses grounded in
books. First course: `courses/harmony-1` (modernized curriculum after Schoenberg's
Harmonielehre, 3rd ed. 1922 — public domain German source).

## Commands

- `uv run pytest` — run tests
- `PYGLET_SHADOW_WINDOW=0 uv run manimgl <file> <Scene> -w -l` — render scene to file
  (480p test quality; `--hd` for finals). **PYGLET_SHADOW_WINDOW=0 is required**: the
  pyglet shadow GL window otherwise collides with manimgl's standalone render context
  (X errors, exit 1). The `theoria` CLI sets it automatically.
- `uv run theoria --help` — project CLI (rendering, worksheets, checking)

## Architecture rules

- **Engine**: ManimGL 1.7.2 (3b1b's manim, `manimlib` imports), pinned. All manim
  imports live inside `theoria.notation` and scene files — nowhere else — so an
  engine swap stays cheap. (`setuptools<81` and `audioop-lts` are required shims for
  manimgl on Python 3.13; do not remove them.)
- **Theory correctness**: music21 is the engine (roman numerals, voice-leading checks,
  figured bass, MusicXML I/O). It never leaks above `theoria.core` — domain code uses
  our thin wrappers.
- **Interchange format**: MusicXML for all musical content (exercises, answers,
  engraving input).
- **Notation, two tiers, one glyph source (Bravura)**:
  - Tier 1 (`theoria.notation.glyphs`, `staff`): didactic build-ups from
    fontTools-extracted Bravura outlines + SMuFL metadata (`assets/smufl/`). Never
    render music glyphs through Pango `Text` — PUA font fallback silently substitutes
    wrong fonts (verified: U+E050 falls back to Linux Libertine).
  - Tier 2 (`theoria.notation.score`): real engraved examples via music21 → MusicXML →
    Verovio SVG → per-id mobjects (lxml splits `<g id>` subtrees; `xmlIdSeed` makes
    ids deterministic).
- **Theme (paper + ink)**: videos render on a warm paper background (#fbfaf6)
  with ink-dark scores. The palette lives in `theoria.theme` (plain hex strings,
  engine-free): INK, MUTED, HIGHLIGHT, BLUE, ORANGE, RED. `custom_config.yml` at
  the repo root mirrors BACKGROUND (camera) and INK (manim's `white`, the default
  Text/mobject color) — keep the two in sync. manimgl only reads it from the CWD,
  so render from the repo root (the CLI and `theoria build` force this). Scenes
  import accent colors from `theoria.theme`, never manimlib color constants.
- **manimgl `Arrow` is fill-based**: color arrows with `fill_color=`;
  `stroke_color=` is silently ignored (stroke_width is 0).
- **Units**: staff spaces everywhere in notation code. 1 staff space = 0.25 em
  = 250 Bravura font units. Per SMuFL registration, a glyph's origin sits on the
  baseline = the middle of the staff's bottom line.
- **Audio**: mido → .mid → FluidSynth CLI (`/usr/share/sounds/sf2/FluidR3_GM.sf2`)
  → WAV → `Scene.add_sound`.
- **Content/code separation (i18n)**: all lesson/exercise prose lives in
  `courses/*/modules/*/content/<lang>/` files, never in Python. Scenes import content.
- **Book citations**: rule checkers carry citations to the 1922 German edition
  (page numbers). OCR page numbers after p. 416 are unreliable — verify against the
  scan (archive.org/details/harmonielehre00asch) before adding citations.
- **Copyright**: never quote the Carter English translation (copyrighted). Original
  English prose only; quoting/translating the PD 1922 German text is fine.
- **Exercises**: `Generator.generate(params, rng_seed)` must be deterministic per seed.
  Checkers return structured `Violation` objects that reference rule ids and citations
  from `theoria.rules`.
- **Layout: sources in `courses/`, outputs in `build/`.** A module directory
  (`courses/<course>/modules/NN-slug/`) holds everything it is made of:
  `module.yaml` (title, book mapping, lessons, exercise configs),
  `content/<lang>/*.md` (prose + narration), `scenes.py`. `theoria build
  <module-dir>` renders the mirrored output tree
  `build/<course>/<module>/{exercises,videos}/` — generated, gitignored, never
  committed. Nothing generated lives anywhere else; no stray `artifacts/` or
  top-level `media/` outputs.
- **Worksheets are MusicXML, never PDF.** Each exercise saves as
  `exercises/<type>/<id>/` containing `exercise.yaml` (params, seed, source
  citations), `worksheet.musicxml`, `answer.musicxml`. Exercise MusicXML is a
  grand staff (one part, two staves, brace): chords of 4+ tones put the top
  three (the triad) in the treble and the rest in the bass, keyboard style;
  smaller groups split by register at middle C (`_split_pitches` in
  `theoria.exercises.generators`). Tests reason about whole chords via
  `conftest.sonorities`. Every example and
  exercise carries source records (work, edition, pages). Answer keys are the
  reference MusicXML for the external piano practice app — theoria has no
  grading interface by design. Where the answer isn't unique (four-part
  writing), `build_module` also writes `accepted.json`
  (`theoria.exercises.accept`): every voicing per chord position that the
  course's own checker accepts ("no new ERROR vs the model"), plus allowed
  transitions between neighbouring chords; Midi Stroke accepts any of them.
- **Scene divider comments** (required by the review plugin): every logical beat in
  a scene's `construct()` starts with `# {[N]} Checkpoint: <description>`, numbered
  sequentially from 1 within the scene. Never use ad-hoc divider comments.
- **Chord-row layout**: never hand-pick x positions for chord rows on a grand
  staff — use `grand_staff_for(n_slots)` (theoria.notation.staff), which sizes the
  system by chord count (full size ≤7 chords, 4/5 above, 3/4 from 10, 2/3 from 13)
  and returns in-bounds x positions. Hand-picked positions have already caused
  notes rendered outside the system once.
- **Early-chapter noteheads**: prefer SMuFL note-name noteheads (U+E150–E1AF,
  letter inside the head — `NamedNotehead` in `theoria.notation.glyphs`) when a
  lesson first introduces pitches; switch to plain noteheads once reading is assumed.
- **Lesson videos — house style** (`theoria.notation.lesson`, first used by
  rudiments-1): scenes subclass `LessonScene`; one idea per video (~25–60 s);
  ALL on-screen words come from the lesson's content file, section
  `## On screen (video: <Scene>)` with `- key: text` lines (`self.t(key)`,
  `self.caption(key)`, `self.remember()`), never from scenes.py — that is
  what makes `THEORIA_LANG=de` renders possible. Captions ≥ 36 pt in the
  caption band, held for their reading time; every caption points at
  something drawn or heard; each video ends on a "remember" card. Music is
  big (`NoteRow` staff space ≥ 0.36, `engraved()` sizes snippets by width);
  short rhythm examples are tinyNotation `snippet()`s engraved by Verovio.
  The kit is the package `theoria.notation.lesson` (its `__init__`
  docstring lists every helper). Final renders: `--quality high` (1080p) —
  4K is wasted on these lessons.
- **Four-part harmony lessons** use `theoria.notation.chords.ChordStaff`
  (grand staff, S/A treble + T/B bass, both key signatures, numerals,
  voice-leading lines, motion arrows, interval brackets, `note_between` /
  `tie` for decorations, `play_chords` / `play_voice`) with
  `self.title(tag=True)` — the system fits itself between the title tag and
  a two-line caption. Every four-part chord a video shows is declared in
  the module-level `CHORD_EXAMPLES` dict of scenes.py and checked by
  `tests/test_scene_examples.py` against the course's own rules
  (deliberately bad examples list the rule ids they must trigger).
  Exemplar: `courses/elementary-1/modules/02-primary-triads/`.
- **Exercises must be answerable in the practice app**: Midi Stroke checks
  played pitches per slot (exact MIDI sets) and has no text entry.
  `theoria.exercises.slots.count_slots` mirrors its slot model and
  `tests/test_app_contract.py` fails any configured exercise with zero
  slots ("name the interval" tasks belong in videos, not worksheets).
  module.yaml exercise configs may carry `params:` (generator keyword
  args, e.g. `tonics: [C, G, F]`) to grade sheets; `build_module` wipes a
  module's old exercises/stale videos and errors on duplicate exercise ids.
- **Book MusicXML through music21**: always parse via
  `theoria.core.examples.parse_example` / `example_pitches` — music21 maps
  `<accidental>natural-sharp</accidental>` to alter 0 and silently drops
  the sharp (wrong answer keys and lesson audio otherwise).
- **Languages**: English is the authored source (i18n content dirs). Pedro
  proofreads de/fr/es/en; any other target language is machine-translated. German
  matters for verifying Schoenberg quotations against the 1922 original.
