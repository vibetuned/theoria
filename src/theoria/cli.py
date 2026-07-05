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
def version() -> None:
    from theoria import __version__

    typer.echo(__version__)
