"""Repository-relative paths to committed assets."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = REPO_ROOT / "assets"
SMUFL_DIR = ASSETS_DIR / "smufl"
BRAVURA_METADATA = SMUFL_DIR / "bravura_metadata.json"
GLYPHNAMES = SMUFL_DIR / "glyphnames.json"
COURSES_DIR = REPO_ROOT / "courses"
MEDIA_DIR = REPO_ROOT / "media"

BRAVURA_FONT = Path.home() / ".local/share/fonts/Bravura.otf"
BRAVURA_TEXT_FONT = Path.home() / ".local/share/fonts/BravuraText.otf"

DEFAULT_SOUNDFONT = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")
