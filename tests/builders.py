"""Builders that keep test bodies short enough to read as sentences."""

from __future__ import annotations

from typing import Any

from arena.models import ModelCall, Task, TaskFamily


def make_task(
    task_id: str,
    family: TaskFamily,
    gold: dict[str, Any],
    prompt: str = "test prompt",
) -> Task:
    return Task(id=task_id, family=family, prompt=prompt, gold=gold)


def make_call(
    task_id: str,
    output: str,
    tool_name: str | None = None,
    tool_args: dict[str, Any] | None = None,
) -> ModelCall:
    return ModelCall(
        model="test-model",
        task_id=task_id,
        output=output,
        latency_ms=100.0,
        input_tokens=100,
        output_tokens=50,
        tool_name=tool_name,
        tool_args=tool_args or {},
    )
