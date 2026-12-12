"""Exact / containment match against a gold answer."""

from __future__ import annotations

from arena.models import ModelCall, Score, Task
from arena.scoring.normalize import normalize


def score_exact(task: Task, call: ModelCall) -> Score:
    """Pass when the gold answer survives normalisation in the model output.

    Gold keys: ``answer`` (required), ``mode`` (``contains`` or ``equals``,
    default ``contains``). ``equals`` is what you use when a numeric answer has
    to be the whole response, with no essay attached.
    """
    answer = task.gold.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        return Score(task.id, task.family, False, False, "gold 'answer' missing")

    mode = task.gold.get("mode", "contains")
    if mode not in ("contains", "equals"):
        return Score(task.id, task.family, False, False, f"unknown gold mode {mode!r}")

    output = normalize(call.output)
    expected = normalize(answer)

    if mode == "equals":
        if output == expected:
            return Score(task.id, task.family, True, False, "output equals gold answer")
        diff = f"output {output!r} != gold {expected!r}"
        return Score(task.id, task.family, False, False, diff)

    if expected in output:
        return Score(task.id, task.family, True, False, "gold answer found in output")
    return Score(task.id, task.family, False, False, "gold answer not found in output")
