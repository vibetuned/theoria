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
    env = {**os.environ, "PYGLET_SHADOW_WINDOW": "0"}
    subprocess.run(
        ["manimgl", file, scene, "-w", QUALITY_FLAGS[quality]],
        env=env,
        check=True,
    )


@app.command()
def worksheet(
    exercise_type: str = typer.Argument(help="triad-spelling | chord-connection | saetzchen"),
    key: str = typer.Option("C", help="Major key, e.g. C, G, Bb"),
    items: int = typer.Option(8),
    seed: int = typer.Option(1, help="Same seed -> identical worksheet"),
    out: str = typer.Option("artifacts", help="Artifact tree root"),
) -> None:
    """Generate a MusicXML worksheet + answer key artifact tree."""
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
