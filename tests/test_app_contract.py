"""Every exercise of every course must be answerable in the practice app.

The Midi Stroke theory app checks played pitches per slot and has no text
entry (see theoria.exercises.slots). An exercise that yields zero slots —
"name this interval", "name this cadence" — shows a score with nothing to
do. This sweep generates every configured exercise of every course and
checks the slot contract."""

import pytest

from theoria.courses import load_module
from theoria.exercises import GENERATORS
from theoria.exercises.slots import count_slots
from theoria.paths import COURSES_DIR

CONFIGS = [
    pytest.param(module_dir, config, seed, id=f"{module_dir.parent.parent.name}/{module_dir.name}/{config.type}/s{seed}/{i}")
    for module_dir in sorted(COURSES_DIR.glob("*/modules/*"))
    if (module_dir / "module.yaml").exists()
    for i, config in enumerate(load_module(module_dir).exercises)
    for seed in config.seeds
]


@pytest.mark.parametrize("module_dir,config,seed", CONFIGS)
def test_exercise_is_answerable_in_the_app(module_dir, config, seed):
    ex = GENERATORS[config.type](key=config.key, items=config.items, seed=seed, **config.params)
    assert count_slots(ex.worksheet_musicxml, ex.answer_musicxml) >= 1, ex.id


def test_slot_model_matches_the_app_on_known_shapes():
    """Spot checks against slot counts the app's manifest reported for
    shipped exercises (public/courses_files.json, 2026-07)."""
    ear = GENERATORS["ear-test"](key="C", items=2, seed=1)
    assert count_slots(ear.worksheet_musicxml, ear.answer_musicxml) == 14
    passing = GENERATORS["passing-rewrite"](key="C", items=4, seed=1)
    assert count_slots(passing.worksheet_musicxml, passing.answer_musicxml) == 4
