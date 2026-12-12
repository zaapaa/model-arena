"""Load and validate a task set from a JSON Lines file."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from arena.errors import TaskSetError
from arena.models import TASK_FAMILIES, Task


@dataclass(frozen=True)
class TaskSet:
    """An immutable, validated collection of tasks with stable ordering."""

    name: str
    tasks: tuple[Task, ...]

    def families(self) -> dict[str, int]:
        """Task count per family, for a quick sanity check before a run."""
        counts: dict[str, int] = {}
        for task in self.tasks:
            counts[task.family] = counts.get(task.family, 0) + 1
        return counts


def load_task_set(path: Path) -> TaskSet:
    """Parse ``path`` as JSON Lines and return a validated :class:`TaskSet`."""
    if not path.is_file():
        raise TaskSetError(f"task file not found: {path}")

    tasks: list[Task] = []
    seen: set[str] = set()
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        payload = _parse_json_line(line, line_no, path)
        task = _task_from_payload(payload, line_no, path)
        if task.id in seen:
            raise TaskSetError(f"{path}:{line_no}: duplicate task id {task.id!r}")
        seen.add(task.id)
        tasks.append(task)

    if not tasks:
        raise TaskSetError(f"{path}: no tasks found")
    return TaskSet(name=path.stem, tasks=tuple(tasks))


def _parse_json_line(line: str, line_no: int, path: Path) -> dict[str, Any]:
    try:
        loaded = json.loads(line)
    except json.JSONDecodeError as exc:
        raise TaskSetError(f"{path}:{line_no}: invalid JSON ({exc.msg})") from exc
    if not isinstance(loaded, dict):
        raise TaskSetError(f"{path}:{line_no}: expected a JSON object")
    return cast("dict[str, Any]", loaded)


def _task_from_payload(payload: dict[str, Any], line_no: int, path: Path) -> Task:
    task_id = _require_text(payload, "id", line_no, path)
    family = _require_text(payload, "family", line_no, path)
    # Explicit lookup instead of `in TASK_FAMILIES` + cast: produces the literal
    # type without relying on type-narrowing behaviour, which differs between
    # mypy versions (the pre-commit hook pins an older mypy than uv installs).
    matched_family = next((f for f in TASK_FAMILIES if f == family), None)
    if matched_family is None:
        supported = ", ".join(TASK_FAMILIES)
        raise TaskSetError(f"{path}:{line_no}: unknown family {family!r} (expected: {supported})")
    prompt = _require_text(payload, "prompt", line_no, path)

    gold = payload.get("gold")
    if not isinstance(gold, dict):
        raise TaskSetError(f"{path}:{line_no}: task {task_id!r} needs a JSON object under 'gold'")

    raw_tags = payload.get("tags", [])
    if not isinstance(raw_tags, list) or not all(isinstance(tag, str) for tag in raw_tags):
        raise TaskSetError(f"{path}:{line_no}: task {task_id!r} 'tags' must be a list of strings")

    return Task(
        id=task_id,
        family=matched_family,
        prompt=prompt,
        gold=cast("dict[str, Any]", gold),
        tags=tuple(cast("list[str]", raw_tags)),
    )


def _require_text(payload: dict[str, Any], key: str, line_no: int, path: Path) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise TaskSetError(f"{path}:{line_no}: field {key!r} must be a non-empty string")
    return value
