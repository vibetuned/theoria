"""LessonScene, the layout zones, and house text.

Layout (frame 14.2 x 8 units, y up):

- title band: the title centred at TITLE_Y — or, with `title(tag=True)`,
  shrunk after 1.3 s into a small tag in the top-left corner, which frees
  the band for the stage;
- stage: from STAGE_TOP (STAGE_TOP_TAGGED under a tag) down to
  STAGE_BOTTOM, the top of a two-line caption;
- caption band: captions >= 36 pt, wrapped to two short lines, centred
  at CAPTION_Y, each held for its reading time (1.4 s + 0.33 s per word).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from manimlib import (
    DOWN,
    ITALIC,
    UP,
    FadeIn,
    FadeOut,
    RoundedRectangle,
    Scene,
    Text,
    Transform,
    VGroup,
)

from theoria.content import screen_text
from theoria.theme import BACKGROUND, FONT, HIGHLIGHT, INK, MUTED

TITLE_SIZE = 46
CAPTION_SIZE = 42
LABEL_SIZE = 32
SMALL_SIZE = 28
TITLE_Y = 3.2
CAPTION_Y = -3.0
CAPTION_CHARS = 40  # per line, at CAPTION_SIZE across the 14-unit frame

# title tag (title(tag=True)): small, muted, top-left
TAG_SIZE = 28
TAG_X = -6.6  # left edge
TAG_Y = 3.65

# stage limits, for components that size themselves to the free space
STAGE_TOP = 2.75  # under a full title
STAGE_TOP_TAGGED = 3.25  # under a title tag
STAGE_BOTTOM = -2.45  # above a two-line caption


def reading_time(text: str) -> float:
    """Seconds a beginner needs to read `text` (and look at the picture)."""
    return 1.4 + 0.33 * len(text.split())


def wrap(text: str, width: int = CAPTION_CHARS) -> str:
    """Greedy word wrap; explicit newlines in the content are kept."""
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            if line and len(line) + 1 + len(word) > width:
                lines.append(line)
                line = word
            else:
                line = f"{line} {word}".strip()
        lines.append(line)
    return "\n".join(lines)


def words(text: str, size: float = CAPTION_SIZE, color=INK, weight: str = "NORMAL") -> Text:
    """House text: the lesson font, explicit ink (never the theme default).
    The colour is applied AFTER construction: manimgl's Text drops the
    `color` argument when a non-default weight or slant is set (bold labels
    came out ink — the red/blue W-H marks and interval verdicts lost their
    colour)."""
    return Text(text, font=FONT, font_size=size, color=color, weight=weight).set_color(color)


def italic(text: str, size: float = LABEL_SIZE, color=INK, weight: str = "NORMAL") -> Text:
    """Score words (Fine, cresc., loco, tempo marks) are italic, as printed."""
    return Text(text, font=FONT, font_size=size, color=color, slant=ITALIC, weight=weight).set_color(color)


def bold(text: str, size: float = LABEL_SIZE, color=INK) -> Text:
    """A bold label (staff names, tags, verdicts)."""
    return words(text, size, color, weight="BOLD")


def big(text: str, color=HIGHLIGHT, size: float = 54) -> Text:
    """A big bold name: an interval's or a chord's, a formula, an answer."""
    return words(text, size, color, weight="BOLD")


def split_list(text: str, sep: str = ",") -> list[str]:
    """Content lists are separated strings ('C major, G major, ...')."""
    return [part.strip() for part in text.split(sep)]


class LessonScene(Scene):
    """Base scene: loads its on-screen text and provides the layout zones.

    Subclasses write `construct()` with the checkpoint comments the review
    plugin needs, and call `title`, `caption` (or `say` ... `settle` while
    music plays), and `remember`."""

    def setup(self):
        super().setup()
        # manimgl loads scene files without registering them in sys.modules,
        # so ask the subclass's own construct() where it was defined
        module_file = type(self).construct.__code__.co_filename
        self.text = screen_text(Path(module_file).resolve().parent, type(self).__name__)
        self._caption = None
        self._title = None
        self._said = None
        self.tagged = False

    def t(self, key: str) -> str:
        return self.text[key]

    @property
    def stage_top(self) -> float:
        """The highest y the stage may use (higher under a title tag)."""
        return STAGE_TOP_TAGGED if self.tagged else STAGE_TOP

    # -- zones ---------------------------------------------------------------
    def title(self, key: str = "title", tag: bool = False):
        """The title, centred in the title band for 1.3 s. With `tag=True`
        it then shrinks into a small muted tag in the top-left corner, so
        the stage can grow up to STAGE_TOP_TAGGED (big systems: a
        four-part grand staff with numerals does not fit under a full
        title and above a two-line caption)."""
        mob = words(self.t(key), TITLE_SIZE, weight="BOLD")
        if mob.get_width() > 13.0:
            mob.set_width(13.0)
        mob.move_to(UP * TITLE_Y)
        self.play(FadeIn(mob, shift=DOWN * 0.2), run_time=0.7)
        self._title = mob
        self.wait(0.6)
        if tag:
            small = words(self.t(key), TAG_SIZE, MUTED, weight="BOLD")
            if small.get_width() > 9.0:
                small.set_width(9.0)
            small.move_to(np.array([TAG_X + small.get_width() / 2, TAG_Y, 0.0]))
            self.play(Transform(mob, small), run_time=0.6)
            self.tagged = True
        return mob

    def caption(self, key: str, wait: bool = True, color=INK, extra: float = 0.0):
        """Show caption `key` in the caption band (replacing the previous
        one) and hold it for its reading time (+ `extra`)."""
        text = self.t(key)
        mob = words(wrap(text), CAPTION_SIZE, color)
        if mob.get_width() > 13.2:
            mob.set_width(13.2)
        mob.move_to(UP * CAPTION_Y)
        if self._caption is not None:  # out first: never two captions at once
            self.play(FadeOut(self._caption), run_time=0.25)
        self.play(FadeIn(mob, shift=UP * 0.15), run_time=0.35)
        self._caption = mob
        if wait:
            self.wait(reading_time(text) + extra)
        return mob

    def say(self, key: str, color=INK):
        """A caption that runs WHILE music plays: show it without waiting;
        `settle()` later holds whatever reading time is left."""
        mob = self.caption(key, wait=False, color=color)
        self._said = (self.time, reading_time(self.t(key)))
        return mob

    def settle(self, extra: float = 0.4):
        """Hold the last `say` caption for the rest of its reading time
        (+ `extra`) — no wait at all if the music already took longer."""
        start, need = self._said
        self.wait(max(need - (self.time - start), 0.0) + extra)

    def clear_caption(self):
        if self._caption is not None:
            self.play(FadeOut(self._caption), run_time=0.3)
            self._caption = None

    def clear_stage(self, keep_title: bool = True, run_time: float = 0.5):
        """Fade out everything except the title (or its tag)."""
        keep = {id(self._title)} if keep_title and self._title is not None else set()
        leaving = [m for m in self.mobjects if id(m) not in keep]
        if leaving:
            self.play(*(FadeOut(m) for m in leaving), run_time=run_time)
        self._caption = None

    def remember(self, key: str = "remember"):
        """The closing card: the one sentence to keep, boxed, held long."""
        self.clear_stage(keep_title=False)
        text = self.t(key)
        sentence = words(wrap(text, 34), 42, INK)
        if sentence.get_width() > 11.5:
            sentence.set_width(11.5)
        box = RoundedRectangle(
            width=sentence.get_width() + 1.4,
            height=sentence.get_height() + 1.2,
            corner_radius=0.25,
            stroke_color=HIGHLIGHT,
            stroke_width=5,
            fill_color=BACKGROUND,
            fill_opacity=1.0,
        )
        card = VGroup(box, sentence.move_to(box.get_center()))
        self.play(FadeIn(card, scale=0.95), run_time=0.6)
        self.wait(max(3.5, reading_time(text) + 1.0))
        self.play(FadeOut(card), run_time=0.5)

    def label(self, text: str, mob, direction=DOWN, buff: float = 0.3, size: float = LABEL_SIZE, color=INK):
        return words(text, size, color).next_to(mob, direction, buff=buff)
