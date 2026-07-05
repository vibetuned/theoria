"""Exercise model and the artifact tree it serializes to.

Every exercise records its sources (book citations) and saves as:

    artifacts/exercises/<type>/<id>/
        exercise.yaml       metadata: type, params, seed, sources
        worksheet.musicxml  the prompt (MusicXML — never PDF)
        answer.musicxml     the answer key
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel

from theoria.rules.model import HARMONIELEHRE_1922

SCAN_URL = "https://archive.org/details/harmonielehre00asch"


class SourceRef(BaseModel):
    work: str = HARMONIELEHRE_1922
    pages: str
    url: str = SCAN_URL
    note: str | None = None


class Exercise(BaseModel):
    id: str
    type: str
    title: str
    instructions: str
    key: str
    seed: int
    params: dict
    sources: list[SourceRef]
    worksheet_musicxml: str
    answer_musicxml: str

    def save(self, root: Path) -> Path:
        directory = Path(root) / "exercises" / self.type / self.id
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "worksheet.musicxml").write_text(self.worksheet_musicxml)
        (directory / "answer.musicxml").write_text(self.answer_musicxml)
        metadata = self.model_dump(exclude={"worksheet_musicxml", "answer_musicxml"})
        (directory / "exercise.yaml").write_text(
            yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True)
        )
        return directory
