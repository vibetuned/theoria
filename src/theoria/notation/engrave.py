"""Tier 2 engraving (pure, no manim): MusicXML → Verovio SVG → per-note fragments.

Verovio emits SVG where every note is `<g id="..." class="note">` with the
glyphs as embedded Bravura paths. `xmlIdSeed` makes those ids deterministic.
Fragments produced by `isolate`/`without_notes` all keep a sentinel rect
covering the full canvas so that every fragment has an identical bounding box:
Manim flips SVGs about their bbox center, and identical bboxes keep fragments
registered when overlaid.
"""

from __future__ import annotations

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
    fractions = {}
    for el in root.iter(f"{{{SVG_NS}}}g"):
        if el.get("class") == "note" and el.get("id"):
            xs = []
            for use in el.iter(f"{{{SVG_NS}}}use"):
                if use.get("x") is not None:  # older Verovio: x/y attributes
                    xs.append(float(use.get("x")))
                    continue
                match = translate.search(use.get("transform") or "")
                if match:  # newer Verovio: translate(x, y) scale(...)
                    xs.append(float(match.group(1)))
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
