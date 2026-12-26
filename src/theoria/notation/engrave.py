"""Tier 2 engraving (pure, no manim): MusicXML → Verovio SVG → per-note fragments.

Verovio emits SVG where every note is `<g id="..." class="note">` with the
glyphs as embedded Bravura paths. `xmlIdSeed` makes those ids deterministic.
Fragments produced by `isolate`/`without_notes` all keep a sentinel rect
covering the full canvas so that every fragment has an identical bounding box:
Manim flips SVGs about their bbox center, and identical bboxes keep fragments
registered when overlaid.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import verovio
from lxml import etree

from theoria.theme import INK

SVG_NS = "http://www.w3.org/2000/svg"
SENTINEL_ID = "theoria-frame"

DEFAULT_OPTIONS = {
    "adjustPageHeight": True,
    "breaks": "none",
    "header": "none",
    "footer": "none",
    "scale": 50,
    "xmlIdSeed": 42,
}


def render_svg(musicxml: str, options: dict | None = None) -> tuple[str, list[dict]]:
    """Engrave MusicXML; returns (svg, timemap events)."""
    tk = verovio.toolkit()
    tk.setOptions({**DEFAULT_OPTIONS, **(options or {}), "inputFrom": "xml"})
    if not tk.loadData(musicxml):
        raise ValueError("Verovio could not load the MusicXML input")
    svg = tk.renderToSVG(1)
    timemap = tk.renderToTimemap()  # already parsed by the Python binding
    return svg, timemap


def preprocess(svg: str, color_hex: str = INK) -> str:
    """Make Verovio SVG safe for Manim's parser.

    - strip `<text>` (unsupported, would warn) and `<style>` (CSS only
      partially supported by svgelements — we set explicit attributes instead)
    - resolve `currentColor` and default paints to an explicit color
    - give stroke-only elements an explicit stroke
    - insert the invisible full-canvas sentinel rect (see module docstring)
    """
    root = etree.fromstring(svg.encode())
    for tag in ("text", "style", "title", "desc"):
        for el in root.iter(f"{{{SVG_NS}}}{tag}"):
            el.getparent().remove(el)
    for el in root.iter():
        for attr, value in list(el.attrib.items()):
            if value == "currentColor":
                el.set(attr, color_hex)
        if "stroke-width" in el.attrib and "stroke" not in el.attrib:
            el.set("stroke", color_hex)
    root.set("fill", color_hex)  # inherited default for un-filled glyph paths

    inner = _inner_canvas(root)
    view_box = [float(v) for v in inner.get("viewBox").split()]
    sentinel = etree.SubElement(inner, f"{{{SVG_NS}}}rect")
    sentinel.set("id", SENTINEL_ID)
    for attr, value in {
        "x": str(view_box[0]),
        "y": str(view_box[1]),
        "width": str(view_box[2]),
        "height": str(view_box[3]),
        "fill": color_hex,
        "fill-opacity": "0",
        "stroke": color_hex,
        "stroke-opacity": "0",
    }.items():
        sentinel.set(attr, value)
    return etree.tostring(root).decode()


def _inner_canvas(root: etree._Element) -> etree._Element:
    """The element establishing note coordinates (Verovio's definition-scale
    inner svg), falling back to the root."""
    for el in root.iter(f"{{{SVG_NS}}}svg"):
        if el.get("class") == "definition-scale":
            return el
    return root


def note_ids(svg: str) -> list[str]:
    """Ids of all `<g class="note">` elements, in document order."""
    root = etree.fromstring(svg.encode())
    return [
        el.get("id")
        for el in root.iter(f"{{{SVG_NS}}}g")
        if el.get("class") == "note" and el.get("id")
    ]


def note_x_fractions(svg: str) -> dict[str, float]:
    """Horizontal position of each note's head as a fraction of the canvas
    width (0 = left edge of the viewBox, 1 = right). Fragment mobjects all
    share the sentinel's full-canvas bounding box by design, so their
    centers cannot locate a note — scroll/playhead math uses these
    fractions instead, mapped through the score's bounding box."""
    import re

    translate = re.compile(r"translate\(\s*([-\d.]+)")
    root = etree.fromstring(svg.encode())
    inner = _inner_canvas(root)
    x0, _, width, _ = (float(v) for v in inner.get("viewBox").split())
    def offset(el) -> float:
        """Summed translate-x of the ancestors up to the canvas: Verovio
        draws everything inside <g class="page-margin"
        transform="translate(500, 500)">, and ignoring it put every note
        ~6% of the width too far left (beat counts sat under the wrong
        note)."""
        total = 0.0
        parent = el.getparent()
        while parent is not None and parent is not inner:
            match = translate.search(parent.get("transform") or "")
            if match:
                total += float(match.group(1))
            parent = parent.getparent()
        return total

    fractions = {}
    for el in root.iter(f"{{{SVG_NS}}}g"):
        if el.get("class") == "note" and el.get("id"):
            xs = []
            for use in el.iter(f"{{{SVG_NS}}}use"):
                if use.get("x") is not None:  # older Verovio: x/y attributes
                    xs.append(float(use.get("x")) + offset(use))
                    continue
                match = translate.search(use.get("transform") or "")
                if match:  # newer Verovio: translate(x, y) scale(...)
                    xs.append(float(match.group(1)) + offset(use))
            if xs:
                fractions[el.get("id")] = (min(xs) - x0) / width
    return fractions


def isolate(svg: str, keep_id: str) -> str:
    """A copy of the SVG containing only the `keep_id` subtree (plus defs,
    ancestors, and the sentinel rect)."""
    return _filtered(svg, keep=lambda el: el.get("id") in (keep_id, SENTINEL_ID))


def without_notes(svg: str) -> str:
    """A copy of the SVG with every note subtree removed."""
    root = etree.fromstring(svg.encode())
    for el in list(root.iter(f"{{{SVG_NS}}}g")):
        if el.get("class") == "note":
            el.getparent().remove(el)
    return etree.tostring(root).decode()


def _filtered(svg: str, keep) -> str:
    root = etree.fromstring(svg.encode())

    def prune(el: etree._Element) -> bool:
        """Keep an element if it matches, is (in) defs, or has a kept child."""
        if keep(el) or etree.QName(el).localname == "defs":
            return True
        kept_child = False
        for child in list(el):
            if prune(child):
                kept_child = True
            else:
                el.remove(child)
        return kept_child

    prune(root)
    return etree.tostring(root).decode()


# ---------------------------------------------------------------------------
# Staff geometry of a (single-staff) snippet, read from Verovio's own SVG

_XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_HEAD_WIDTH_SS = {"E0A2": 1.688}  # whole notehead; black/half heads are 1.18


@dataclass
class SnippetGeometry:
    """Where things are on a Verovio page, in its inner-canvas units
    (SVG y grows DOWN). `lines`: the first staff's five line heights, top
    first; `unit`: one staff space; `staff_x`: the staff's left/right
    ends; `measures`: (left, right) per measure; `barlines`: (left, right)
    per bar line; `heads`: note id -> notehead CENTRE (x, y)."""

    view: list[float]
    lines: list[float]
    unit: float
    staff_x: tuple[float, float]
    measures: list[tuple[float, float]]
    barlines: list[tuple[float, float]]
    heads: dict[str, tuple[float, float]]

    def staff_width_ss(self) -> float:
        return (self.staff_x[1] - self.staff_x[0]) / self.unit


def snippet_geometry(raw_svg: str) -> SnippetGeometry:
    """Parse staff lines, measures, bar lines and notehead centres from
    RAW Verovio SVG (before `preprocess`), page-margin translate included."""
    root = etree.fromstring(raw_svg.encode())
    inner = _inner_canvas(root)
    view = [float(v) for v in inner.get("viewBox").split()]
    lines, xs = set(), []
    heads: dict[str, tuple[float, float]] = {}
    measures: list[list[float]] = []
    barlines: list[tuple[float, float]] = []

    def walk(el, dx, dy):
        transform = el.get("transform") or ""
        if el.tag == f"{{{SVG_NS}}}g" and transform.startswith("translate"):
            a, b = (float(v) for v in _NUMBER.findall(transform)[:2])
            dx, dy = dx + a, dy + b
        kind = el.get("class") or ""
        if kind == "measure":
            measures.append([])
        elif kind == "staff":
            for path in el.findall(f"{{{SVG_NS}}}path"):
                x0, y0, x1, _ = (float(v) for v in _NUMBER.findall(path.get("d")))
                lines.add(round(y0 + dy, 1))
                xs.extend([x0 + dx, x1 + dx])
                if measures:
                    measures[-1].extend([x0 + dx, x1 + dx])
        elif kind == "barLine":
            bx = [float(_NUMBER.findall(p.get("d"))[0]) + dx for p in el.findall(f"{{{SVG_NS}}}path")]
            if bx:
                barlines.append((min(bx), max(bx)))
        elif kind.split()[:1] == ["note"] and el.get("id"):
            use = el.find(f".//{{{SVG_NS}}}g[@class='notehead']/{{{SVG_NS}}}use")
            if use is not None and use.get("transform"):
                x, y, scale = (float(v) for v in _NUMBER.findall(use.get("transform"))[:3])
                width = _HEAD_WIDTH_SS.get(use.get(_XLINK_HREF, "")[1:5], 1.18)
                # glyph origin = the head's left edge; 250 font units per staff space
                heads[el.get("id")] = (x + dx + width * 90 * scale / 0.72, y + dy)
        for child in el:
            walk(child, dx, dy)

    walk(inner, 0.0, 0.0)
    staff_lines = sorted(lines)[:5]  # top line first (SVG y grows down)
    return SnippetGeometry(
        view=view,
        lines=staff_lines,
        unit=(staff_lines[-1] - staff_lines[0]) / 4,
        staff_x=(min(xs), max(xs)),
        measures=[(min(m), max(m)) for m in measures if m],
        barlines=barlines,
        heads=heads,
    )
