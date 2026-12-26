"""elementary-2 modules 05 and 09 (Kitson Part II chs. V, IX): the
sixteen-bar period and the examination problem types."""

import importlib.util

from theoria.core import FourPartChord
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


def _scenes(module_dir, name):
    spec = importlib.util.spec_from_file_location(name, module_dir / "scenes.py")
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)
    return scenes


def _chord(label, voices):
    bass, tenor, alto, soprano = voices
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


# the scenes' chords are checked by tests/test_scene_examples.py
# (CHORD_EXAMPLES); these tests cover what that generic check cannot


def test_module05_scenes_show_what_they_claim():
    scenes = _scenes(MODULE_05, "kitson2_05_scenes")
    # ProvingTheNewKey: without a foreign note nothing has modulated; with
    # the F sharp, G's own V-I establishes G (ch. IV §1)
    assert [
        v.rule_id
        for v in kitson2.check_key_establishment(
            _chord("V", scenes.M_II), _chord("I", scenes.M_GI), "C"
        )
    ] == ["KIT2-MOD-FOREIGN"]
    assert kitson2.check_key_establishment(
        _chord("V", scenes.M_GV), _chord("I", scenes.M_GI), "C"
    ) == []
    # TheHalfCloseInPassing: V-VI brings F natural against G's F sharp in
    # another part; V-i (= ii of G) does not
    assert any(
        v.rule_id == "KIT2-FALSE-REL"
        for v in kitson2.check_false_relation(
            _chord("VI", scenes.H_VI), _chord("V", scenes.H_GV)
        )
    )
    assert kitson2.check_false_relation(
        _chord("i", scenes.H_I), _chord("V", scenes.H_GV)
    ) == []
    # ChromaticIsNotTravel: C sharp kept in C is a lawful chromatic passing note
    assert kitson2.check_chromatic_passing(
        _chord("I", scenes.O_I), _chord("V", scenes.O_V), "soprano", "C#5", "C"
    ) == []


def test_module09_scene_figures_follow_the_rules():
    from theoria.rules import kitson as part1

    examples = _scenes(MODULE_09, "kitson2_09_scenes").CHORD_EXAMPLES
    suspensions = [e for e in examples.values() if "suspension" in e]
    assert len(suspensions) == 4  # tied bass, tied melody, the ground's 9-8 and 4-3
    for example in suspensions:
        prep, res = (_chord(label, voices) for label, voices in example["chords"])
        voice, pitch = example["suspension"]
        errors = [
            v
            for v in kitson2.check_suspension(prep, res, voice, pitch, example["key"])
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (voice, pitch, errors)
    # the ground's last statement: passing notes and an auxiliary (Part I)
    decorated = examples["ground-decorated"]
    chords = [_chord(label, voices) for label, voices in decorated["chords"]]
    for i, voice, pitch in decorated["passing"]:
        violations = part1.check_passing_note(chords[i], chords[i + 1], voice, pitch, "C")
        assert not any(v.severity == Severity.ERROR for v in violations), (i, voice, pitch)
    for i, voice, pitch in decorated["auxiliary"]:
        violations = part1.check_auxiliary(chords[i], voice, pitch, "C")
        assert not any(v.severity == Severity.ERROR for v in violations), (i, voice, pitch)
        index = ("bass", "tenor", "alto", "soprano").index(voice)
        assert chords[i].pitches()[index] == chords[i + 1].pitches()[index]  # it returns


def test_modules_load_and_build_exercises(tmp_path):
    module = load_module(MODULE_05)
    assert module.book.pages == "46-52"
    assert [lesson.scene for lesson in module.lessons] == [
        "ThePeriodPlan",
        "TheFlatSideWaits",
        "ProvingTheNewKey",
        "TheHalfCloseInPassing",
        "NoFalseCloseBeforeHome",
        "LightArrivals",
        "ThePassingNoteWaits",
        "ChromaticIsNotTravel",
    ]
    out = build_module(MODULE_05, skip_videos=True, out_root=tmp_path)
    assert len(sorted((out / "exercises").rglob("exercise.yaml"))) == 4

    module = load_module(MODULE_09)
    assert module.book.pages == "84-106"
    assert [lesson.scene for lesson in module.lessons] == [
        "TheFiguredBassSoprano",
        "TheTiedNote",
        "TheGivenAlto",
        "TheGroundBass",
        "OneTestManyDisguises",
    ]
    out = build_module(MODULE_09, skip_videos=True, out_root=tmp_path)
    assert len(sorted((out / "exercises").rglob("exercise.yaml"))) == 7
