"""Run a task set against a model provider and score every answer.

Step 1 ships only :class:`ReplayProvider`: recorded answers read from disk. That
keeps the whole pipeline deterministic and offline-testable, and it fixes the
provider contract before real clients exist. llama.cpp and OpenAI-compatible
providers land in P0 step 5 behind the same :class:`ModelProvider` protocol.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Protocol

from arena.errors import ReplayError
from arena.models import ModelCall, Score, Task
from arena.scoring import SCORERS

LOGGER = logging.getLogger("arena.runner")


class ModelProvider(Protocol):
    """Anything that can answer one task and report its own cost numbers."""

    name: str

    def generate(self, task: Task) -> ModelCall: ...


class ReplayProvider:
    """Deterministic provider: replays recorded answers from a JSON Lines file."""

    def __init__(self, name: str, replay_path: Path) -> None:
        self.name = name
        self._records = _load_replay(replay_path)

    def generate(self, task: Task) -> ModelCall:
        record = self._records.get(task.id)
        if record is None:
            raise ReplayError(f"no recorded answer for task {task.id!r} in {self.name} replay")
        return ModelCall(
            model=self.name,
            task_id=task.id,
            output=str(record["output"]),
            latency_ms=float(record["latency_ms"]),
            input_tokens=int(record["input_tokens"]),
            output_tokens=int(record["output_tokens"]),
            tool_name=record.get("tool_name"),
            tool_args=dict(record.get("tool_args", {})),
        )


def score_all(
    tasks: Sequence[Task],
    provider: ModelProvider,
) -> tuple[list[Score], list[ModelCall]]:
    """Score every task with this provider's answer for it."""
    scores: list[Score] = []
    calls: list[ModelCall] = []
    for task in tasks:
        call = provider.generate(task)
        calls.append(call)
        score = SCORERS[task.family](task, call)
        verdict = "pass" if score.passed else "FAIL"
        LOGGER.debug("%s %s %s (%s)", task.id, provider.name, verdict, score.reason)
        scores.append(score)
    return scores, calls


def _load_replay(path: Path) -> dict[str, dict[str, Any]]:
    if not path.is_file():
        raise ReplayError(f"replay file not found: {path}")
    records: dict[str, dict[str, Any]] = {}
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ReplayError(f"{path}:{line_no}: invalid JSON ({exc.msg})") from exc
        if not isinstance(payload, dict):
            raise ReplayError(f"{path}:{line_no}: expected a JSON object")
        task_id = payload.get("task_id")
        if not isinstance(task_id, str) or not task_id:
            raise ReplayError(f"{path}:{line_no}: 'task_id' must be a non-empty string")
        if task_id in records:
            raise ReplayError(f"{path}:{line_no}: duplicate task_id {task_id!r}")
        _validate_numbers(payload, task_id, path, line_no)
        records[task_id] = payload
    if not records:
        raise ReplayError(f"{path}: no recorded answers")
    return records


def _validate_numbers(payload: dict[str, Any], task_id: str, path: Path, line_no: int) -> None:
    for key in ("output", "latency_ms", "input_tokens", "output_tokens"):
        if key not in payload:
            raise ReplayError(f"{path}:{line_no}: task {task_id!r} is missing '{key}'")
    if not isinstance(payload["output"], str):
        raise ReplayError(f"{path}:{line_no}: task {task_id!r} 'output' must be a string")
    latency = payload["latency_ms"]
    if isinstance(latency, bool) or not isinstance(latency, int | float):
        raise ReplayError(f"{path}:{line_no}: task {task_id!r} 'latency_ms' must be a number")
    for key in ("input_tokens", "output_tokens"):
        if isinstance(payload[key], bool) or not isinstance(payload[key], int):
            raise ReplayError(f"{path}:{line_no}: task {task_id!r} '{key}' must be an integer")
    tool_args = payload.get("tool_args", {})
    if not isinstance(tool_args, dict):
        raise ReplayError(f"{path}:{line_no}: task {task_id!r} 'tool_args' must be a JSON object")
