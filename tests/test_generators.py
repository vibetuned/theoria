"""Generator determinism, answer validity, and the artifact tree."""

import yaml
from music21 import converter

from theoria.exercises import GENERATORS


def test_deterministic_per_seed():
    a = GENERATORS["triad-spelling"](key="C", items=6, seed=42)
    b = GENERATORS["triad-spelling"](key="C", items=6, seed=42)
    c = GENERATORS["triad-spelling"](key="C", items=6, seed=43)
    assert a.worksheet_musicxml == b.worksheet_musicxml
    assert a.params["degrees"] != c.params["degrees"]


def test_triad_spelling_answer_parses():
    exercise = GENERATORS["triad-spelling"](key="G", items=5, seed=7)
    score = converter.parse(exercise.answer_musicxml)
    chords = list(score.recurse().getElementsByClass("Chord"))
    assert len(chords) == 5
    for chord in chords:
        assert chord.isTriad()


def test_chord_connection_worksheet_prompts_only_first_chord():
    exercise = GENERATORS["chord-connection"](key="C", items=5, seed=3)
    worksheet = converter.parse(exercise.worksheet_musicxml)
    chords = list(worksheet.recurse().getElementsByClass("Chord"))
    rests = list(worksheet.recurse().getElementsByClass("Rest"))
    assert len(chords) == 1
    assert len(rests) == 4
    answer = converter.parse(exercise.answer_musicxml)
    assert len(list(answer.recurse().getElementsByClass("Chord"))) == 5


def test_artifact_tree(tmp_path):
    exercise = GENERATORS["chord-connection"](key="C", items=4, seed=11)
    directory = exercise.save(tmp_path)
    assert (directory / "worksheet.musicxml").exists()
    assert (directory / "answer.musicxml").exists()
    metadata = yaml.safe_load((directory / "exercise.yaml").read_text())
    assert metadata["type"] == "chord-connection"
    assert metadata["seed"] == 11
    assert metadata["sources"][0]["pages"] == "43-47"
    assert "archive.org" in metadata["sources"][0]["url"]
    assert "musicxml" not in str(metadata)  # xml stays out of the yaml
