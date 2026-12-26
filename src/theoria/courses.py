"""Course/module manifests and the build orchestration.

A course is a directory under `courses/` with a `course.yaml` listing its
modules. Each module directory holds everything the module is made of:

    courses/harmony-1/modules/03-connecting-chords/
        module.yaml     title, book mapping, lessons (scene per lesson),
                        exercise configs (generator, key, items, seeds)
        content/en/     lesson prose and narration (i18n by directory)
        scenes.py       Manim scenes (checkpoint comments)

`build_module` renders everything into a mirrored output tree, kept out of
git — sources live in `courses/`, outputs in `build/`:

    build/harmony-1/03-connecting-chords/
        exercises/<id>/{exercise.yaml,worksheet.musicxml,answer.musicxml,
                        accepted.json (every legal answer, when not unique)}
        videos/<Scene>.mp4
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import yaml
from pydantic import BaseModel

from theoria.exercises import GENERATORS
from theoria.exercises.accept import accepted_answers
from theoria.paths import REPO_ROOT

BUILD_ROOT = REPO_ROOT / "build"
QUALITY_FLAGS = {"low": "-l", "medium": "-m", "high": "--hd", "uhd": "--uhd"}


class Lesson(BaseModel):
    id: str
    scene: str
    content: str  # path relative to the module dir, e.g. content/en/lesson.md


class ExerciseConfig(BaseModel):
    type: str
    key: str = "C"
    items: int = 8
    seeds: list[int] = [1]
    # generator-specific curriculum knobs (e.g. tonics: [C, G, F]) passed
    # through as keyword arguments — lets a module grade its sheets
    params: dict = {}


class BookRef(BaseModel):
    chapters: list[str] = []
    pages: str = ""


class Module(BaseModel):
    slug: str
    title: str
    book: BookRef = BookRef()
    lessons: list[Lesson] = []
    exercises: list[ExerciseConfig] = []
    course_slug: str = ""  # filled by load_module from the directory layout

    def output_dir(self, out_root: Path | None = None) -> Path:
        return (out_root or BUILD_ROOT) / self.course_slug / self.slug


def load_module(module_dir: Path) -> Module:
    module_dir = Path(module_dir).resolve()
    data = yaml.safe_load((module_dir / "module.yaml").read_text())
    return Module(**data, course_slug=module_dir.parent.parent.name)


def build_module(
    module_dir: Path,
    quality: str = "low",
    skip_videos: bool = False,
    out_root: Path | None = None,
) -> Path:
    """Generate all exercise artifacts and render all lesson scenes."""
    module = load_module(module_dir)
    out = module.output_dir(out_root)

    # exercises are fully regenerated: drop the old tree so artifacts of
    # configs that no longer exist don't linger (they used to ship stale)
    shutil.rmtree(out / "exercises", ignore_errors=True)
    ids: dict[str, str] = {}
    for config in module.exercises:
        generator = GENERATORS[config.type]
        for seed in config.seeds:
            exercise = generator(
                key=config.key, items=config.items, seed=seed, **config.params
            )
            if exercise.id in ids:
                raise ValueError(
                    f"{module.slug}: two configs both produce exercise id "
                    f"{exercise.id!r} — the second would overwrite the first"
                )
            ids[exercise.id] = config.type
            directory = exercise.save(out)
            # every legal answer, not just the model (the app checks
            # against accepted.json when present — theoria.exercises.accept)
            accepted = accepted_answers(exercise)
            if accepted is not None:
                (directory / "accepted.json").write_text(
                    json.dumps(accepted, separators=(",", ":")) + "\n"
                )

    if not skip_videos and module.lessons:
        scenes_file = Path(module_dir).resolve() / "scenes.py"
        env = {**os.environ, "PYGLET_SHADOW_WINDOW": "0"}
        for lesson in module.lessons:
            # run from the repo root so manimgl picks up custom_config.yml (theme)
            subprocess.run(
                [
                    "manimgl",
                    str(scenes_file),
                    lesson.scene,
                    "-w",
                    QUALITY_FLAGS[quality],
                    "--video_dir",
                    str(out / "videos"),
                ],
                env=env,
                cwd=REPO_ROOT,
                check=True,
            )
        # videos of scenes the module no longer has (renamed or split
        # lessons) and partial *_temp renders must not ship
        scenes = {lesson.scene for lesson in module.lessons}
        for video in (out / "videos").iterdir():
            if video.is_file() and (video.suffix != ".mp4" or video.stem not in scenes):
                video.unlink()
    return out
