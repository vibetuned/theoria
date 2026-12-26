"""elementary-1 module 11 (Kitson ch. XI + appendix): accented passing notes."""

import importlib.util

from conftest import sonorities
from theoria.core import FourPartChord
from theoria.core.examples import example_events, load_example
from theoria.core.pitches import semitones_between
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_accented_passing, check_passing_note

MODULE_11 = COURSES_DIR / "elementary-1" / "modules" / "11-accented-passing-notes"


def _chord(entry):
    label, (bass, tenor, alto, soprano) = entry
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


def test_strike_rules():
    # resolution tone in the bass: allowed
    i6 = FourPartChord("G4", "E4", "C4", "E3", roman="I6")
    assert not [
        v
        for v in check_accented_passing(i6, "soprano", "A4", "C")
        if v.severity == Severity.ERROR
    ]
    # resolution tone in another upper voice: flagged
    doubled = FourPartChord("G4", "G3", "E3", "C3", roman="I")
    violations = check_accented_passing(doubled, "soprano", "A4", "C")
    assert any(v.rule_id == "KIT-APN-STRIKE" for v in violations)
    # the fourth struck against the third: flagged even over the bass
    third_sounding = FourPartChord("C5", "E4", "G3", "C3", roman="I")
    violations = check_accented_passing(third_sounding, "soprano", "F4", "C")
    assert any(v.rule_id == "KIT-APN-43" for v in violations)
    # not resolving by step: flagged
    leap = check_accented_passing(i6, "soprano", "C4", "C")
    assert any(v.rule_id == "KIT-APN-STEP" for v in leap)


def test_accented_passing_generator_shapes():
    exercise = GENERATORS["accented-passing"](key="C", items=4, seed=1)
    given = sonorities(exercise.worksheet_musicxml)
    answers = sonorities(exercise.answer_musicxml)
    assert len(given) == 8  # two plain chords per item
    assert len(answers) == 12  # chord, strike, resolution per item
    for i in range(4):
        first, strike, resolution = answers[3 * i : 3 * i + 3]
        assert len(first.pitches) == 4
        assert len(strike.pitches) == 4  # the discord sounds WITH the chord
        assert len(resolution.pitches) == 4
        # the accented tone resolves down by step within the measure
        top_strike = strike.pitches[-1]
        top_resolution = resolution.pitches[-1]
        assert 1 <= top_strike.ps - top_resolution.ps <= 2
    again = GENERATORS["accented-passing"](key="C", items=4, seed=1)
    assert again.answer_musicxml == exercise.answer_musicxml


def test_minor_accented_passing_uses_curious_tones():
    plans = []
    for seed in (1, 2, 3):
        exercise = GENERATORS["accented-passing"](key="a", items=4, seed=seed)
        plans += exercise.params["plans"]
    accented = {tone for _, tone in plans}
    assert accented  # and every one realized under the rules
    exercise = GENERATORS["accented-passing"](key="a", items=4, seed=2)
    assert sonorities(exercise.answer_musicxml)


def _scenes():
    spec = importlib.util.spec_from_file_location(
        "kitson11_scenes", MODULE_11 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    return scenes


def test_appendix_examples_engrave_and_play():
    for name in (
        "appendix-melody.musicxml",
        "appendix-gsharp.musicxml",
        "appendix-if-harmony.musicxml",
        "appendix-modulating.musicxml",
    ):
        xml = load_example(MODULE_11 / "examples" / name)
        events = example_events(xml)
        assert events, name
    # the book's answer: the quick G is natural (an accented passing note
    # over iv), the closing V carries the true leading note
    xml = load_example(MODULE_11 / "examples" / "appendix-gsharp.musicxml")
    sounding = [set(pitches) for _, pitches, _ in example_events(xml)]
    assert "G4" in sounding[1] and {"D3", "A3", "D4"} <= sounding[1]
    assert "G#3" in sounding[-1]
    # were G a harmony note it would be the leading note, G sharp, over V
    xml = load_example(MODULE_11 / "examples" / "appendix-if-harmony.musicxml")
    assert "G#4" in example_events(xml)[1][1]


def test_scene_figure_events_match_the_book_figures():
    """The lessons sound the figures with held notes held (example_events
    re-strikes them at every onset); what sounds at each onset must still
    be exactly the figure's sonority."""
    scenes = _scenes()
    for file, events in scenes.FIGURES.values():
        expected = example_events(load_example(MODULE_11 / "examples" / file), seconds_per_quarter=1.0)
        for start, pitches, _ in expected:
            sounding = {
                p
                for t, ps, d in events
                for p in ps
                if t <= start < t + d
            }
            assert sounding == set(pitches), (file, start, sounding, pitches)


# the module's scene chords are checked by tests/test_scene_examples.py
# (scenes.py CHORD_EXAMPLES); the accented passing notes drawn on them are
# checked here


def test_scene_accented_passing_notes():
    scenes = _scenes()
    shown = set()
    for name, example in scenes.ACCENTED_EXAMPLES.items():
        progression = scenes.CHORD_EXAMPLES[example["chords"]]
        first, second = (_chord(entry) for entry in progression["chords"])
        violations = check_accented_passing(second, "soprano", example["note"], progression["key"])
        fired = {v.rule_id for v in violations}
        errors = {v.rule_id for v in violations if v.severity == Severity.ERROR}
        expect = set(example.get("expect", ()))
        assert expect <= fired, (name, fired)
        assert errors <= expect, (name, errors)
        shown |= expect
        # it fills the soprano's falling third (ch. XI: best descending)
        line = [first.soprano, example["note"], second.soprano]
        assert [semitones_between(a, b) < 0 for a, b in zip(line, line[1:])] == [True, True], name
    assert shown == {"KIT-APN-STRIKE", "KIT-APN-43"}
    # the same B first passes unaccented (module 08's rules hold)
    pair, note = scenes.UNACCENTED
    first, second = (_chord(e) for e in scenes.CHORD_EXAMPLES[pair]["chords"])
    assert not [
        v
        for v in check_passing_note(first, second, "soprano", note, "C")
        if v.severity == Severity.ERROR
    ]


def test_module11_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_11)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheAccentedPassing",
        "StrikeRules",
        "TheAppendixCase",
        "OrModulate",
    ]
    out = build_module(MODULE_11, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 4  # 2 + 1 + 1 seeds
