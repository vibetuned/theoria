"""Module manifests and the exercise half of the build (videos skipped)."""

from theoria.courses import build_module, load_module
from theoria.paths import COURSES_DIR

MODULE_03 = COURSES_DIR / "harmony-1" / "modules" / "03-connecting-chords"


def test_load_module():
    module = load_module(MODULE_03)
    assert module.slug == "03-connecting-chords"
    assert module.course_slug == "harmony-1"
    assert module.book.pages == "43-53"
    assert [lesson.scene for lesson in module.lessons] == [
        "HarmonicBand",
        "ShortestWay",
        "WhichChordsShare",
        "ThreeQuestions",
        "LittlePhrases",
    ]
    assert {c.type for c in module.exercises} == {"chord-connection", "saetzchen"}


def test_build_exercises(tmp_path):
    out = build_module(MODULE_03, skip_videos=True, out_root=tmp_path)
    assert out == tmp_path / "harmony-1" / "03-connecting-chords"
    exercise_dirs = sorted(p for p in (out / "exercises").rglob("exercise.yaml"))
    # 4 + 2 chord-connection seeds + 3 saetzchen seeds
    assert len(exercise_dirs) == 9
    for manifest in exercise_dirs:
        assert (manifest.parent / "worksheet.musicxml").exists()
        assert (manifest.parent / "answer.musicxml").exists()
