"""elementary-2 module 03 (Kitson Part II ch. III): changing notes,
anticipations, chromatic passing notes."""

import importlib.util

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.paths import COURSES_DIR
from theoria.rules import Severity, kitson2

MODULE_03 = COURSES_DIR / "elementary-2" / "modules" / "03-changing-notes"

I_CHORD = FourPartChord("G4", "E4", "C4", "C3", roman="I")


def test_changing_notes_need_the_semitone_below_the_fifth():
    # soprano G is the fifth of I: F sharp below, A above — fine
    fine = kitson2.check_changing_notes(I_CHORD, "soprano", "A4", "F#4", "C")
    assert not any(v.severity == Severity.ERROR for v in fine)
    # F natural below the fifth: the Part I auxiliary distance complains
    coarse = kitson2.check_changing_notes(I_CHORD, "soprano", "A4", "F4", "C")
    assert any(v.rule_id == "KIT-AUX-LOW" for v in coarse)
    # two notes on the same side are no group at all
    lopsided = kitson2.check_changing_notes(I_CHORD, "soprano", "A4", "B4", "C")
    assert any(v.rule_id == "KIT2-CHG-PAIR" for v in lopsided)


def test_anticipation_must_be_the_coming_note():
    v_chord = FourPartChord("D5", "D4", "B3", "G3", roman="V")
    i_chord = FourPartChord("C5", "E4", "C4", "C3", roman="I")
    good = kitson2.check_anticipation(v_chord, i_chord, "soprano", "C5", "C")
    assert not any(v.severity == Severity.ERROR for v in good)
    wrong = kitson2.check_anticipation(v_chord, i_chord, "soprano", "B4", "C")
    assert any(v.rule_id == "KIT2-ANT" for v in wrong)
    inner = kitson2.check_anticipation(v_chord, i_chord, "alto", "C4", "C")
    assert any(v.rule_id == "KIT2-ANT-TOP" for v in inner)


def test_chromatic_passing_rules():
    iv_chord = FourPartChord("A4", "F4", "C4", "F3", roman="IV")
    # G-G#-A over I: semitone in, semitone out, no minor-third shadow
    good = kitson2.check_chromatic_passing(I_CHORD, iv_chord, "soprano", "G#4", "C")
    assert good == []
    # G-A#-A is no chromatic passing note
    bad = kitson2.check_chromatic_passing(I_CHORD, iv_chord, "soprano", "A#4", "C")
    assert any(v.rule_id == "KIT2-CHROM" for v in bad)
    # E-flat over I shadows the minor third
    d_chord = FourPartChord("D5", "F4", "B3", "G3", roman="V")
    high_i = FourPartChord("E5", "G4", "C4", "C3", roman="I")
    shadow = kitson2.check_chromatic_passing(high_i, d_chord, "soprano", "E-5", "C")
    assert any(v.rule_id == "KIT2-CHROM-3RD" for v in shadow)


def test_generators_are_deterministic_and_labelled():
    ex = GENERATORS["changing-notes"](key="C", items=5, seed=1)
    ways = {plan[0] for plan in ex.params["plans"]}
    assert ways == {
        "group above-below",
        "group below-above",
        "curtailed group",
        "descending thirds",
        "ascending thirds",
    }
    again = GENERATORS["changing-notes"](key="C", items=5, seed=1)
    assert again.answer_musicxml == ex.answer_musicxml

    ant = GENERATORS["anticipation-rewrite"](key="C", items=3, seed=1)
    assert len(sonorities(ant.worksheet_musicxml)) == 6  # plain pairs


def test_scene_constants_pass_the_rules():
    spec = importlib.util.spec_from_file_location(
        "kitson2_03_scenes", MODULE_03 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    def _chord(entry):
        label, (bass, tenor, alto, soprano) = entry
        return FourPartChord(soprano, alto, tenor, bass, roman=label)

    group_chord = _chord(scenes.GROUP_CHORD)
    upper, lower = scenes.GROUP_LINE[1], scenes.GROUP_LINE[2]
    assert not any(
        v.severity == Severity.ERROR
        for v in kitson2.check_changing_notes(group_chord, "soprano", upper, lower, "C")
    )

    for name, entries in (
        ("anticipation", scenes.ANTICIPATION),
        ("chromatic", scenes.CHROMATIC),
    ):
        progression = Progression(key="C", chords=tuple(_chord(e) for e in entries))
        errors = [
            v
            for v in kitson2.check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (name, errors)

    first, second = (_chord(e) for e in scenes.ANTICIPATION)
    assert not any(
        v.severity == Severity.ERROR
        for v in kitson2.check_anticipation(
            first, second, "soprano", second.soprano, "C"
        )
    )
    first, second = (_chord(e) for e in scenes.CHROMATIC)
    assert kitson2.check_chromatic_passing(
        first, second, "soprano", scenes.CHROMATIC_NOTE, "C"
    ) == []


def test_module03_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_03)
    assert module.book.pages == "24-33"
    assert [lesson.scene for lesson in module.lessons] == [
        "TheChangingNotes",
        "TheAnticipation",
        "ChromaticColour",
    ]
    out = build_module(MODULE_03, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 7
