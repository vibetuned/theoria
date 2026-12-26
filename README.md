# theoria

Music theory learning platform: Manim-animated concept videos + exercise
generators, organized as courses grounded in public-domain books, from reading
the staff to Schoenberg's *Harmonielehre*.

## Courses

Each course lives in its own repository, included here as a git submodule under
`courses/`. From beginner to advanced:

| Course | Directory | After | Modules |
|---|---|---|---|
| [Notation I](https://github.com/vibetuned/theoria-notation-1) | `courses/notation-1/` | Gehrkens, *Music Notation and Terminology* (1914) | 8 |
| [Rudiments I](https://github.com/vibetuned/theoria-rudiments-1) | `courses/rudiments-1/` | Gardner, *Essentials of Music Theory, Elementary* (1912) | 6 |
| [Elementary Harmony I](https://github.com/vibetuned/theoria-elementary-1) | `courses/elementary-1/` | Kitson, *Elementary Harmony*, Part I (1920) | 15 |
| [Elementary Harmony II](https://github.com/vibetuned/theoria-elementary-2) | `courses/elementary-2/` | Kitson, *Elementary Harmony*, Part II (1920) | 9 |
| [Harmony I](https://github.com/vibetuned/theoria-harmonielehre) | `courses/harmony-1/` | Schoenberg, *Harmonielehre*, 3rd ed. (1922) | 19 |

## Stack

- **ManimGL 1.7.2** — animation (OpenGL renderer)
- **music21** — theory engine (roman numerals, voice leading, MusicXML)
- **Verovio** — engraving (MusicXML → SVG with per-note addressable ids)
- **Bravura** (SMuFL) — one glyph source for both rendering tiers
- **FluidSynth** — audio for ear-training and playback sync

## Quick start

Clone with the courses included (the submodules use SSH URLs, so you need an SSH
key set up on GitHub):

```sh
git clone --recurse-submodules git@github.com:vibetuned/theoria.git
cd theoria
```

If you already cloned and the `courses/` directories are empty, fetch them with:

```sh
git submodule update --init
```

Then install, test, and render the demo scene:

```sh
uv sync
uv run pytest
PYGLET_SHADOW_WINDOW=0 uv run manimgl examples/vertical_slice.py VerticalSlice -w -l
```

`PYGLET_SHADOW_WINDOW=0` is required for scripted renders — see CLAUDE.md for
project conventions and architecture rules.

## Layout

- `courses/<course>/` — **the content tree**, one submodule per course:
  `course.yaml` (full curriculum, book mapping) and one directory per module
  under `modules/`, holding `module.yaml`, `content/en/` prose, and `scenes.py`
- `build/` — generated mirror of the course tree (`theoria build <module-dir>`
  puts `exercises/` and `videos/` there); gitignored
- `src/theoria/` — library: `core` (domain), `notation` (two rendering tiers),
  `audio`, `rules` (Kitson's and Schoenberg's rules with book citations), `exercises`
  (generators), `courses` (module manifests + build)
- `assets/smufl/` — Bravura/SMuFL metadata (engraving defaults, glyph anchors)
- `examples/vertical_slice.py` — end-to-end pipeline demo (dev tool, not course
  content)

## Building a module

```sh
uv run theoria build courses/harmony-1/modules/03-connecting-chords
# -> build/harmony-1/03-connecting-chords/{exercises,videos}/
```
