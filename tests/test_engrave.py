"""Engraving pipeline: Verovio SVG structure, preprocessing, fragment integrity."""

import pytest

from theoria.notation import engrave


@pytest.fixture(scope="module")
def engraved(progression):
    svg, timemap = engrave.render_svg(progression.to_musicxml())
    return engrave.preprocess(svg), timemap


def test_note_count(engraved):
    svg, _ = engraved
    assert len(engrave.note_ids(svg)) == 16  # 4 chords x 4 voices


def test_ids_deterministic(progression, engraved):
    svg, _ = engraved
    svg2, _ = engrave.render_svg(progression.to_musicxml())
    assert engrave.note_ids(engrave.preprocess(svg2)) == engrave.note_ids(svg)


def test_preprocess_strips_unsupported(engraved):
    svg, _ = engraved
    for tag in ("<text", "<style", "<title", "<desc"):
        assert tag not in svg
    assert "currentColor" not in svg


def test_every_note_isolates(engraved):
    svg, _ = engraved
    for note_id in engrave.note_ids(svg):
        fragment = engrave.isolate(svg, note_id)
        assert note_id in fragment
        assert engrave.SENTINEL_ID in fragment
        assert "defs" in fragment
        others = [i for i in engrave.note_ids(fragment) if i != note_id]
        assert others == []


def test_background_has_no_notes(engraved):
    svg, _ = engraved
    assert engrave.note_ids(engrave.without_notes(svg)) == []


def test_timemap_onsets(engraved):
    _, timemap = engraved
    onsets = [e["tstamp"] for e in timemap if e.get("on")]
    assert onsets == [0, 1000, 2000, 3000]
    for event in timemap:
        assert len(event.get("on", [])) in (0, 4)
