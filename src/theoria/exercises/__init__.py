from theoria.exercises.generators import GENERATORS as _SCHOENBERG_GENERATORS
from theoria.exercises.kitson import KITSON_GENERATORS as _KITSON_GENERATORS
from theoria.exercises.kitson2 import KITSON2_GENERATORS as _KITSON2_GENERATORS
from theoria.exercises.model import Exercise, SourceRef

# One flat registry across courses; type names must stay unique.
GENERATORS = {**_SCHOENBERG_GENERATORS, **_KITSON_GENERATORS, **_KITSON2_GENERATORS}

__all__ = ["Exercise", "SourceRef", "GENERATORS"]
