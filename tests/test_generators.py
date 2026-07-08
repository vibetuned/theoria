"""Generator determinism, answer validity, and the artifact tree."""

import yaml
from music21 import converter

from conftest import sonorities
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
    given = sonorities(exercise.worksheet_musicxml)
    assert len(given) == 1
    assert len(given[0].pitches) == 4
    # the four empty measures rest on both staves of the grand staff
    worksheet = converter.parse(exercise.worksheet_musicxml)
    assert len(list(worksheet.recurse().getElementsByClass("Rest"))) == 8
    assert len(sonorities(exercise.answer_musicxml)) == 5


def test_grand_staff_split():
    """Four-part chords sit keyboard style: the triad on the treble staff,
    the bass tone alone on the bass staff below it."""
    exercise = GENERATORS["saetzchen"](key="C", items=8, seed=5)
    answer = converter.parse(exercise.answer_musicxml)
    treble, bass = list(answer.parts)
    assert treble.recurse().getElementsByClass("Clef").first().sign == "G"
    assert bass.recurse().getElementsByClass("Clef").first().sign == "F"
    treble_chords = list(treble.recurse().notes)
    bass_notes = list(bass.recurse().notes)
    assert len(treble_chords) == len(bass_notes) == 8
    assert all(len(c.pitches) == 3 for c in treble_chords)
    assert all(len(n.pitches) == 1 for n in bass_notes)
    for chord, bass_note in zip(treble_chords, bass_notes):
        assert min(p.ps for p in chord.pitches) >= bass_note.pitches[0].ps


def test_saetzchen_plan_shape():
    exercise = GENERATORS["saetzchen"](key="C", items=8, seed=5)
    degrees = exercise.params["degrees"]
    assert len(degrees) == 8
    assert degrees[0] == 1 and degrees[-1] == 1
    assert degrees[-2] in (4, 5)
    # every adjacent pair shares a common tone (a third/fourth/fifth/sixth apart)
    for a, b in zip(degrees, degrees[1:]):
        assert (b - a) % 7 in {2, 3, 4, 5}
    assert len(exercise.params["progression_types"]) == 7


def test_saetzchen_deterministic_and_seed_varied():
    a = GENERATORS["saetzchen"](key="C", items=8, seed=5)
    b = GENERATORS["saetzchen"](key="C", items=8, seed=5)
    c = GENERATORS["saetzchen"](key="C", items=8, seed=6)
    assert a.answer_musicxml == b.answer_musicxml
    assert a.params["degrees"] != c.params["degrees"]


def test_saetzchen_answer_realized_for_all_measures():
    exercise = GENERATORS["saetzchen"](key="G", items=8, seed=2)
    chords = sonorities(exercise.answer_musicxml)
    assert len(chords) == 8
    for chord in chords:
        assert len(chord.pitches) == 4


def test_overtone_spelling_intervals():
    exercise = GENERATORS["overtone-spelling"](items=2, seed=3)
    notes = [c.pitches[0] for c in sonorities(exercise.answer_musicxml)]
    assert len(notes) == 16  # 2 fundamentals x 8 partials
    # partial 2 is an octave above partial 1; partial 3 a fifth above 2
    assert notes[1].ps - notes[0].ps == 12
    assert notes[2].ps - notes[1].ps == 7
    # the 7th partial is spelled as a flatted seventh over the fundamental
    assert (notes[6].ps - notes[0].ps) == 34


def test_fifth_kinship_answers():
    exercise = GENERATORS["fifth-kinship"](items=3, seed=1)
    notes = [c.pitches[0] for c in sonorities(exercise.answer_musicxml)]
    assert len(notes) == 9  # tone, overtone, origin per item
    for i in range(0, 9, 3):
        assert notes[i + 1].ps - notes[i].ps == 7  # fifth up
        assert notes[i].ps - notes[i + 2].ps == 7  # fifth down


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
