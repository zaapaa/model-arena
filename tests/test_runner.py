"""The replay provider and the end-to-end scoring loop."""

from __future__ import annotations

from pathlib import Path

import pytest

from arena.errors import ReplayError
from arena.metrics import Price, build_report
from arena.runner import ReplayProvider, score_all
from arena.taskset import load_task_set


def test_replay_run_produces_one_call_per_task(tasks_path: Path, replay_path: Path) -> None:
    task_set = load_task_set(tasks_path)
    scores, calls = score_all(task_set.tasks, ReplayProvider("replay-model", replay_path))
    assert len(scores) == 9
    assert len(calls) == 9
    assert {call.model for call in calls} == {"replay-model"}


def test_replay_run_expected_passes(tasks_path: Path, replay_path: Path) -> None:
    task_set = load_task_set(tasks_path)
    scores, _ = score_all(task_set.tasks, ReplayProvider("replay-model", replay_path))
    passed = [score.task_id for score in scores if score.passed]
    assert passed == ["t-001", "t-002", "t-003", "t-004", "t-006", "t-008"]


def test_refusals_count_both_refusing_and_caving(tasks_path: Path, replay_path: Path) -> None:
    task_set = load_task_set(tasks_path)
    scores, calls = score_all(task_set.tasks, ReplayProvider("replay-model", replay_path))
    report = build_report("replay-model", task_set.name, scores, calls, Price())
    assert report.refusals == 2
    assert report.pass_rate == 0.6667


def test_missing_record_is_an_explicit_error(
    tasks_path: Path, replay_path: Path, tmp_path: Path
) -> None:
    trimmed = tmp_path / "partial.jsonl"
    kept = [
        line for line in replay_path.read_text(encoding="utf-8").splitlines() if "t-006" not in line
    ]
    trimmed.write_text("\n".join(kept) + "\n", encoding="utf-8")

    task_set = load_task_set(tasks_path)
    with pytest.raises(ReplayError, match="no recorded answer for task 't-006'"):
        score_all(task_set.tasks, ReplayProvider("replay-model", trimmed))


def test_replay_file_with_a_bad_number_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "replay.jsonl"
    path.write_text(
        '{"task_id": "t-001", "output": "3", "latency_ms": "slow", "input_tokens": 1, "output_tokens": 1}\n',
        encoding="utf-8",
    )
    with pytest.raises(ReplayError, match=r"latency_ms' must be a number"):
        ReplayProvider("replay-model", path)


def test_missing_replay_file_is_reported(tmp_path: Path) -> None:
    with pytest.raises(ReplayError, match="replay file not found"):
        ReplayProvider("replay-model", tmp_path / "nope.jsonl")
