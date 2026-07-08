"""elementary-1 module 05 (Kitson ch. V): first inversions in major."""

import importlib.util

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson import _sixth_voicings
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_chord, check_connection, check_progression

MODULE_05 = COURSES_DIR / "elementary-1" / "modules" / "05-first-inversions"


def _chord(entry):
    label, (bass, tenor, alto, soprano) = entry
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


def test_viib_to_v_is_banned_but_not_the_reverse():
    viib = FourPartChord("B4", "F4", "D4", "D3", roman="vii°6")
    v = FourPartChord("B4", "G4", "D4", "G2", roman="V")
    assert any(
        x.rule_id == "KIT-VIIB-V" for x in check_connection(viib, v, "C")
    )
    assert not any(
        x.rule_id == "KIT-VIIB-V" for x in check_connection(v, viib, "C")
    )


def test_unequal_fifths_licence():
    # tenor C4 -> B3 (a semitone) under soprano G4 -> F4: the P5 becomes a
    # d5 between upper parts with the lower stepping a semitone — allowed
    first = FourPartChord("G4", "E4", "C4", "C3", roman="I")
    second = FourPartChord("F4", "D4", "B3", "D3", roman="vii°6")
    ids = {v.rule_id for v in check_connection(first, second, "C")}
    assert "KIT-5-D5" not in ids

    # the same interval pair involving the bass is always flagged:
    # bass B2-F3 (d5) moving to A2-E3 (P5) in parallel
    bass_first = FourPartChord("D4", "A3", "F3", "B2")
    bass_second = FourPartChord("C4", "G3", "E3", "A2")
    ids = {v.rule_id for v in check_connection(bass_first, bass_second, "C")}
    assert "KIT-5-D5" in ids


def test_bass_leap_with_sixth_chord_warns():
    i6 = FourPartChord("C5", "G4", "C4", "E3", roman="I6")
    vi = FourPartChord("A4", "E4", "C4", "A2", roman="vi")
    violations = check_connection(i6, vi, "C")
    assert any(
        v.rule_id == "KIT-6-LEAP" and v.severity == Severity.WARNING
        for v in violations
    )


def test_sixth_voicings_put_the_third_in_the_bass():
    from music21 import pitch as m21_pitch

    for degree, third_name in ((1, "E"), (2, "F"), (5, "B"), (7, "D")):
        voicings = _sixth_voicings(degree, "C")
        assert voicings
        for chord in voicings:
            assert m21_pitch.Pitch(chord.bass).name == third_name
            assert len({m21_pitch.Pitch(p).pitchClass for p in chord.pitches()}) == 3


def test_sixth_arrangement_two_ways_over_one_bass():
    exercise = GENERATORS["sixth-arrangement"](key="C", items=4, seed=1)
    given = sonorities(exercise.worksheet_musicxml)
    answers = sonorities(exercise.answer_musicxml)
    assert len(given) == 8 and len(answers) == 8
    for g, a in zip(given, answers):
        assert len(g.pitches) == 1
        assert len(a.pitches) == 4
        assert a.pitches[0].nameWithOctave == g.pitches[0].nameWithOctave
    for first, second in zip(answers[::2], answers[1::2]):
        assert first.pitches[-1] != second.pitches[-1]


def test_figured_phrase_keeps_given_voices():
    exercise = GENERATORS["figured-phrase"](key="C", items=2, seed=1)
    given = sonorities(exercise.worksheet_musicxml)
    answers = sonorities(exercise.answer_musicxml)
    assert len(given) == len(answers) == 12  # two 6-chord phrases
    for g, a in zip(given, answers):
        assert len(g.pitches) == 2 and len(a.pitches) == 4
        assert g.pitches[0] == a.pitches[0]
        assert g.pitches[-1] == a.pitches[-1]


def test_cadence_approach_6_catalogue():
    exercise = GENERATORS["cadence-approach-6"](key="C", items=4, seed=1)
    names = {name for name, _ in exercise.params["picks"]}
    assert names == {"full close", "false close", "half close", "plagal close"}
    assert sonorities(exercise.worksheet_musicxml) == []
    answers = sonorities(exercise.answer_musicxml)
    assert len(answers) == 12
    assert all(len(c.pitches) == 4 for c in answers)


def test_scene_constants_pass_and_the_kill_pair_fails():
    spec = importlib.util.spec_from_file_location(
        "kitson05_scenes", MODULE_05 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    for sequence in (scenes.PASSING_WALK, scenes.SMOOTH_CLOSE):
        progression = Progression(
            key="C", chords=tuple(_chord(entry) for entry in sequence)
        )
        errors = [
            v
            for v in check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], errors

    kill = Progression(
        key="C", chords=tuple(_chord(entry) for entry in scenes.KILL_PAIR)
    )
    assert any(
        v.rule_id == "KIT-VIIB-V" for v in check_progression(kill)
    )


def test_module05_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_05)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheFirstInversions",
        "TheSixthChordMoves",
    ]
    out = build_module(MODULE_05, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 6
