"""elementary-2 module 01 (Kitson Part II ch. I): diatonic chords of the
seventh — preparation, resolution onto the third, chains in sequence, II7 at
the cadences."""

from music21 import pitch as m21_pitch

import pytest
from conftest import sonorities
from theoria.core import FourPartChord
from theoria.core.harmony import diatonic_seventh_tones
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson2 import _diatonic_seventh_voicings, _seventh_label
from theoria.paths import COURSES_DIR
from theoria.rules import kitson as part1
from theoria.rules import kitson2
from theoria.rules.model import ELEMENTARY_HARMONY_1920_PART2

MODULE_01 = COURSES_DIR / "elementary-2" / "modules" / "01-diatonic-sevenths"


def test_diatonic_seventh_tones_stay_in_the_scale():
    # degree 7 in major is HALF-diminished: A natural, not the borrowed A flat
    _, names = diatonic_seventh_tones(7, "C")
    assert sorted(names.values()) == ["A", "B", "D", "F"]
    _, names = diatonic_seventh_tones(2, "a")
    assert sorted(names.values()) == ["A", "B", "D", "F"]
    # degree 7 in minor is the true diminished seventh (ch. II §2c)
    _, names = diatonic_seventh_tones(7, "a")
    assert sorted(names.values()) == ["B", "D", "F", "G#"]
    with pytest.raises(KeyError):  # the leading-note-carrying degrees stay out
        diatonic_seventh_tones(1, "a")


def test_seventh_labels_use_the_modern_convention():
    assert _seventh_label(2, "C") == "ii7"
    assert _seventh_label(7, "C") == "viiø7"
    assert _seventh_label(2, "a") == "iiø7"
    assert _seventh_label(6, "a") == "VI7"
    assert _seventh_label(2, "C", "6/5") == "ii6/5"


def test_seventh_voicings_fix_the_bass_by_figure():
    for figure, bass_name in (("7", "D"), ("6/5", "F"), ("4/3", "A"), ("2", "C")):
        voicings = _diatonic_seventh_voicings(2, "C", figure)
        assert voicings
        for chord in voicings:
            assert m21_pitch.Pitch(chord.bass).name == bass_name


# hand-built C major chords for the connection rules
I_TENOR_C = FourPartChord("G4", "E4", "C4", "C3", roman="I")
II7 = FourPartChord("A4", "F4", "C4", "D3", roman="ii7")
V_AFTER = FourPartChord("G4", "D4", "B3", "G2", roman="V")
I64 = FourPartChord("G4", "E4", "C4", "G2", roman="I6/4")


def test_the_seventh_must_be_prepared():
    assert not any(
        v.rule_id == "KIT2-7-PREP"
        for v in kitson2.check_connection(I_TENOR_C, II7, "C")
    )
    no_c = FourPartChord("G4", "D4", "B3", "G2", roman="V")  # no C anywhere
    assert any(
        v.rule_id == "KIT2-7-PREP" for v in kitson2.check_connection(no_c, II7, "C")
    )


def test_the_seventh_falls_onto_the_third():
    # C (the seventh, tenor) falls to B, the third of V
    assert not any(
        v.rule_id == "KIT2-7-THIRD"
        for v in kitson2.check_connection(II7, V_AFTER, "C")
    )
    # held into a plain tonic chord instead: flagged
    stuck = FourPartChord("G4", "E4", "C4", "C3", roman="I")
    assert any(
        v.rule_id == "KIT2-7-THIRD" for v in kitson2.check_connection(II7, stuck, "C")
    )


def test_the_seventh_may_hold_into_the_cadential_six_four():
    # §10: the seventh remains to be the fourth from the bass of the six-four
    violations = kitson2.check_connection(II7, I64, "C")
    assert not any(v.rule_id == "KIT2-7-THIRD" for v in violations)
    assert not any(v.rule_id == "KIT-7-RESOLVE" for v in violations)


def test_the_falling_leading_note_of_i7_is_exempt():
    i7 = FourPartChord("B4", "E4", "G3", "C3", roman="I7")
    iv = FourPartChord("A4", "F4", "A3", "F3", roman="IV")
    # Part I alone would force the soprano B to rise
    assert any(
        v.rule_id == "KIT-LN-RISE" for v in part1.check_connection(i7, iv, "C")
    )
    # the Part II layer knows the seventh's duty to fall outranks it
    violations = kitson2.check_connection(i7, iv, "C")
    assert not any(v.rule_id == "KIT-LN-RISE" for v in violations)
    assert not any(v.rule_id == "KIT2-7-THIRD" for v in violations)


def test_minor_vocabulary_is_restricted():
    # i7 carries the leading note as its seventh: practically useless (§9)
    i7 = FourPartChord("G#4", "E4", "C4", "A2", roman="i7")
    assert any(
        v.rule_id == "KIT2-MINOR-7" for v in kitson2.check_chord(i7, "a")
    )
    ii7 = FourPartChord("A4", "F4", "D4", "B2", roman="iiø7")
    assert not any(
        v.rule_id == "KIT2-MINOR-7" for v in kitson2.check_chord(ii7, "a")
    )
    # iv7 is sanctioned by ch. II §2(a) ("also in minor key")
    iv7 = FourPartChord("C5", "A4", "F4", "D3", roman="iv7")
    assert not any(
        v.rule_id == "KIT2-MINOR-7" for v in kitson2.check_chord(iv7, "a")
    )


def test_chain_generator_holds_thirds_and_falls_by_step():
    exercise = GENERATORS["seventh-chain"](key="C", items=6, seed=1)
    assert exercise.params["plan"] == [
        1, [4, "7"], [7, "7"], [3, "7"], [6, "7"], [2, "7"], [5, "7"], 1
    ]
    answers = sonorities(exercise.answer_musicxml)
    assert len(answers) == 8
    assert all(len(chord.pitches) == 4 for chord in answers)
    again = GENERATORS["seventh-chain"](key="C", items=6, seed=1)
    assert again.answer_musicxml == exercise.answer_musicxml
    # the worksheet gives only the two pattern chords
    given = [s for s in sonorities(exercise.worksheet_musicxml)]
    assert len(given) == 2


def test_preparation_generator_covers_the_cells():
    exercise = GENERATORS["seventh-preparation"](key="C", items=8, seed=1)
    names = {name for name, _ in exercise.params["picks"]}
    assert names == {
        "ii7 to V",
        "I7 to IV",
        "iii7 to vi",
        "vi7 to ii",
        "first inversion",
        "third inversion",
        "through the six-four",
    }
    assert exercise.sources[0].work == ELEMENTARY_HARMONY_1920_PART2


def _load_scenes():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "kitson2_01_scenes", MODULE_01 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    return scenes


# the scene chords themselves are checked by tests/test_scene_examples.py
# (scenes.py CHORD_EXAMPLES); here: the captions' claims about them


def test_scene_chords_do_what_the_captions_say():
    scenes = _load_scenes()
    # the chain really holds each third over to become the next seventh
    for j, pitch in enumerate(("E4", "A3", "D4", "G3", "C4", "F3")):
        assert pitch in scenes.CHAIN[j][1] and pitch in scenes.CHAIN[j + 1][1]
    # preparation: the tenor's C is held from IV into ii7; the wrong
    # example has C, but in another part
    assert scenes.IV_PREP[1] == scenes.II7[1] == "C4"
    assert scenes.VI_ELSEWHERE[1] != "C4" and scenes.VI_ELSEWHERE[3] == "C5"
    # resolution: tenor C falls to B; the wrong example rises
    assert scenes.V_RESOLVED[1] == "B3" and scenes.V_RISEN[1] == "D4"
    # the six-four demo holds the seventh as the fourth, then falls at V
    assert scenes.II7[1] == scenes.I64[1] == "C4" and scenes.V_AFTER[1] == "B3"
    # third inversion: the bass carries the seventh down to V6
    assert scenes.II42[0] == "C3" and scenes.V6[0] == "B2"
    # cadences: the soprano's seventh C falls to the leading note
    assert scenes.II7_CAD[3] == "C5" and scenes.V_CAD[3] == "B4"


def test_module01_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_01)
    assert module.course_slug == "elementary-2"
    assert module.book.pages == "7-16"
    assert [lesson.scene for lesson in module.lessons] == [
        "TheDiatonicSevenths",
        "PreparingTheSeventh",
        "ResolvingTheSeventh",
        "InvertedSevenths",
        "TheChainOfSevenths",
        "SupertonicSeventhCadences",
        "ThroughTheSixFour",
        "SeventhsInMinor",
    ]
    out = build_module(MODULE_01, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 10  # 2+1 + 1+1 + 1+1 + 2+1 seeds
    for manifest in manifests:
        assert (manifest.parent / "worksheet.musicxml").exists()
        assert (manifest.parent / "answer.musicxml").exists()
