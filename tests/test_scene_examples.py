"""Every chord example a harmony lesson video shows is checked by the
course's own rules.

A module's scenes.py exports plain data:

    CHORD_EXAMPLES = {
        "doubled-third": {"key": "C", "chords": [("I", ("C3", "E4", "G4", "E5"))],
                          "connect": False, "expect": {"KIT-DBL-3RD"}},
        "i-to-iv": {"key": "C", "chords": [("I", (...)), ("IV", (...))]},
    }

chords are (label, (bass, tenor, alto, soprano)); `connect` (default True)
checks them as one progression, False checks each chord alone; `expect`
lists rule ids the example exists to show (they MUST fire, any severity).
`options` (optional) passes the checker's own licence flags, where the book
grants one (kitson2: `{"sequence": True}` for a chain of sevenths, ch. I
§3(a); `{"free_sevenths": True}` for the ch. II particular uses, §3).
No other ERROR-level rule may fire — a lesson never shows an unintended
mistake. (Hand-written scene chords have carried real parallel octaves
before; this is the guard.)
"""

import importlib.util

import pytest

from theoria.core import FourPartChord, Progression
from theoria.paths import COURSES_DIR
from theoria.rules import Severity

COURSE_RULES = {
    "elementary-1": "theoria.rules.kitson",
    "elementary-2": "theoria.rules.kitson2",
    "harmony-1": "theoria.rules.schoenberg",
}


def _modules_with_examples():
    found = []
    for course in COURSE_RULES:
        for module_dir in sorted((COURSES_DIR / course / "modules").glob("*")):
            scenes = module_dir / "scenes.py"
            if scenes.exists() and "\nCHORD_EXAMPLES = " in scenes.read_text():
                found.append(pytest.param(course, module_dir, id=f"{course}/{module_dir.name}"))
    return found


def _load(module_dir):
    spec = importlib.util.spec_from_file_location(f"scenes_{module_dir.name}", module_dir / "scenes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _chord(label, voices):
    bass, tenor, alto, soprano = voices
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


@pytest.mark.parametrize("course,module_dir", _modules_with_examples())
def test_scene_examples_follow_the_course_rules(course, module_dir):
    rules = importlib.import_module(COURSE_RULES[course])
    examples = _load(module_dir).CHORD_EXAMPLES
    assert examples, "CHORD_EXAMPLES is empty"
    for name, example in examples.items():
        chords = [_chord(label, voices) for label, voices in example["chords"]]
        options = example.get("options", {})
        if example.get("connect", True) and len(chords) > 1:
            violations = rules.check_progression(Progression(key=example["key"], chords=tuple(chords)), **options)
        else:
            chord_options = {k: v for k, v in options.items() if k == "sequence"}
            violations = [v for c in chords for v in rules.check_chord(c, example["key"], **chord_options)]
        fired = {v.rule_id for v in violations}
        errors = {v.rule_id for v in violations if v.severity == Severity.ERROR}
        expect = set(example.get("expect", ()))
        assert expect <= fired, f"{name}: expected {sorted(expect - fired)} to fire"
        assert errors <= expect, f"{name}: unintended errors {sorted(errors - expect)}"

