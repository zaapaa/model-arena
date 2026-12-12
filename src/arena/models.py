"""Typed records shared by the task set, the scorers, the runner and the report."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

TaskFamily = Literal["exact", "schema", "toolcall", "refusal"]

TASK_FAMILIES: tuple[TaskFamily, ...] = ("exact", "schema", "toolcall", "refusal")


@dataclass(frozen=True)
class Task:
    """One benchmark question plus the answer a scorer can check deterministically."""

    id: str
    family: TaskFamily
    prompt: str
    gold: dict[str, Any]
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class ModelCall:
    """One model attempt at one task, carrying the numbers cost accounting needs."""

    model: str
    task_id: str
    output: str
    latency_ms: float
    input_tokens: int
    output_tokens: int
    tool_name: str | None = None
    tool_args: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Score:
    """Verdict for one task, with a reason short enough to print in a report."""

    task_id: str
    family: TaskFamily
    passed: bool
    refused: bool
    reason: str
