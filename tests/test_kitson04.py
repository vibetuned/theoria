"""elementary-1 module 04 (Kitson ch. IV): ii and vi, closes, false cadence."""

import importlib.util

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_connection, check_progression

MODULE_04 = COURSES_DIR / "elementary-1" / "modules" / "04-supertonic-submediant"


def test_ii_to_i_is_an_error():
    ii = FourPartChord("D5", "F4", "A3", "D3", roman="ii")
    i = FourPartChord("C5", "E4", "G3", "C3", roman="I")
    violations = check_connection(ii, i, "C")
    assert any(
        v.rule_id == "KIT-II-I" and v.severity == Severity.ERROR
        for v in violations
    )


def test_tritone_step_warning():
    # two parts a major third apart both stepping up a tone into another
    # major third: F-A -> G-B spells the tritone F against B
    first = FourPartChord("A4", "F4", "C4", "F3", roman="IV")
    second = FourPartChord("B4", "G4", "D4", "G3", roman="V")
    ids = {v.rule_id for v in check_connection(first, second, "C")}
    assert "KIT-TRITONE-STEP" in ids


def test_exposed_fifth_at_secondary_triad_warns_except_ii_to_v():
    # outer voices in similar motion into a fifth, soprano by step, at vi:
    # inadvisable (warning) because a secondary triad is involved
    first = FourPartChord("F4", "C4", "A3", "C3", roman="IV")
    second = FourPartChord("E4", "C4", "A3", "A2", roman="vi")
    violations = check_connection(first, second, "C")
    assert any(
        v.rule_id == "KIT-EXPOSED-2ND" and v.severity == Severity.WARNING
        for v in violations
    )

    # the same arrival — even with a leaping soprano — is the book's one
    # licence from ii to V
    ii = FourPartChord("A4", "D4", "F3", "D3", roman="ii")
    v_chord = FourPartChord("D4", "B3", "G3", "G2", roman="V")
    ids = {v.rule_id for v in check_connection(ii, v_chord, "C")}
    assert "KIT-EXPOSED" not in ids
    assert "KIT-EXPOSED-2ND" not in ids


def test_close_approach_realizes_the_catalogue():
    exercise = GENERATORS["close-approach"](key="C", items=4, seed=1)
    names = {name for name, _ in exercise.params["picks"]}
    assert names == {"full close", "false close", "half close"}
    answers = sonorities(exercise.answer_musicxml)
    assert len(answers) == 12
    assert all(len(chord.pitches) == 4 for chord in answers)


def test_false_close_doubles_the_third_of_vi():
    exercise = GENERATORS["close-approach"](key="c", items=3, seed=2)
    answers = sonorities(exercise.answer_musicxml)
    for (name, plan), start in zip(
        exercise.params["picks"], range(0, len(answers), 3)
    ):
        if name != "false close":
            continue
        final = answers[start + 2]  # ... V -> VI
        names = [p.name for p in final.pitches]
        assert names.count("C") == 2  # third of A-flat major VI, doubled
    assert any(name == "false close" for name, _ in exercise.params["picks"])


def test_secondary_plans_include_the_new_chords():
    for seed in (1, 2, 3):
        exercise = GENERATORS["secondary-inner-voices"](key="C", items=6, seed=seed)
        degrees = exercise.params["degrees"]
        assert len(degrees) == 6
        assert {2, 6} & set(degrees)
        assert degrees[-2:] == [5, 1]
        for a, b in zip(degrees, degrees[1:]):
            assert not (a == 2 and b == 1)


def test_scene_constants_pass_the_rules():
    spec = importlib.util.spec_from_file_location(
        "kitson04_scenes", MODULE_04 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    for key, pair in (("C", scenes.FALSE_MAJOR), ("a", scenes.FALSE_MINOR)):
        chords = tuple(
            FourPartChord(p[3], p[2], p[1], p[0], roman=label)
            for label, p in pair
        )
        progression = Progression(key=key, chords=chords)
        errors = [
            v
            for v in check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (key, errors)
        # the doubled third the lesson highlights really is doubled
        submediant_label, submediant = pair[1]
        third_pitches = scenes.DOUBLED_THIRDS[submediant_label]
        assert all(p in submediant for p in third_pitches)


def test_module04_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_04)
    assert [lesson.scene for lesson in module.lessons] == [
        "TheSecondaryTriads",
        "TheFalseCadence",
    ]
    out = build_module(MODULE_04, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 6  # 2+1+2+1 seeds across the configs
