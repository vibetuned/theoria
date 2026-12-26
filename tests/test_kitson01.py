"""elementary-1 module 01 (Kitson ch. I): interval drills, ear-tests, build."""

from music21 import interval as m21_interval
from music21 import pitch as m21_pitch
from music21 import scale as m21_scale

from conftest import sonorities
from theoria.courses import build_module, load_module
from theoria.exercises import GENERATORS
from theoria.paths import COURSES_DIR
from theoria.rules.model import ELEMENTARY_HARMONY_1920

MODULE_01 = COURSES_DIR / "elementary-1" / "modules" / "01-ear-training-intervals"


def _scale(key: str) -> list[str]:
    tonic = key[0].upper() + key[1:]
    return [
        p.nameWithOctave
        for p in m21_scale.MajorScale(tonic).getPitches(f"{tonic}4", f"{tonic}5")
    ]


def test_registry_merges_without_collisions():
    from theoria.exercises.generators import GENERATORS as schoenberg
    from theoria.exercises.kitson import KITSON_GENERATORS as kitson

    assert not set(schoenberg) & set(kitson)
    assert {"interval-spelling", "ear-test"} <= set(GENERATORS)


def test_interval_spelling_deterministic_and_seed_varied():
    a = GENERATORS["interval-spelling"](key="C", items=6, seed=1)
    b = GENERATORS["interval-spelling"](key="C", items=6, seed=1)
    c = GENERATORS["interval-spelling"](key="C", items=6, seed=2)
    assert a.worksheet_musicxml == b.worksheet_musicxml
    assert a.answer_musicxml == b.answer_musicxml
    assert a.params["pairs"] != c.params["pairs"]


def test_interval_spelling_answers_are_the_named_degrees():
    exercise = GENERATORS["interval-spelling"](key="G", items=6, seed=4)
    scale = _scale("G")
    chords = sonorities(exercise.answer_musicxml)
    assert len(chords) == 12  # given + answer per pair
    pairs = exercise.params["pairs"]
    for (low, high), name, lower, upper in zip(
        pairs, exercise.params["intervals"], chords[::2], chords[1::2]
    ):
        assert lower.pitches[0].nameWithOctave == scale[low - 1]
        assert upper.pitches[0].nameWithOctave == scale[high - 1]
        recomputed = m21_interval.Interval(
            m21_pitch.Pitch(scale[low - 1]), m21_pitch.Pitch(scale[high - 1])
        ).niceName.lower()
        assert name == recomputed
    # no drill repeats itself within one worksheet
    assert len({tuple(p) for p in pairs}) == len(pairs)


def test_interval_spelling_worksheet_gives_only_the_lower_note():
    from music21 import converter

    exercise = GENERATORS["interval-spelling"](key="C", items=6, seed=1)
    given = sonorities(exercise.worksheet_musicxml)
    assert len(given) == 6
    assert all(len(chord.pitches) == 1 for chord in given)
    # the interval's quality never leaks into the worksheet labels
    worksheet = converter.parse(exercise.worksheet_musicxml)
    labels = [
        te.content
        for te in worksheet.recurse().getElementsByClass("TextExpression")
    ]
    assert len(labels) == 12
    for word in ("perfect", "major", "minor"):
        assert all(word not in label for label in labels)


def test_ear_test_walks_are_singable_and_land_home():
    exercise = GENERATORS["ear-test"](key="C", items=4, seed=7)
    for walk in exercise.params["walks"]:
        assert walk[0] == 1
        assert walk[-1] in (1, 8)
        assert all(1 <= p <= 8 for p in walk)
        assert all(0 < abs(b - a) <= 4 for a, b in zip(walk, walk[1:]))


def test_ear_test_answer_matches_walk_and_worksheet_hides_it():
    exercise = GENERATORS["ear-test"](key="F", items=2, seed=3)
    scale = _scale("F")
    notes = sonorities(exercise.answer_musicxml)
    degrees = [d for walk in exercise.params["walks"] for d in walk]
    assert [n.pitches[0].nameWithOctave for n in notes] == [
        scale[d - 1] for d in degrees
    ]
    given = sonorities(exercise.worksheet_musicxml)
    assert len(given) == 2  # only the tonic of each phrase
    assert {n.pitches[0].nameWithOctave for n in given} == {scale[0]}


def test_kitson_sources_cite_the_kitson_scan():
    for exercise_type in ("interval-spelling", "ear-test"):
        exercise = GENERATORS[exercise_type](key="C", items=2, seed=1)
        source = exercise.sources[0]
        assert source.work == ELEMENTARY_HARMONY_1920
        assert "elementaryharmon01kits" in source.url
        assert source.pages == "7-11"


def test_module01_loads_and_builds_exercises(tmp_path):
    module = load_module(MODULE_01)
    assert module.course_slug == "elementary-1"
    assert [lesson.scene for lesson in module.lessons] == [
        "TheScaleDegrees",
        "MelodicAndHarmonic",
        "IntervalsFromTheTonic",
        "ConsonantAndDissonant",
        "CompoundIntervals",
        "FromTheSecondDegree",
        "TheOddFourthAndFifth",
        "DegreeEarTest",
    ]
    out = build_module(MODULE_01, skip_videos=True, out_root=tmp_path)
    assert out == tmp_path / "elementary-1" / "01-ear-training-intervals"
    manifests = sorted((out / "exercises").rglob("exercise.yaml"))
    assert len(manifests) == 4  # 2 types x 2 seeds
    for manifest in manifests:
        assert (manifest.parent / "worksheet.musicxml").exists()
        assert (manifest.parent / "answer.musicxml").exists()
