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

- `src/theoria/` — library: `core` (domain), `notation` (two rendering tiers),
  `audio`, `exercises` (M1), `rules` (M1, Schoenberg's checkable voice-leading
  rules with book citations)
- `courses/harmony-1/` — course content (module structure, i18n-ready prose)
- `assets/smufl/` — Bravura/SMuFL metadata (engraving defaults, glyph anchors)
- `examples/vertical_slice.py` — end-to-end pipeline demo
