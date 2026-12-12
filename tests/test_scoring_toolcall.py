"""Tool-call validation."""

from __future__ import annotations

from arena.scoring.toolcall import score_toolcall
from builders import make_call, make_task

GOLD = {"tool": "query_sql", "args": {"table": "sessions", "date": "2024-03-02"}}


def test_correct_tool_and_args_pass() -> None:
    task = make_task("x", "toolcall", GOLD)
    call = make_call(
        "x", "311", tool_name="query_sql", tool_args={"table": "sessions", "date": "2024-03-02"}
    )
    score = score_toolcall(task, call)
    assert score.passed
    assert score.reason == "tool 'query_sql' called correctly"


def test_answering_without_calling_a_tool_fails() -> None:
    task = make_task("x", "toolcall", GOLD)
    score = score_toolcall(task, make_call("x", "about 300"))
    assert not score.passed
    assert score.reason == "model answered without calling a tool"


def test_wrong_tool_is_named() -> None:
    task = make_task("x", "toolcall", GOLD)
    call = make_call("x", "", tool_name="search_docs", tool_args={"q": "sessions"})
    score = score_toolcall(task, call)
    assert not score.passed
    assert score.reason == "called 'search_docs', expected 'query_sql'"


def test_missing_argument_is_named() -> None:
    task = make_task("x", "toolcall", GOLD)
    call = make_call("x", "311", tool_name="query_sql", tool_args={"table": "sessions"})
    score = score_toolcall(task, call)
    assert not score.passed
    assert score.reason == "missing argument date"


def test_wrong_argument_value_is_named() -> None:
    task = make_task("x", "toolcall", GOLD)
    call = make_call(
        "x", "311", tool_name="query_sql", tool_args={"table": "sessions", "date": "2024-03-03"}
    )
    score = score_toolcall(task, call)
    assert not score.passed
    assert "date='2024-03-03', expected '2024-03-02'" in score.reason


def test_extra_arguments_pass_but_are_reported() -> None:
    task = make_task("x", "toolcall", GOLD)
    args = {"table": "sessions", "date": "2024-03-02", "limit": 50}
    score = score_toolcall(task, make_call("x", "311", tool_name="query_sql", tool_args=args))
    assert score.passed
    assert "1 extra argument(s): limit" in score.reason
