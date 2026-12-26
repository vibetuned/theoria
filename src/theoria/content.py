"""Lesson content loading (engine-free): the on-screen text of a video.

All words a video shows live in the lesson's content file, never in
scenes.py — that is what lets a lesson render in another language (the
CLAUDE.md content/code rule). A lesson's content file carries a section

    ## On screen (video: NoteValues)

    - title: One whole note, cut in halves
    - halves: two halves fill the same time
    - remember: Each value is half of the one above it.

Each `- key: text` line is one string the scene asks for by key; a line
may wrap onto indented continuation lines. The scene finds its content
file through module.yaml (lesson whose `scene` matches), and the language
comes from THEORIA_LANG (default en): content/en/x.md -> content/<lang>/x.md
when that translation exists.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import yaml

_SECTION = re.compile(r"^## On screen \(video: (?P<scene>\w+)\)\s*$")
_ITEM = re.compile(r"^- (?P<key>[\w-]+): (?P<text>.*)$")


def lesson_content_path(module_dir: Path, scene: str, lang: str | None = None) -> Path:
    """The content file of the lesson rendered by `scene`, in `lang`."""
    module_dir = Path(module_dir)
    data = yaml.safe_load((module_dir / "module.yaml").read_text())
    for lesson in data.get("lessons", []):
        if lesson["scene"] == scene:
            path = module_dir / lesson["content"]
            lang = lang or os.environ.get("THEORIA_LANG", "en")
            translated = Path(str(path).replace("/content/en/", f"/content/{lang}/"))
            return translated if translated.exists() else path
    raise KeyError(f"{module_dir.name}: no lesson renders scene {scene!r}")


def parse_screen_text(markdown: str, scene: str) -> dict[str, str]:
    """The `- key: text` items of the scene's On-screen section."""
    items: dict[str, str] = {}
    inside = False
    current: str | None = None
    for line in markdown.splitlines():
        header = _SECTION.match(line)
        if header:
            inside = header["scene"] == scene
            current = None
            continue
        if not inside:
            continue
        if line.startswith("## "):
            break
        item = _ITEM.match(line)
        if item:
            current = item["key"]
            items[current] = item["text"].strip()
        elif current and line.startswith("  ") and line.strip():
            items[current] += " " + line.strip()
        elif not line.strip():
            current = None
    if not items:
        raise KeyError(f"no '## On screen (video: {scene})' section found")
    return items


def screen_text(module_dir: Path, scene: str, lang: str | None = None) -> dict[str, str]:
    """On-screen strings for `scene`, keyed as in its content file."""
    path = lesson_content_path(module_dir, scene, lang)
    return parse_screen_text(path.read_text(encoding="utf-8"), scene)
