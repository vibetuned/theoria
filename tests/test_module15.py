"""Module 15: long journeys by way of stations."""

import pytest
from music21 import converter

from theoria.core.harmony import circle_shift
from theoria.exercises import GENERATORS
from theoria.exercises.generators import _STATION_JOURNEYS
from theoria.exercises.realize import realize_modulation


@pytest.mark.parametrize("key", ["C", "G"])
@pytest.mark.parametrize("steps", sorted(_STATION_JOURNEYS))
def test_station_journeys_realize(key, steps):
    prefix, station_steps = _STATION_JOURNEYS[steps]
    station = circle_shift(key, station_steps)
    to_key = circle_shift(key, steps)
    chords = realize_modulation(
        [
            (key, prefix),
            (station, [(5, "7"), 1]),
            (to_key, [(5, "7"), 1, 4, 5, 1]),
        ]
    )
    assert len(chords) == len(prefix) + 7


def test_station_is_between_start_and_goal():
    for steps, (_, station_steps) in _STATION_JOURNEYS.items():
        assert abs(station_steps) < abs(steps)
        assert station_steps * steps > 0  # same direction


def test_generator():
    a = GENERATORS["modulation-stations"](key="C", items=3, seed=1)
    b = GENERATORS["modulation-stations"](key="C", items=3, seed=1)
    assert a.answer_musicxml == b.answer_musicxml
    for journey in a.params["journeys"]:
        assert journey["to_key"] == circle_shift("C", journey["steps"])
    worksheet = converter.parse(a.worksheet_musicxml)
    texts = [
        te.content for te in worksheet.recurse().getElementsByClass("TextExpression")
    ]
    assert sum(1 for t in texts if ":" in t) >= 6  # station and goal announced


def test_generator_rejects_minor():
    with pytest.raises(ValueError):
        GENERATORS["modulation-stations"](key="a", items=1, seed=1)
