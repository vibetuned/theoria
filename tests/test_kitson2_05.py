"""elementary-2 modules 05 and 09 (Kitson Part II chs. V, IX): the
sixteen-bar period and the examination problem types."""

import importlib.util

from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.paths import COURSES_DIR
from theoria.rules import Severity, kitson2

MODULE_05 = COURSES_DIR / "elementary-2" / "modules" / "05-modulation-b"
MODULE_09 = COURSES_DIR / "elementary-2" / "modules" / "09-exam-problems"


def test_flat_side_reads_the_signature():
    assert kitson2.flat_side("F", "C")
    assert kitson2.flat_side("d", "C")
    assert not kitson2.flat_side("G", "C")
    assert not kitson2.flat_side("a", "C")  # the relative sits on neither side


def test_period_scheme_rules():
    good = ["C", "G", ["F", "d"], "C"]
    assert kitson2.check_period_scheme(good, "C") == []
    flat_second = ["C", "F", ["d"], "C"]
    assert any(
        v.rule_id == "KIT2-PERIOD-P2"
        for v in kitson2.check_period_scheme(flat_second, "C")
    )
    lost = ["C", "G", ["F"], "G"]
    assert any(
        v.rule_id == "KIT2-PERIOD-HOME"
        for v in kitson2.check_period_scheme(lost, "C")
    )
    wandering = ["G", "G", ["F"], "C"]
    assert any(
        v.rule_id == "KIT2-PERIOD-P1"
        for v in kitson2.check_period_scheme(wandering, "C")
    )


def test_period_plan_generator_obeys_the_scheme():
    ex = GENERATORS["period-plan"](key="C", items=2, seed=1)
    for scheme in ex.params["schemes"]:
        assert kitson2.check_period_scheme(scheme, "C") == []
        assert not kitson2.flat_side(scheme[1], "C")
        assert all(kitson2.flat_side(k, "C") for k in scheme[2])
    again = GENERATORS["period-plan"](key="C", items=2, seed=1)
    assert again.answer_musicxml == ex.answer_musicxml


def test_exam_problem_generators():
    from conftest import sonorities

    inner = GENERATORS["given-inner-voice"](key="C", items=2, seed=1)
    worksheet = sonorities(inner.worksheet_musicxml)
    assert all(len(chord.pitches) == 1 for chord in worksheet)  # the alto alone

    back = GENERATORS["there-and-back"](key="C", items=2, seed=1)
    assert len(sonorities(back.answer_musicxml)) == 14  # 7 chords per sentence

    ground = GENERATORS["ground-bass"](key="C", items=2, seed=1)
    answers = sonorities(ground.answer_musicxml)
    assert len(answers) >= 18  # three 6-chord statements
    assert all(len(chord.pitches) == 1 for chord in answers[:6])  # the ground alone


def test_scene_constants_pass_the_rules():
    spec = importlib.util.spec_from_file_location(
        "kitson2_09_scenes", MODULE_09 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    def _chord(entry):
        label, (bass, tenor, alto, soprano) = entry
        return FourPartChord(soprano, alto, tenor, bass, roman=label)

    progression = Progression(
        key="C", chords=tuple(_chord(e) for e in scenes.GROUND)
    )
    errors = [
        v for v in kitson2.check_progression(progression) if v.severity == Severity.ERROR
    ]
    assert errors == []

    spec = importlib.util.spec_from_file_location(
        "kitson2_05_scenes", MODULE_05 / "scenes.py"
    )
    scenes5 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes5)
    for name, station_key, cadence in scenes5.STATIONS:
        progression = Progression(
            key=station_key, chords=tuple(_chord(e) for e in cadence)
        )
        errors = [
            v
            for v in kitson2.check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (name, errors)

    # the confirmation and caution cells of the two newer lessons
    for name, key, entries in (
        ("full-close", "C", scenes5.FULL_CLOSE),
        ("half-close-home", "C", scenes5.HALF_CLOSE_HOME),
        ("false-close", "C", scenes5.FALSE_CLOSE),
        ("heavy-arrival", "G", scenes5.HEAVY_ARRIVAL),
        ("light-arrival", "G", scenes5.LIGHT_ARRIVAL),
    ):
        progression = Progression(key=key, chords=tuple(_chord(e) for e in entries))
        errors = [
            v
            for v in kitson2.check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (name, errors)
    # the false close really turns aside to vi
    assert scenes5.FALSE_CLOSE[1][0] == "vi"
    # the light arrival really lands on the first inversion
    assert scenes5.LIGHT_ARRIVAL[1][0] == "I6"


def test_modules_load_and_build_exercises(tmp_path):
    module = load_module(MODULE_05)
    assert module.book.pages == "46-52"
    out = build_module(MODULE_05, skip_videos=True, out_root=tmp_path)
    assert len(sorted((out / "exercises").rglob("exercise.yaml"))) == 4

    module = load_module(MODULE_09)
    assert module.book.pages == "84-106"
    out = build_module(MODULE_09, skip_videos=True, out_root=tmp_path)
    assert len(sorted((out / "exercises").rglob("exercise.yaml"))) == 7
