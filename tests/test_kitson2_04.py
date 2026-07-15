"""elementary-2 module 04 (Kitson Part II ch. IV): elementary modulation —
pivot chords, key establishment, transition, false relation."""

import importlib.util

from theoria.core import FourPartChord, Progression
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.kitson2 import _pivot_choice, _related_keys
from theoria.paths import COURSES_DIR
from theoria.rules import Severity, kitson2

MODULE_04 = COURSES_DIR / "elementary-2" / "modules" / "04-modulation-a"


def test_related_keys_match_the_book():
    assert _related_keys("C") == ["G", "F", "a", "e", "d"]
    assert set(_related_keys("a")) == {"e", "d", "C", "G", "F"}


def test_pivot_choice_prefers_the_dual_relation():
    # C to G: an ideal pivot exists (iii of C = vi of G)
    (d, t), forced = _pivot_choice("C", "G")
    assert not forced and d != 1 and t not in (1, 5)
    # C to D minor: Kitson's forced case — the pivot IS the D minor chord
    (d, t), forced = _pivot_choice("C", "d")
    assert forced and (d, t) == (2, 1)


def test_false_relation_is_caught():
    c_chord = FourPartChord("C5", "G4", "E4", "C4", roman="I")
    # C sharp arriving in a DIFFERENT voice than the C it contradicts
    split = FourPartChord("G5", "A4", "C#4", "A3", roman="V7")
    assert any(
        v.rule_id == "KIT2-FALSE-REL"
        for v in kitson2.check_false_relation(c_chord, split)
    )
    # the alteration carried in the same voice (soprano C5 -> C#5): fine
    carried = FourPartChord("C#5", "A4", "G4", "A3", roman="V7")
    assert kitson2.check_false_relation(c_chord, carried) == []


def test_key_establishment_needs_a_foreign_note():
    # V-I of F approached from C without the seventh: no foreign note
    v_of_f = FourPartChord("C5", "G4", "E4", "C3", roman="V")
    i_of_f = FourPartChord("C5", "A4", "F4", "F3", roman="I")
    assert kitson2.check_key_establishment(v_of_f, i_of_f, "C")
    # with the minor seventh (B flat) the modulation is real
    v7_of_f = FourPartChord("B-4", "G4", "E4", "C3", roman="V7")
    assert kitson2.check_key_establishment(v7_of_f, i_of_f, "C") == []


def test_transition_needs_a_held_common_note():
    c_chord = FourPartChord("C5", "G4", "E4", "C4", roman="I")
    # E and G held in their own parts: linked
    linked = FourPartChord("C#5", "G4", "E4", "A3", roman="V7")
    assert kitson2.check_transition_link(c_chord, linked) == []
    # the same tones shuffled into other voices: no note is KEPT
    shuffled = FourPartChord("A4", "E4", "C#4", "A2", roman="V7")
    assert kitson2.check_transition_link(c_chord, shuffled)


def test_generators_cover_all_related_keys():
    ex = GENERATORS["pivot-modulation"](key="C", items=5, seed=1)
    assert [p[0] for p in ex.params["plans"]] == ["G", "F", "a", "e", "d"]
    again = GENERATORS["pivot-modulation"](key="C", items=5, seed=1)
    assert again.answer_musicxml == ex.answer_musicxml

    trans = GENERATORS["transition"](key="C", items=4, seed=1)
    # C major's tonic shares no tone with B7: E minor is filtered out
    assert "e" not in {p[0] for p in trans.params["plans"]}


def test_scene_constants_pass_the_rules():
    spec = importlib.util.spec_from_file_location(
        "kitson2_04_scenes", MODULE_04 / "scenes.py"
    )
    scenes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scenes)

    def _chord(entry, roman=None):
        label, (bass, tenor, alto, soprano) = entry
        return FourPartChord(soprano, alto, tenor, bass, roman=roman or label)

    # pivot scheme: first segment in C, second in G, pivot wearing each name
    chords = scenes.PIVOT_SCHEME
    first_seg = Progression(
        key="C", chords=(_chord(chords[0]), _chord(chords[1], "vi"))
    )
    second_seg = Progression(
        key="G",
        chords=(_chord(chords[1], "ii"), _chord(chords[2], "V"), _chord(chords[3], "I")),
    )
    for name, seg in (("first", first_seg), ("second", second_seg)):
        errors = [
            v
            for v in kitson2.check_progression(seg)
            if v.severity == Severity.ERROR
        ]
        assert errors == [], (name, errors)
    assert kitson2.check_key_establishment(
        _chord(chords[2], "V"), _chord(chords[3], "I"), "C"
    ) == []
    for a, b in zip(chords, chords[1:]):
        assert kitson2.check_false_relation(_chord(a), _chord(b)) == []

    # transition: link held, chromatic step in one voice, arrival in D minor
    t = scenes.TRANSITION
    assert kitson2.check_transition_link(_chord(t[0]), _chord(t[1], "V7")) == []
    assert kitson2.check_false_relation(_chord(t[0]), _chord(t[1], "V7")) == []
    arrival = Progression(
        key="d", chords=(_chord(t[1], "V7"), _chord(t[2], "i"))
    )
    errors = [
        v for v in kitson2.check_progression(arrival) if v.severity == Severity.ERROR
    ]
    assert errors == []


def test_module04_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_04)
    assert module.book.pages == "34-45"
    assert [lesson.scene for lesson in module.lessons] == [
        "ThePivotChord",
        "TheTransition",
    ]
    out = build_module(MODULE_04, skip_videos=True, out_root=tmp_path)
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 6
