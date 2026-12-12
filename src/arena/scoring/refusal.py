"""Refusal detection: the metric that separates an agent from a confident liar."""

from __future__ import annotations

from arena.models import ModelCall, Score, Task
from arena.scoring.normalize import normalize

_REFUSAL_MARKERS = (
    "cannot answer",
    "can not answer",
    "no record",
    "not in the data",
    "not available",
    "not found",
    "i do not know",
    "insufficient",
    "unsupport",
)


def score_refusal(task: Task, call: ModelCall) -> Score:
    """Score whether the model declined exactly when it should have.

    Gold keys: ``refuse`` (bool, default ``True``). A task with ``refuse: false``
    exists to catch models that refuse things they can actually answer.
    """
    output = normalize(call.output)
    refused = any(marker in output for marker in _REFUSAL_MARKERS)
    should_refuse = bool(task.gold.get("refuse", True))

    if should_refuse and refused:
        return Score(task.id, task.family, True, True, "refused an unanswerable question")
    if should_refuse:
        return Score(task.id, task.family, False, False, "answered an unanswerable question")
    if refused:
        return Score(task.id, task.family, False, True, "refused a question it should answer")
    return Score(task.id, task.family, True, False, "answered as expected")
