"""Beginner courses rudiments-1 (Gardner) and notation-1 (Gehrkens):
file-driven generators and the first modules."""

from music21 import pitch as m21_pitch

from conftest import sonorities
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.exercises.rudiments import GARDNER_BOOK, _book_pitches, _scale_label
from theoria.paths import COURSES_DIR

MODULE_R2 = COURSES_DIR / "rudiments-1" / "modules" / "02-major-scales"
MODULE_N4 = COURSES_DIR / "notation-1" / "modules" / "04-scales-and-keys"


def test_book_assets_are_present():
    assert (GARDNER_BOOK / "scale_of_c.musicxml").exists()
    assert len(list(GARDNER_BOOK.glob("scale_of_*_harmonic.musicxml"))) == 15
    majors = [
        p
        for p in GARDNER_BOOK.glob("scale_of_*.musicxml")
        if not p.stem.endswith("_harmonic")
    ]
    assert len(majors) == 15
    notation_book = COURSES_DIR / "notation-1" / "assets" / "book"
    assert (notation_book / "scales.musicxml").exists()
    assert (notation_book / "minor.musicxml").exists()


def test_scale_labels_read_from_file_names():
    assert _scale_label("scale_of_c") == "C"
    assert _scale_label("scale_of_b_flat") == "Bb"
    assert _scale_label("scale_of_f_sharp") == "F#"
    assert _scale_label("scale_of_e_flat_harmonic") == "Eb"


def test_scale_writing_answers_come_from_the_book():
    ex = GENERATORS["scale-writing"](items=6, seed=1)
    again = GENERATORS["scale-writing"](items=6, seed=1)
    assert again.answer_musicxml == ex.answer_musicxml
    assert len(ex.params["scales"]) == 6
    # the E-flat plate really is the E-flat major scale
    pitches = _book_pitches("scale_of_e_flat")
    assert [m21_pitch.Pitch(p).name for p in pitches[:8]] == [
        "E-", "F", "G", "A-", "B-", "C", "D", "E-",
    ]


def test_interval_and_chord_generators_use_the_plates():
    ex = GENERATORS["interval-naming"](items=6, seed=1)
    assert len(sonorities(ex.worksheet_musicxml)) == 6
    for name, label in ex.params["picks"]:
        assert (GARDNER_BOOK / f"{name}.musicxml").exists()

    chords = GENERATORS["chord-building"](items=5, seed=1)
    answers = sonorities(chords.answer_musicxml)
    assert all(len(chord.pitches) >= 3 for chord in answers)


def test_scale_steps_spells_the_gehrkens_drill():
    ex = GENERATORS["scale-steps"](items=4, seed=1)
    again = GENERATORS["scale-steps"](items=4, seed=1)
    assert again.answer_musicxml == ex.answer_musicxml
    assert len(ex.params["tonics"]) == 4


def test_cadence_naming_uses_the_gehrkens_figures():
    ex = GENERATORS["cadence-naming"](items=4, seed=1)
    again = GENERATORS["cadence-naming"](items=4, seed=1)
    assert again.answer_musicxml == ex.answer_musicxml
    kinds = {label for _, label in ex.params["picks"]}
    assert kinds == {
        "authentic cadence (V to I)",
        "plagal cadence (IV to I)",
        "half-cadence (phrase ends on V)",
        "deceptive cadence (V to vi)",
    }


def test_minor_scale_steps_covers_the_three_forms():
    ex = GENERATORS["minor-scale-steps"](items=2, seed=1)
    again = GENERATORS["minor-scale-steps"](items=2, seed=1)
    assert again.answer_musicxml == ex.answer_musicxml
    assert len(ex.params["tonics"]) == 2
    # every key contributes its three labelled forms
    assert ex.answer_musicxml.count("natural") >= 2
    assert ex.answer_musicxml.count("harmonic") >= 2
    assert ex.answer_musicxml.count("melodic") >= 2


def test_all_modules_of_both_courses_build(tmp_path):
    for course, expected in (("rudiments-1", 6), ("notation-1", 8)):
        modules = sorted((COURSES_DIR / course / "modules").iterdir())
        assert len(modules) == expected, course
        for module_dir in modules:
            module = load_module(module_dir)
            assert module.lessons, module_dir.name
            out = build_module(module_dir, skip_videos=True, out_root=tmp_path)
            for config in module.exercises:
                assert (out / "exercises").exists(), module_dir.name


def test_modules_load_and_build(tmp_path):
    module = load_module(MODULE_R2)
    assert module.course_slug == "rudiments-1"
    assert [lesson.scene for lesson in module.lessons] == [
        "TheMajorScale",
        "TheCircleOfKeys",
    ]
    out = build_module(MODULE_R2, skip_videos=True, out_root=tmp_path)
    assert len(sorted((out / "exercises").rglob("exercise.yaml"))) == 3

    module = load_module(MODULE_N4)
    assert module.course_slug == "notation-1"
    out = build_module(MODULE_N4, skip_videos=True, out_root=tmp_path)
    assert len(sorted((out / "exercises").rglob("exercise.yaml"))) == 4


def test_scene_plates_engrave():
    from theoria.core.examples import example_measures, load_example
    from theoria.notation import engrave

    xml = load_example(GARDNER_BOOK / "scale_of_c.musicxml")
    svg, timemap = engrave.render_svg(xml)
    assert timemap
    notation_book = COURSES_DIR / "notation-1" / "assets" / "book"
    sliced = example_measures(load_example(notation_book / "scales.musicxml"), 1, 2)
    svg, _ = engrave.render_svg(sliced)
    assert svg
