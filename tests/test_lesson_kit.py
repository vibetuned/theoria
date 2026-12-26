"""The short-lesson kit: on-screen text lives in content files, and the
engraved-score geometry it relies on is right."""

import re

import pytest
import yaml

from theoria.content import parse_screen_text, screen_text
from theoria.paths import COURSES_DIR

LESSON_COURSES = ("rudiments-1", "notation-1")
MODULES = [
    m
    for course in LESSON_COURSES
    for m in sorted((COURSES_DIR / course / "modules").iterdir())
    if (m / "module.yaml").exists()
]
# keys a scene asks for by literal string: self.t("k"), self.caption("k"),
# self.title("k"), self.remember("k")
_KEY_USE = re.compile(r'self\.(?:t|caption|title|remember)\(\s*"([\w-]+)"')


def test_screen_text_parsing():
    md = """# X

## On screen (video: Demo)

- title: A title
- long: first part
  continued here
- remember: Keep this.

## On screen (video: Other)

- title: Not this one
"""
    text = parse_screen_text(md, "Demo")
    assert text == {"title": "A title", "long": "first part continued here", "remember": "Keep this."}
    with pytest.raises(KeyError):
        parse_screen_text(md, "Missing")


@pytest.mark.parametrize("module_dir", MODULES, ids=lambda m: f"{m.parent.parent.name}/{m.name}")
def test_every_lesson_has_its_on_screen_text(module_dir):
    """Every lesson's content file carries its video's text, with a title
    and a remember card; every literal key the scenes ask for exists."""
    lessons = yaml.safe_load((module_dir / "module.yaml").read_text())["lessons"]
    available = set()
    titles = set()
    for lesson in lessons:
        text = screen_text(module_dir, lesson["scene"], lang="en")
        assert "title" in text and "remember" in text, lesson["scene"]
        available |= set(text)
        heading = (module_dir / lesson["content"]).read_text().splitlines()[0]
        assert heading.startswith("# ")
        titles.add(heading)
    assert len(titles) == len(lessons), "lesson titles must be distinct (they become video titles)"
    used = set(_KEY_USE.findall((module_dir / "scenes.py").read_text()))
    assert used <= available, sorted(used - available)


def test_note_positions_include_verovio_page_margin():
    """Verovio draws inside <g class="page-margin" transform="translate(500,
    500)">; note x fractions must include it (they were ~6% too far left)."""
    from theoria.core.examples import snippet
    from theoria.notation import engrave

    svg, _ = engrave.render_svg(snippet("4/4 c'4 d' e' f'"))
    svg = engrave.preprocess(svg)
    fractions = sorted(engrave.note_x_fractions(svg).values())
    width = float(re.search(r'viewBox="0 0 (\d+)', svg).group(1))
    assert fractions[0] > 500 / width  # past the page margin, not inside it
    assert fractions == sorted(fractions) and fractions[-1] < 1.0


# ---------------------------------------------------------------------------
# Pure helpers of the lesson kit (no manim): spelling, tokens, MusicXML
# decoration, velocity audio, snippet geometry


def _pitch_names(xml: str) -> list[str]:
    from theoria.core.examples import example_pitches

    return example_pitches(xml)


@pytest.mark.parametrize("key", sorted(__import__("theoria.core.spelling", fromlist=["SIGNATURES"]).SIGNATURES))
def test_scale_of_spells_every_key_like_music21(key):
    """All thirty keys, and the minor keys' harmonic and melodic forms,
    spelled from the signature without music21 — checked against it."""
    from music21 import key as m21_key
    from music21 import scale as m21_scale

    from theoria.core.spelling import scale_of, signature_letters

    tonic = key[0].upper() + key[1:]
    mode = "minor" if key[0].islower() else "major"
    music21_key = m21_key.Key(tonic, mode)
    letters, sign = signature_letters(key)
    assert len(letters) == abs(music21_key.sharps)
    assert all(p.name == f"{letter}{sign}" for p, letter in zip(music21_key.alteredPitches, letters))

    def names(pitches):
        return [p.nameWithOctave for p in pitches]

    tonic4 = f"{tonic}4"
    if mode == "major":
        assert scale_of(key) == names(m21_scale.MajorScale(tonic).getPitches(tonic4, f"{tonic}5"))
    else:
        assert scale_of(key) == names(m21_scale.MinorScale(tonic).getPitches(tonic4, f"{tonic}5"))
        assert scale_of(key, "harmonic") == names(m21_scale.HarmonicMinorScale(tonic).getPitches(tonic4, f"{tonic}5"))
        from music21.scale.intervalNetwork import Direction

        melodic = m21_scale.MelodicMinorScale(tonic).getPitches(tonic4, f"{tonic}5", direction=Direction.ASCENDING)
        assert scale_of(key, "melodic") == names(melodic)


def test_midi_numbers_and_pitch_labels():
    from music21 import pitch as m21_pitch

    from theoria.core.spelling import midi_number, pitch_label, raised

    for name in ("C4", "F#4", "B-3", "F##4", "B--4", "Bn4", "C-5", "E#4", "A0", "C8"):
        assert midi_number(name) == m21_pitch.Pitch(name).midi, name
    assert pitch_label("B-4") == "B♭" and pitch_label("F##4") == "F♯♯" and pitch_label("Bn4") == "B♮"
    assert pitch_label("B-4", {"B": "H"}) == "H♭"
    assert pitch_label("D4", ["Do", "Re", "Mi", "Fa", "Sol", "La", "Si"]) == "Re"
    assert [raised(p) for p in ("G4", "B-4", "F#4", "B--4")] == ["G#4", "B4", "F##4", "B-4"]


def test_token_spec_matches_what_music21_reads():
    """Tokens round-trip through tinyNotation — including an accidental
    above octave 4 (the octave mark must come first: c'#, not c#')."""
    from theoria.core.examples import snippet, token_beats, token_spec

    tokens = ["G4:2~", "G4:4", "r:4", "C#5:8.", "B-3:16", "E-5:4", "C3:2"]
    spec = token_spec("4/4", tokens)
    assert spec == "4/4 g2~ g4 r4 c'#8. B-16 e'-4 C2"
    pitches = _pitch_names(snippet(spec))
    assert pitches == ["G4", "G4", "C#5", "B-3", "E-5", "C3"]
    assert [token_beats(d) for d in ("1", "2.", "4", "8..", "16", "32")] == [4.0, 3.0, 1.0, 0.875, 0.25, 0.125]


def test_token_events_merge_ties_and_take_per_note_dynamics():
    from theoria.core.examples import token_events

    events, cues, end = token_events(
        ["E4:4", "G4:2~", "G4:2", "r:4", "C5:4"], spb=0.5, velocity=60, length=0.9,
        per={0: {"velocity": 110}, 3: {"length": 0.2}},
    )
    assert end == pytest.approx(3.5)
    # the tie is ONE sound of 4 beats, lighting both tied notes; the rest
    # only moves the clock
    assert events == [
        (0.0, ("E4",), pytest.approx(0.45), 110),
        (0.5, ("G4",), pytest.approx(1.8), 60),
        (3.0, ("C5",), pytest.approx(0.1), 60),
    ]
    assert cues == [(0.0, [0]), (0.5, [1, 2]), (3.0, [3])]


def test_decorate_writes_marks_slurs_and_graces():
    from lxml import etree

    from theoria.core.examples import decorate, snippet, token_spec

    xml = snippet(token_spec("2/4", ["C5:8", "D5:8", "E5:4", "r:4", "G4:4"]))
    out = decorate(
        xml,
        marks={0: ["staccato", "accent"], 1: ["strong-accent"], 2: ["trill-mark", "wavy", "fermata"]},
        slurs=[(0, 2)],
        graces=[(3, "A4", True)],
    )
    root = etree.fromstring(out.encode())
    notes = [n for n in root.iter("note") if n.find("rest") is None]
    assert len(notes) == 5  # four notes + the inserted grace
    assert [a.tag for a in notes[0].find("notations/articulations")] == ["staccato", "accent"]
    assert notes[1].find("notations/articulations/strong-accent").get("type") == "up"
    ornaments = notes[2].find("notations/ornaments")
    assert ornaments.find("trill-mark") is not None
    assert [w.get("type") for w in ornaments.findall("wavy-line")] == ["start", "stop"]
    assert notes[2].find("notations/fermata").get("type") == "upright"
    assert [(s.get("type"), s.get("number")) for s in notes[0].findall("notations/slur")] == [("start", "1")]
    assert [(s.get("type"), s.get("number")) for s in notes[2].findall("notations/slur")] == [("stop", "1")]
    grace, principal = notes[3], notes[4]
    assert grace.find("grace").get("slash") == "yes" and grace.find("duration") is None
    assert grace.find("pitch/step").text == "A" and grace.find("type").text == "eighth"
    assert grace.find("notations/slur").get("type") == "start"
    assert principal.find("notations/slur").get("type") == "stop"
    # still valid for both engines
    assert _pitch_names(out)[:3] == ["C5", "D5", "E5"]


def test_musicxml_touch_ups():
    from theoria.core.examples import rebeam, set_accidentals, set_time_symbol, snippet

    xml = snippet("4/4 c'#4 d' c'# c'")
    shown = set_accidentals(xml, ["sharp", None, "hidden:sharp", "natural"])
    assert shown.count("<accidental>sharp</accidental>") == 1
    assert shown.count('<accidental print-object="no">sharp</accidental>') == 1
    assert shown.count("<accidental>natural</accidental>") == 1
    assert _pitch_names(shown) == ["C#5", "D5", "C#5", "C5"]  # <alter> untouched

    assert '<time symbol="cut">' in set_time_symbol(snippet("2/2 c'2 c'"), "cut")

    beamed = rebeam(snippet("4/4 e8 g d' f g' e' a f'"), [(4, "up"), (4, "down")])
    assert beamed.count('<beam number="1">begin</beam>') == 2
    assert beamed.count('<beam number="1">continue</beam>') == 4
    assert beamed.count("<stem>up</stem>") == 4 and beamed.count("<stem>down</stem>") == 4


def test_velocity_events_become_midi_with_velocities_and_clicks():
    import mido

    from theoria.audio import CLICK, events_to_midi

    midi = events_to_midi(
        [(0.0, ("C4", "E4"), 0.5, 100), (1.0, (CLICK,), 0.1, 40), (2.0, ("G4",), 1.0)], qpm=120
    )
    assert midi.ticks_per_beat == 960
    now, ons = 0, []
    for message in midi.tracks[0]:
        now += message.time
        if message.type == "note_on":
            ons.append((now, message.channel, message.note, message.velocity))
    # quarters at 120 qpm -> seconds; one beat = one second = 960 ticks
    assert ons == [(0, 0, 60, 100), (0, 0, 64, 100), (480, 9, 76, 40), (960, 0, 67, 80)]
    tempo = next(m for m in midi.tracks[0] if m.type == "set_tempo").tempo
    assert mido.tempo2bpm(tempo) == 60


def test_snippet_geometry_reads_staff_measures_and_heads():
    from theoria.core.examples import snippet
    from theoria.notation import engrave

    raw, _ = engrave.render_svg(snippet("4/4 c'4 d' e' f' g'1"))
    geometry = engrave.snippet_geometry(raw)
    assert len(geometry.lines) == 5 and geometry.unit > 0
    assert all(b - a == pytest.approx(geometry.unit, rel=0.02) for a, b in zip(geometry.lines, geometry.lines[1:]))
    assert len(geometry.measures) == 2 and len(geometry.barlines) == 2
    xs = [x for x, _ in geometry.heads.values()]
    assert len(xs) == 5 and xs == sorted(xs)
    ys = [y for _, y in geometry.heads.values()]
    assert ys[:4] == sorted(ys[:4], reverse=True)  # C5 D5 E5 F5 climb (SVG y grows down)
    assert geometry.staff_x[0] < xs[0] < xs[-1] < geometry.staff_x[1]
    assert 10 < geometry.staff_width_ss() < 60
