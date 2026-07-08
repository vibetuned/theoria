"""The theoria look: warm paper background, ink-dark scores, print-like accents.

Plain hex strings — manim accepts them anywhere a color is expected — so the
palette stays engine-free. `custom_config.yml` at the repo root mirrors
BACKGROUND (camera) and INK (manim's `white`, i.e. the default color of Text
and any unstyled mobject); keep the two files in sync.

Accents are dark enough to read on the paper tone (≳4:1 contrast); MUTED is
deliberately lighter — it marks what the eye should skip.
"""

BACKGROUND = "#fbfaf6"  # warm off-white paper
INK = "#1f1d1b"  # near-black: staff lines, noteheads, text
MUTED = "#8a847a"  # de-emphasis: spent labels, secondary marks
HIGHLIGHT = "#a8720a"  # amber: the tone/chord under discussion
BLUE = "#2874a6"  # structural: brackets, degree arcs, second voice
ORANGE = "#c05621"  # burnt orange: contrast voice, warnings
RED = "#b3382c"  # brick red: errors, forbidden motion
