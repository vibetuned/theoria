"""elementary-2 module 03 (Kitson Part II ch. III): changing notes,
anticipations, chromatic passing notes."""

import importlib.util

from conftest import sonorities
from theoria.core import FourPartChord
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


def test_scene_decorations_follow_the_rules():
    # the chords are checked by tests/test_scene_examples.py (CHORD_EXAMPLES);
    # here: the soprano's notes between them, with the ch. III checkers
    from theoria.core.pitches import semitones_between

    spec = importlib.util.spec_from_file_location(
        "kitson2_03_scenes", MODULE_03 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    deco = scenes.DECORATIONS

    def _chord(voices, roman):
        bass, tenor, alto, soprano = voices
        return FourPartChord(soprano, alto, tenor, bass, roman=roman)

    group_chord = _chord(scenes.I_G, "I")
    for name in ("above-below", "below-above"):
        upper, lower = sorted(deco[name], key=lambda p: -semitones_between("C4", p))
        assert not any(
            v.severity == Severity.ERROR
            for v in kitson2.check_changing_notes(group_chord, "soprano", upper, lower, "C")
        ), name
    # the "ugly" version really breaks the semitone rule
    upper, lower = deco["coarse"]
    assert any(
        v.rule_id == "KIT-AUX-LOW"
        for v in kitson2.check_changing_notes(group_chord, "soprano", upper, lower, "C")
    )
    # across a third: the step beyond each harmony note (E D B C, C D F E)
    assert [scenes.I_E[3], *deco["falling-third"], scenes.I_C[3]] == ["E5", "D5", "B4", "C5"]
    assert [scenes.I_C[3], *deco["rising-third"], scenes.I_E[3]] == ["C5", "D5", "F5", "E5"]
    # the anticipation is the coming note
    first, second = _chord(scenes.V_ANT, "V"), _chord(scenes.I_ANT, "I")
    assert not any(
        v.severity == Severity.ERROR
        for v in kitson2.check_anticipation(first, second, "soprano", deco["anticipation"][0], "C")
    )
    # the chromatic passing note: semitone in, semitone out, no shadow
    first, second = _chord(scenes.I_G, "I"), _chord(scenes.IV_CHROM, "IV")
    assert kitson2.check_chromatic_passing(first, second, "soprano", deco["chromatic"][0], "C") == []
    # Ex. 35: the good run moves only in semitones, the poor one does not
    good = [scenes.I_C[3], *deco["run-good"], scenes.I_E[3]]
    poor = [scenes.I_C[3], *deco["run-poor"], scenes.I_E[3]]
    assert {semitones_between(a, b) for a, b in zip(good, good[1:])} == {1}
    assert 2 in {semitones_between(a, b) for a, b in zip(poor, poor[1:])}


def test_module03_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_03)
    assert module.book.pages == "24-33"
    assert [lesson.scene for lesson in module.lessons] == [
        "TheChangingNotes",
        "TheLowerChangingNote",
        "ChangingNotesAcrossAThird",
        "TheAnticipation",
        "ChromaticPassingNotes",
    ]
    out = build_module(MODULE_03, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 7
