"""Project CLI: rendering helpers (worksheets and checking arrive with M1)."""

from __future__ import annotations

import os
import subprocess

import typer

app = typer.Typer(no_args_is_help=True, help="theoria — music theory course tools")

QUALITY_FLAGS = {"low": "-l", "medium": "-m", "high": "--hd", "uhd": "--uhd"}


@app.command()
def render(
    file: str,
    scene: str,
    quality: str = typer.Option("low", help="low | medium | high | uhd"),
) -> None:
    """Render a Manim scene to file, headless-safe."""
    from pathlib import Path

    from theoria.paths import REPO_ROOT

    env = {**os.environ, "PYGLET_SHADOW_WINDOW": "0"}
    # run from the repo root so manimgl picks up custom_config.yml (theme)
    subprocess.run(
        ["manimgl", str(Path(file).resolve()), scene, "-w", QUALITY_FLAGS[quality]],
        env=env,
        cwd=REPO_ROOT,
        check=True,
    )


@app.command()
def build(
    module_dir: str = typer.Argument(
        help="Module directory, e.g. courses/harmony-1/modules/03-connecting-chords"
    ),
    quality: str = typer.Option("low", help="low | medium | high | uhd"),
    skip_videos: bool = typer.Option(False, help="Only generate exercises"),
) -> None:
    """Build a module: all exercises + lesson videos into build/<course>/<module>/."""
    from pathlib import Path

    from theoria.courses import build_module

    out = build_module(Path(module_dir), quality=quality, skip_videos=skip_videos)
    typer.echo(out)


@app.command()
def worksheet(
    exercise_type: str = typer.Argument(help="triad-spelling | chord-connection | saetzchen"),
    key: str = typer.Option("C", help="Major key, e.g. C, G, Bb"),
    items: int = typer.Option(8),
    seed: int = typer.Option(1, help="Same seed -> identical worksheet"),
    out: str = typer.Option("build/adhoc", help="Artifact tree root"),
) -> None:
    """Generate one ad-hoc MusicXML worksheet + answer key (module builds
    are the normal path — see `theoria build`)."""
    from pathlib import Path

    from theoria.exercises import GENERATORS

    generator = GENERATORS[exercise_type]
    exercise = generator(key=key, items=items, seed=seed)
    path = exercise.save(Path(out))
    typer.echo(path)


@app.command()
def version() -> None:
    from theoria import __version__

    typer.echo(__version__)
