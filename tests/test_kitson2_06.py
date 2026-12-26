"""elementary-2 module 06 (Kitson Part II ch. VI): suspensions."""

import importlib.util

from theoria.core import FourPartChord
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.paths import COURSES_DIR
from theoria.rules import Severity, kitson2

MODULE_06 = COURSES_DIR / "elementary-2" / "modules" / "06-suspensions"

# a 4-3 in C: IV prepares F, which strikes with I and resolves to E
IV_PREP = FourPartChord("F5", "C5", "A4", "F3", roman="IV")
I_RES = FourPartChord("E5", "C5", "G4", "C3", roman="I")


def test_suspension_must_be_prepared_and_fall_by_step():
    good = kitson2.check_suspension(IV_PREP, I_RES, "soprano", "F5", "C")
    assert not any(v.severity == Severity.ERROR for v in good)
    # G5 was never in the prep chord's soprano
    unprepared = kitson2.check_suspension(IV_PREP, I_RES, "soprano", "G5", "C")
    assert any(v.rule_id == "KIT2-SUS-PREP" for v in unprepared)
    # a leap into the resolution is no suspension
    leap = FourPartChord("C5", "G4", "E4", "C3", roman="I")
    prep = FourPartChord("F5", "C5", "A4", "F3", roman="IV")
    stuck = kitson2.check_suspension(prep, leap, "soprano", "F5", "C")
    assert any(v.rule_id == "KIT2-SUS-STEP" for v in stuck)


def test_suspension_never_struck_against_its_resolution():
    # E already sounding in the alto while F strikes above it
    doubled = FourPartChord("E5", "E4", "G4", "C3", roman="I")
    violations = kitson2.check_suspension(IV_PREP, doubled, "soprano", "F5", "C")
    assert any(v.rule_id == "KIT2-SUS-STRIKE" for v in violations)
    # the bass is exempt: C in the bass under a 9-8's D is lawful
    v6 = FourPartChord("D5", "G4", "G3", "B2", roman="V6")
    nine_eight = FourPartChord("C5", "E4", "G3", "C3", roman="I")
    fine = kitson2.check_suspension(v6, nine_eight, "soprano", "D5", "C")
    assert not any(v.severity == Severity.ERROR for v in fine)


def test_upward_resolution_only_from_a_semitone():
    # B rising to C (major seventh): allowed
    v_chord = FourPartChord("B4", "G4", "D4", "G3", roman="V")
    i_chord = FourPartChord("C5", "G4", "E4", "C4", roman="I")
    up = kitson2.check_suspension(v_chord, i_chord, "soprano", "B4", "C")
    assert not any(v.rule_id == "KIT2-SUS-UP" for v in up)
    # A rising a whole tone to B: forbidden
    prep = FourPartChord("A4", "F4", "D4", "D3", roman="ii")
    g_chord = FourPartChord("B4", "G4", "D4", "G3", roman="V")
    whole = kitson2.check_suspension(prep, g_chord, "soprano", "A4", "C")
    assert any(v.rule_id == "KIT2-SUS-UP" for v in whole)


def test_bass_suspensions_figure_five_two():
    # C held under V6: D (2nd) and G (5th) above — lawful 5/2
    i_chord = FourPartChord("E4", "G3", "C3", "C3", roman="I")
    v6 = FourPartChord("D4", "G3", "D3", "B2", roman="V6")
    fine = kitson2.check_suspension(i_chord, v6, "bass", "C3", "C")
    assert not any(v.severity == Severity.ERROR for v in fine)
    # an upper part sounding the resolution B: forbidden
    with_b = FourPartChord("B3", "G3", "D3", "B2", roman="V6")
    bad = kitson2.check_suspension(i_chord, with_b, "bass", "C3", "C")
    assert any(v.rule_id == "KIT2-SUS-BASS" for v in bad)


def test_generators_cover_the_catalogue():
    ex = GENERATORS["suspension-cells"](key="C", items=5, seed=1)
    names = {plan[0] for plan in ex.params["plans"]}
    assert names == {"9 8", "4 3", "6 5", "7 6", "7 8 rising"}
    again = GENERATORS["suspension-cells"](key="C", items=5, seed=1)
    assert again.answer_musicxml == ex.answer_musicxml

    orn = GENERATORS["ornamental-resolution"](key="C", items=3, seed=1)
    ways = {plan[0] for plan in orn.params["plans"]}
    assert ways == {"to another factor", "lower auxiliary", "filled"}

    bass = GENERATORS["bass-suspension"](key="C", items=2, seed=1)
    assert all(plan[0] == "5/2" for plan in bass.params["plans"])


def test_scene_suspensions_pass_check_suspension():
    """Every suspension a lesson video shows (scenes.py CHORD_EXAMPLES
    entries carrying `suspension`) is run through the ch. VI rules: the
    ids in `special_expect` must fire, no other ERROR may. The plain
    progressions themselves are checked by tests/test_scene_examples.py."""
    spec = importlib.util.spec_from_file_location(
        "kitson2_06_scenes", MODULE_06 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    def _chord(entry):
        label, (bass, tenor, alto, soprano) = entry
        return FourPartChord(soprano, alto, tenor, bass, roman=label)

    checked = 0
    for name, example in scenes.CHORD_EXAMPLES.items():
        if "suspension" not in example:
            continue
        prep, res = (_chord(e) for e in example["chords"])
        voice, pitch = example["suspension"]
        violations = kitson2.check_suspension(prep, res, voice, pitch, example["key"])
        fired = {v.rule_id for v in violations}
        errors = {v.rule_id for v in violations if v.severity == Severity.ERROR}
        expect = set(example.get("special_expect", ()))
        assert expect <= fired, (name, sorted(expect - fired))
        assert errors <= expect, (name, sorted(errors - expect))
        checked += 1
    assert checked >= 10
    # the three wrong suspensions each show their own law
    specials = {
        name: example.get("special_expect")
        for name, example in scenes.CHORD_EXAMPLES.items()
        if example.get("special_expect")
    }
    assert set().union(*specials.values()) == {
        "KIT2-SUS-STRIKE", "KIT2-SUS-BASS", "KIT2-SUS-UP"
    }


def test_module06_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_06)
    assert module.book.pages == "53-64"
    assert [lesson.scene for lesson in module.lessons] == [
        "TheSuspension",
        "NamingSuspensions",
        "NotAgainstItsResolution",
        "TheStrongBeat",
        "SuspensionsKeepTheirFaults",
        "TheBassSuspension",
        "RisingSuspensions",
        "OrnamentalResolutions",
    ]
    out = build_module(MODULE_06, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 8
