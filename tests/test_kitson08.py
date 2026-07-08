"""elementary-1 module 08 (Kitson ch. VIII): unaccented passing notes."""

import importlib.util

from conftest import sonorities
from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson import _passing_tone
from theoria.paths import COURSES_DIR
from theoria.rules import Severity
from theoria.rules.kitson import check_passing_note, check_progression

MODULE_08 = COURSES_DIR / "elementary-1" / "modules" / "08-passing-notes"


def _chord(entry):
    label, (bass, tenor, alto, soprano) = entry
    return FourPartChord(soprano, alto, tenor, bass, roman=label)


def test_passing_tone_is_the_diatonic_middle():
    assert _passing_tone("C4", "E4", "C") == "D4"
    assert _passing_tone("E4", "C4", "C") == "D4"
    assert _passing_tone("G4", "B4", "C") == "A4"
    assert _passing_tone("B4", "D5", "G") == "C5"


def test_passing_note_step_rule():
    first = FourPartChord("G4", "E4", "C4", "C3", roman="I")
    second = FourPartChord("B4", "D4", "G3", "G2", roman="V")
    # the true filler passes
    clean = check_passing_note(first, second, "soprano", "A4", "C")
    assert not [v for v in clean if v.severity == Severity.ERROR]
    # a leaping "passing note" is flagged
    bad = check_passing_note(first, second, "soprano", "E4", "C")
    assert any(v.rule_id == "KIT-PASS-STEP" for v in bad)


def test_passing_note_fifths_are_caught():
    # legal as block chords ...
    first = FourPartChord("E5", "G4", "C4", "C3", roman="I")
    second = FourPartChord("C5", "F4", "A3", "F3", roman="IV")
    blocks = Progression(key="C", chords=(first, second))
    assert not [
        v for v in check_progression(blocks) if v.severity == Severity.ERROR
    ]
    # ... but the passing D5 sounds a fifth over the held alto G4, then the
    # arrival C5 a fifth over the alto's F4
    violations = check_passing_note(first, second, "soprano", "D5", "C")
    assert any(v.rule_id == "KIT-PASS-5" for v in violations)


def test_passing_rewrite_shapes():
    exercise = GENERATORS["passing-rewrite"](key="C", items=4, seed=1)
    given = sonorities(exercise.worksheet_musicxml)
    answers = sonorities(exercise.answer_musicxml)
    assert len(given) == 8  # two plain chords per item
    assert len(answers) == 12  # chord, passing sonority, chord per item
    for i in range(4):
        first, during, arrival = answers[3 * i : 3 * i + 3]
        assert len(first.pitches) == 4
        assert len(during.pitches) == 4  # passing tone over three held tones
        assert len(arrival.pitches) == 4
        # the held tones survive into the passing sonority
        held = {p.nameWithOctave for p in first.pitches[:-1]}
        assert held <= {p.nameWithOctave for p in during.pitches}
    a = GENERATORS["passing-rewrite"](key="C", items=4, seed=1)
    assert a.answer_musicxml == exercise.answer_musicxml


def test_passing_inner_voices_worksheet_gives_the_line_and_bass():
    exercise = GENERATORS["passing-inner-voices"](key="C", items=4, seed=1)
    given = sonorities(exercise.worksheet_musicxml)
    assert len(given) == 12  # (soprano+bass, passing+bass, block S+B) per item
    for i in range(4):
        first, during, arrival = given[3 * i : 3 * i + 3]
        assert len(first.pitches) == 2
        assert len(during.pitches) == 2
        assert len(arrival.pitches) == 2


def test_scene_constants():
    spec = importlib.util.spec_from_file_location(
        "kitson08_scenes", MODULE_08 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    for pair in (scenes.DEMO, scenes.TRAP, scenes.FIX):
        progression = Progression(
            key="C", chords=tuple(_chord(entry) for entry in pair)
        )
        errors = [
            v
            for v in check_progression(progression)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (pair[0][0], errors)

    # the demo passing note is legal; the trap's is the §7 fifths case
    demo = [_chord(e) for e in scenes.DEMO]
    assert not [
        v
        for v in check_passing_note(demo[0], demo[1], "soprano", scenes.DEMO_PASSING, "C")
        if v.severity == Severity.ERROR
    ]
    trap = [_chord(e) for e in scenes.TRAP]
    assert any(
        v.rule_id == "KIT-PASS-5"
        for v in check_passing_note(trap[0], trap[1], "soprano", scenes.TRAP_PASSING, "C")
    )
    fix = [_chord(e) for e in scenes.FIX]
    assert not [
        v
        for v in check_passing_note(fix[0], fix[1], "soprano", scenes.TRAP_PASSING, "C")
        if v.severity == Severity.ERROR
    ]


def test_module08_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_08)
    assert [lesson.scene for lesson in module.lessons] == [
        "ThePassingNote",
        "ThePassingTrap",
    ]
    out = build_module(MODULE_08, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 5  # 2 + 1 + 2 seeds
