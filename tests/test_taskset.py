"""Task set loading and validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from arena.errors import TaskSetError
from arena.taskset import load_task_set


def test_fixture_task_set_loads(tasks_path: Path) -> None:
    task_set = load_task_set(tasks_path)
    assert len(task_set.tasks) == 9
    assert task_set.name == "tasks"
    assert task_set.tasks[0].id == "t-001"


def test_family_counts(tasks_path: Path) -> None:
    assert load_task_set(tasks_path).families() == {
        "exact": 3,
        "schema": 2,
        "toolcall": 2,
        "refusal": 2,
    }


def test_duplicate_task_id_is_rejected(tmp_path: Path) -> None:
    row = '{"id": "a", "family": "exact", "prompt": "p", "gold": {"answer": "1"}}'
    path = tmp_path / "tasks.jsonl"
    path.write_text(f"{row}\n{row}\n", encoding="utf-8")
    with pytest.raises(TaskSetError, match="duplicate task id"):
        load_task_set(path)


def test_unknown_family_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "tasks.jsonl"
    path.write_text('{"id": "a", "family": "vibes", "prompt": "p", "gold": {}}\n', encoding="utf-8")
    with pytest.raises(TaskSetError, match="unknown family"):
        load_task_set(path)


def test_gold_must_be_an_object(tmp_path: Path) -> None:
    path = tmp_path / "tasks.jsonl"
    path.write_text(
        '{"id": "a", "family": "exact", "prompt": "p", "gold": "yes"}\n', encoding="utf-8"
    )
    with pytest.raises(TaskSetError, match="needs a JSON object"):
        load_task_set(path)


def test_empty_task_file_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "tasks.jsonl"
    path.write_text("\n\n", encoding="utf-8")
    with pytest.raises(TaskSetError, match="no tasks found"):
        load_task_set(path)


def test_missing_task_file_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(TaskSetError, match="task file not found"):
        load_task_set(tmp_path / "nope.jsonl")


def test_invalid_json_reports_the_line_number(tmp_path: Path) -> None:
    path = tmp_path / "tasks.jsonl"
    path.write_text(
        '{"id": "a", "family": "exact", "prompt": "p", "gold": {}}\n{oops}\n', encoding="utf-8"
    )
    with pytest.raises(TaskSetError, match=r"tasks\.jsonl:2: invalid JSON"):
        load_task_set(path)
