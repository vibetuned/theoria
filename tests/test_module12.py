"""Module 12: far modulations (3rd/4th circles) and the dim7 vehicle."""

import pytest
from music21 import converter

from theoria.core.harmony import circle_shift
from theoria.exercises import GENERATORS
from theoria.exercises.generators import _FAR_TEMPLATES
from theoria.exercises.realize import realize_modulation


def test_circle_shift():
    assert circle_shift("C", 3) == "A" and circle_shift("C", 4) == "E"
    assert circle_shift("C", -3) == "E-" and circle_shift("C", -4) == "A-"
    assert circle_shift("G", 3) == "E" and circle_shift("G", -4) == "E-"


@pytest.mark.parametrize("key", ["C", "G"])
@pytest.mark.parametrize("steps", sorted(_FAR_TEMPLATES))
def test_far_templates_realize(key, steps):
    to_key = circle_shift(key, steps)
    for old_items, new_items in _FAR_TEMPLATES[steps]:
        chords = realize_modulation([(key, old_items), (to_key, new_items)])
        assert len(chords) == len(old_items) + len(new_items)


def test_modulatory_v7_enters_free_only_at_the_seam():
    # the seam V7 needs no preparation…
    chords = realize_modulation([("C", [1]), ("A-", [(5, "7"), 1, 4, 5, 1])])
    assert chords[1].roman == "V7"
    # …but a mid-segment V7 still needs its seventh prepared
    with pytest.raises(ValueError):
        realize_modulation([("C", [1]), ("A-", [1, (5, "7"), (3, "6")])])


def test_modulation_far_generator():
    a = GENERATORS["modulation-far"](key="C", items=3, seed=2)
    b = GENERATORS["modulation-far"](key="C", items=3, seed=2)
    assert a.answer_musicxml == b.answer_musicxml
    for journey in a.params["journeys"]:
        assert journey["steps"] in (3, 4, -3, -4)
        assert journey["to_key"] == circle_shift("C", journey["steps"])
    worksheet = converter.parse(a.worksheet_musicxml)
    texts = [
        te.content for te in worksheet.recurse().getElementsByClass("TextExpression")
    ]
    assert any(":" in t for t in texts)  # the goal key is announced


def test_modulation_far_rejects_minor_start():
    with pytest.raises(ValueError):
        GENERATORS["modulation-far"](key="a", items=1, seed=1)
