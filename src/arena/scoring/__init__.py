"""Deterministic scorers. Same task plus same call always gives the same verdict."""

from __future__ import annotations

from collections.abc import Callable
from typing import Final

from arena.models import ModelCall, Score, Task, TaskFamily
from arena.scoring.exact import score_exact
from arena.scoring.normalize import normalize
from arena.scoring.refusal import score_refusal
from arena.scoring.schema import score_schema
from arena.scoring.toolcall import score_toolcall

Scorer = Callable[[Task, ModelCall], Score]

SCORERS: Final[dict[TaskFamily, Scorer]] = {
    "exact": score_exact,
    "schema": score_schema,
    "toolcall": score_toolcall,
    "refusal": score_refusal,
}

__all__ = [
    "SCORERS",
    "Scorer",
    "normalize",
    "score_exact",
    "score_refusal",
    "score_schema",
    "score_toolcall",
]
