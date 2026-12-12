"""CLI behaviour: exit codes, JSON on stdout, human summary on stderr."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from arena.cli import main


def test_bare_invocation_prints_help_and_exits_2(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "argv", ["arena"])
    assert main(None) == 2
    assert "usage:" in capsys.readouterr().out


def test_tasks_command_prints_the_shape_of_a_task_set(
    tasks_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["tasks", "--tasks", str(tasks_path)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "tasks: 9 tasks"
    assert any(line.split() == ["exact", "3"] for line in lines)
    assert any(line.split() == ["toolcall", "2"] for line in lines)


def test_run_prints_a_json_report(
    tasks_path: Path, replay_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(
        ["run", "--tasks", str(tasks_path), "--replay", str(replay_path), "--model", "replay-model"]
    )
    assert code == 0
    captured = capsys.readouterr()
    report = json.loads(captured.out)
    assert report["model"] == "replay-model"
    assert report["task_set"] == "tasks"
    assert report["tasks"] == 9
    assert report["passed"] == 6
    assert report["failures"][0]["task_id"] == "t-005"
    assert captured.err.startswith("replay-model: 6/9 passed")


def test_run_can_write_the_report_to_a_file(
    tmp_path: Path, tasks_path: Path, replay_path: Path
) -> None:
    out_file = tmp_path / "reports" / "run.json"
    code = main(
        [
            "run",
            "--tasks",
            str(tasks_path),
            "--replay",
            str(replay_path),
            "--model",
            "replay-model",
            "--out",
            str(out_file),
        ]
    )
    assert code == 0
    report = json.loads(out_file.read_text(encoding="utf-8"))
    assert report["passed"] == 6
    assert report["by_family"]["schema"]["passed"] == 1


def test_fail_under_turns_a_bad_score_into_a_failing_exit_code(
    tasks_path: Path, replay_path: Path
) -> None:
    args = [
        "run",
        "--tasks",
        str(tasks_path),
        "--replay",
        str(replay_path),
        "--model",
        "replay-model",
    ]
    assert main([*args, "--fail-under", "0.9"]) == 1
    assert main([*args, "--fail-under", "0.5"]) == 0


def test_cost_uses_the_price_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
    tasks_path: Path,
    replay_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("ARENA_PRICE_TEST_MODEL_IN", "1.0")
    monkeypatch.setenv("ARENA_PRICE_TEST_MODEL_OUT", "2.0")
    assert (
        main(
            [
                "run",
                "--tasks",
                str(tasks_path),
                "--replay",
                str(replay_path),
                "--model",
                "test-model",
            ]
        )
        == 0
    )
    report = json.loads(capsys.readouterr().out)
    # 900 input tokens at 1.0/M plus 450 output tokens at 2.0/M.
    assert report["cost_usd"] == 0.0018


def test_missing_task_file_exits_2(tmp_path: Path) -> None:
    assert main(["tasks", "--tasks", str(tmp_path / "nope.jsonl")]) == 2


def test_bad_configuration_exits_2_with_a_message(
    monkeypatch: pytest.MonkeyPatch,
    tasks_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("ARENA_LOG_LEVEL", "LOUD")
    assert main(["tasks", "--tasks", str(tasks_path)]) == 2
    assert "config error" in capsys.readouterr().err


def test_unknown_command_is_rejected_by_argparse(tasks_path: Path) -> None:
    with pytest.raises(SystemExit):
        main(["nope", "--tasks", str(tasks_path)])
