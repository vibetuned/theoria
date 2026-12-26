"""elementary-2 module 02 (Kitson Part II ch. II): particular uses of some
diatonic sevenths — the added sixth, the freed resolutions, the borrowed
diminished seventh."""

import importlib.util

from conftest import sonorities
from theoria.core import FourPartChord
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.paths import COURSES_DIR
from theoria.rules import kitson2
from theoria.rules.schoenberg import _roman_parts

MODULE_02 = COURSES_DIR / "elementary-2" / "modules" / "02-sevenths-particular-uses"

# C major helpers
I_CHORD = FourPartChord("C5", "G4", "E4", "C4", roman="I")
ADDED_SIXTH = FourPartChord("C5", "A4", "D4", "F3", roman="ii6/5")
IV7 = FourPartChord("C5", "A4", "E4", "F3", roman="IV7")
V_CHORD = FourPartChord("B4", "G4", "D4", "G3", roman="V")
DIM7 = FourPartChord("D5", "A-4", "F4", "B3", roman="vii°7")


def test_added_sixth_may_stand_still():
    # ii6/5 to I: the seventh (C) holds — a particular use, not a violation
    final = FourPartChord("C5", "G4", "E4", "C3", roman="I")
    violations = kitson2.check_connection(ADDED_SIXTH, final, "C")
    assert not any(v.rule_id == "KIT2-7-THIRD" for v in violations)
    # but outside the catalogue the standing seventh is still an error
    to_v = FourPartChord("C5", "G4", "D4", "G3", roman="V")
    assert any(
        v.rule_id == "KIT2-7-THIRD"
        for v in kitson2.check_connection(ADDED_SIXTH, to_v, "C")
    )


def test_freed_resolution_accepts_iv7_to_v():
    # E (the seventh) falls to D, the FIFTH of V — freed by ch. II §2
    violations = kitson2.check_connection(IV7, V_CHORD, "C")
    assert not any(v.rule_id == "KIT2-7-THIRD" for v in violations)


def test_the_bass_must_quit_a_freed_seventh_by_step():
    # IV7 resolving to V with the bass leaping F3 -> G2
    leap = FourPartChord("B4", "G4", "D4", "G2", roman="V")
    assert any(
        v.rule_id == "KIT2-7-BASS" for v in kitson2.check_connection(IV7, leap, "C")
    )
    assert not any(
        v.rule_id == "KIT2-7-BASS" for v in kitson2.check_connection(IV7, V_CHORD, "C")
    )


def test_free_sevenths_waives_preparation():
    # an opening chord with no E in the tenor: the seventh arrives unprepared
    no_prep = FourPartChord("G4", "E4", "C4", "C3", roman="I")
    strict = kitson2.check_connection(no_prep, IV7, "C")
    assert any(v.rule_id == "KIT2-7-PREP" for v in strict)
    freed = kitson2.check_connection(no_prep, IV7, "C", free_sevenths=True)
    assert not any(v.rule_id == "KIT2-7-PREP" for v in freed)


def test_borrowed_diminished_seventh_is_detected():
    # the flattened seventh (A flat) is found and must fall to G
    final = FourPartChord("C5", "G4", "E4", "C4", roman="I")
    violations = kitson2.check_connection(DIM7, final, "C", free_sevenths=True)
    assert not any(v.rule_id == "KIT2-7-THIRD" for v in violations)
    parts = kitson2._diatonic_seventh_parts(DIM7, "C")
    assert parts is not None and parts[2] == 8  # A flat


def test_seventh_above_root_warning():
    # IV6/5 with the seventh (E) below the root (F): warned
    low_seventh = FourPartChord("C5", "F4", "E4", "A3", roman="IV6/5")
    assert any(
        v.rule_id == "KIT2-7-ABOVE" for v in kitson2.check_chord(low_seventh, "C")
    )
    fine = FourPartChord("E5", "C5", "F4", "A3", roman="IV6/5")
    assert not any(
        v.rule_id == "KIT2-7-ABOVE" for v in kitson2.check_chord(fine, "C")
    )


def test_generators_cover_the_particular_uses():
    exercise = GENERATORS["freed-resolution"](key="C", items=6, seed=1)
    names = {name for name, _ in exercise.params["picks"]}
    assert names == {
        "IV7 to V",
        "IV7 through the six-four",
        "VI7 to V7",
        "VII7 to V7",
        "the leading seventh",
        "the borrowed diminished seventh",
    }
    again = GENERATORS["freed-resolution"](key="C", items=6, seed=1)
    assert again.answer_musicxml == exercise.answer_musicxml

    context = GENERATORS["seventh-context"](key="C", items=4, seed=1)
    # the worksheet gives exactly one chord per three-chord cell
    assert len(sonorities(context.worksheet_musicxml)) == 4
    assert len(sonorities(context.answer_musicxml)) == 12


def test_scene_chords_do_what_the_captions_say():
    # the chords themselves are checked by tests/test_scene_examples.py
    # (scenes.py CHORD_EXAMPLES); here: the captions' claims about them
    spec = importlib.util.spec_from_file_location(
        "kitson2_02_scenes", MODULE_02 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    # the added sixth holds its C (soprano) still into I; vi6/5 its G (alto)
    assert scenes.II65[3] == scenes.I_LOW[3] == "C5"
    assert scenes.VI65[2] == scenes.V_FROM_VI65[2] == "G4"
    assert scenes.VI65_A[1] == "F#3" and scenes.VI65_A[2] == scenes.V_A[2] == "E4"
    # freed resolutions: E onto D (tenor), G onto F (soprano), A onto G (alto)
    assert (scenes.IV7[1], scenes.V_FROM_IV7[1]) == ("E4", "D4")
    assert (scenes.VI7[3], scenes.V7_FROM_VI7[3]) == ("G5", "F5")
    assert (scenes.VII7[2], scenes.V65[2]) == ("A4", "G4")
    # IV6/5: the seventh E below the root F, then above it
    assert scenes.IV65_BELOW[1] == "E4" and scenes.IV65_BELOW[2] == "F4"
    assert scenes.IV65_ABOVE[3] == "E5" and scenes.IV65_ABOVE[2] == "F4"
    # the borrowed chord really carries the flattened tone, falling to G
    assert scenes.DIM7_C[2] == "A-4" and scenes.I_HIGH[2] == "G4"
    examples = scenes.CHORD_EXAMPLES
    assert examples["borrowed-diminished-seventh"]["options"] == {"free_sevenths": True}


def test_minor_forms_follow_the_transcribed_figures():
    from theoria.exercises.kitson2 import (
        _minor_added_sixth_voicings,
        _raised_sixth_seventh_voicings,
    )

    # A minor: the added sixth is A-C-E plus F sharp, tonic in the bass
    from music21 import pitch as m21_pitch

    voicings = _minor_added_sixth_voicings("a")
    assert voicings
    for chord in voicings[:5]:
        names = {m21_pitch.Pitch(p).name for p in chord.pitches()}
        assert names == {"A", "C", "E", "F#"}
        assert m21_pitch.Pitch(chord.bass).name == "A"
    # and the root-position form puts the raised sixth in the bass
    sevenths = _raised_sixth_seventh_voicings("a")
    assert all(m21_pitch.Pitch(c.bass).name == "F#" for c in sevenths[:5])

    ex = GENERATORS["added-sixth-close"](key="a", items=2, seed=1)
    assert all(name == "added sixth" for name, _ in ex.params["picks"])
    freed = GENERATORS["freed-resolution"](key="a", items=5, seed=1)
    assert "raised VI7 to V7" in {name for name, _ in freed.params["picks"]}


def test_borrowed_supertonic_carries_the_flattened_sixth():
    from music21 import pitch as m21_pitch

    ex = GENERATORS["borrowed-supertonic"](key="A", items=3, seed=1)
    answers = sonorities(ex.answer_musicxml)
    names = {p.name for chord in answers for p in chord.pitches}
    assert "F" in names  # the borrowed tone in A major


def test_module02_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_02)
    assert module.book.pages == "17-23"
    assert [lesson.scene for lesson in module.lessons] == [
        "TheAddedSixth",
        "AddedSixthOnTheTonic",
        "FreedResolutions",
        "TheLeadingSeventh",
        "SeventhAboveTheRoot",
        "TheDiminishedSeventh",
    ]
    out = build_module(MODULE_02, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 11
