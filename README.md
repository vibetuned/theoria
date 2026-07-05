# theoria

Music theory learning platform: Manim-animated concept videos + exercise
generators, organized as courses grounded in books. First course:
**Harmony I**, a modernized curriculum after Schoenberg's *Harmonielehre*
(3rd ed., 1922 — public domain).

## Stack

- **ManimGL 1.7.2** — animation (OpenGL renderer)
- **music21** — theory engine (roman numerals, voice leading, MusicXML)
- **Verovio** — engraving (MusicXML → SVG with per-note addressable ids)
- **Bravura** (SMuFL) — one glyph source for both rendering tiers
- **FluidSynth** — audio for ear-training and playback sync

## Quick start

```sh
uv sync
uv run pytest
PYGLET_SHADOW_WINDOW=0 uv run manimgl examples/vertical_slice.py VerticalSlice -w -l
```

`PYGLET_SHADOW_WINDOW=0` is required for scripted renders — see CLAUDE.md for
project conventions and architecture rules.

## Layout

- `courses/harmony-1/` — **the content tree**: `course.yaml` (full curriculum,
  book mapping) and one directory per module holding `module.yaml`,
  `content/en/` prose, and `scenes.py`
- `build/` — generated mirror of the course tree (`theoria build <module-dir>`
  puts `exercises/` and `videos/` there); gitignored
- `src/theoria/` — library: `core` (domain), `notation` (two rendering tiers),
  `audio`, `rules` (Schoenberg's rules with book citations), `exercises`
  (generators), `courses` (module manifests + build)
- `assets/smufl/` — Bravura/SMuFL metadata (engraving defaults, glyph anchors)
- `examples/vertical_slice.py` — end-to-end pipeline demo (dev tool, not course
  content)

## Building a module

```sh
uv run theoria build courses/harmony-1/modules/03-connecting-chords
# -> build/harmony-1/03-connecting-chords/{exercises,videos}/
```
