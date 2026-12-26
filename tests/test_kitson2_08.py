"""elementary-2 module 08 (Kitson Part II ch. VIII): the dominant
thirteenth."""

import importlib.util

from music21 import pitch as m21_pitch

from theoria.core import FourPartChord
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson2 import _dominant_thirteenth_voicings
from theoria.paths import COURSES_DIR
from theoria.rules import Severity, kitson2

MODULE_08 = COURSES_DIR / "elementary-2" / "modules" / "08-dominant-thirteenth"

V13 = FourPartChord("E5", "B4", "F4", "G3", roman="V13")


def test_thirteenth_voicings_displace_the_fifth_and_sit_above_the_seventh():
    for chord in _dominant_thirteenth_voicings("C")[:8]:
        names = {m21_pitch.Pitch(p).name for p in chord.pitches()}
        assert names == {"G", "B", "F", "E"}
        pcs = [m21_pitch.Pitch(p).pitchClass for p in chord.pitches()]
        assert pcs.index(4) > pcs.index(5)  # E above F


def test_thirteenth_rules():
    # decorative: falls to the fifth over the standing dominant
    v7 = FourPartChord("D5", "B4", "F4", "G2", roman="V7")
    assert kitson2.check_thirteenth(V13, v7, "C") == []
    # true: leaps direct to the tonic root
    tonic = FourPartChord("C5", "C5", "E4", "C4", roman="I")
    assert kitson2.check_thirteenth(V13, tonic, "C") == []
    # a rising exit is unlawful
    risen = FourPartChord("F5", "C5", "A4", "F3", roman="IV")
    assert any(
        v.rule_id == "KIT2-13-RES" for v in kitson2.check_thirteenth(V13, risen, "C")
    )
    # the seventh is not optional
    no_seventh = FourPartChord("E5", "B4", "D4", "G3", roman="V13")
    assert any(
        v.rule_id == "KIT2-13-SEVENTH"
        for v in kitson2.check_thirteenth(no_seventh, v7, "C")
    )


def test_thirteenth_cells_cover_the_three_ways():
    ex = GENERATORS["thirteenth-cells"](key="C", items=3, seed=1)
    assert sorted(p[0] for p in ex.params["plans"]) == [
        "common tone",
        "decorative",
        "true thirteenth",
    ]
    again = GENERATORS["thirteenth-cells"](key="C", items=3, seed=1)
    assert again.answer_musicxml == ex.answer_musicxml


def _scenes():
    spec = importlib.util.spec_from_file_location(
        "kitson2_08_scenes", MODULE_08 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    return scenes


def test_scene_thirteenths_and_suspensions_follow_their_own_rules():
    """The scene chords' arrangement and connections are checked by
    tests/test_scene_examples.py; here every `thirteenth` example goes
    through check_thirteenth and every `suspension` example through
    check_suspension — the ids in `special_expect` must fire (the wrong
    placements), nothing else may be an error."""
    examples = _scenes().CHORD_EXAMPLES

    def _chord(entry):
        label, (bass, tenor, alto, soprano) = entry
        return FourPartChord(soprano, alto, tenor, bass, roman=label)

    checked = 0
    for name, example in examples.items():
        chords = [_chord(e) for e in example["chords"]]
        if "thirteenth" in example:
            i = example["thirteenth"]
            violations = kitson2.check_thirteenth(chords[i], chords[i + 1], example["key"])
        elif "suspension" in example:
            voice, pitch = example["suspension"]
            violations = kitson2.check_suspension(chords[0], chords[1], voice, pitch, example["key"])
        else:
            continue
        checked += 1
        expect = set(example.get("special_expect", ()))
        fired = {v.rule_id for v in violations}
        errors = {v.rule_id for v in violations if v.severity == Severity.ERROR}
        assert expect <= fired, (name, sorted(expect - fired))
        assert errors <= expect, (name, sorted(errors - expect))
    assert checked >= 8
    # the lessons show all three exits and both placement faults
    assert {"decorative-fall", "true-leap", "held-over"} <= set(examples)
    assert examples["below-the-seventh"]["special_expect"] == {"KIT2-13-ABOVE"}
    assert examples["no-seventh"]["special_expect"] == {"KIT2-13-SEVENTH"}


def test_module08_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_08)
    assert module.book.pages == "72-83"
    assert [lesson.scene for lesson in module.lessons] == [
        "NoEleventhChord",
        "TheDominantThirteenth",
        "PlacingTheThirteenth",
        "TheTrueThirteenth",
        "TheThirteenthHolds",
        "TheMinorThirteenth",
    ]
    out = build_module(MODULE_08, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 5
