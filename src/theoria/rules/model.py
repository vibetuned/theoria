"""Structured rule-check results, shared by exercise feedback and videos."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel

HARMONIELEHRE_1922 = "Schoenberg, Harmonielehre, 3rd ed. (Universal-Edition, 1922)"
ELEMENTARY_HARMONY_1920 = "Kitson, Elementary Harmony, Part I (Oxford University Press, 1920)"
ELEMENTARY_HARMONY_1920_PART2 = "Kitson, Elementary Harmony, Part II (Oxford University Press, 1920)"
ESSENTIALS_1912 = "Gardner, Essentials of Music Theory, Elementary (Carl Fischer, 1912)"
NOTATION_1914 = "Gehrkens, Music Notation and Terminology (A. S. Barnes, 1914)"


class Citation(BaseModel):
    source: str = HARMONIELEHRE_1922
    pages: str
    note: str | None = None


class Severity(str, Enum):
    # Schoenberg distinguishes what the pupil must avoid outright from what he
    # merely disadvises while learning — keep that distinction.
    ERROR = "error"
    WARNING = "warning"


class Rule(BaseModel):
    rule_id: str
    title: str
    severity: Severity
    citation: Citation


class Violation(BaseModel):
    rule_id: str
    severity: Severity
    message: str
    chord_index: int  # index of the arrival chord (or the chord itself)
    voices: tuple[str, ...] = ()
    citation: Citation
