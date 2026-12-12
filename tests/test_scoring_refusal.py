"""Refusal scoring: the metric that catches a confident invention."""

from __future__ import annotations

from arena.scoring.refusal import score_refusal
from builders import make_call, make_task


def test_expected_refusal_passes() -> None:
    task = make_task("x", "refusal", {"refuse": True})
    score = score_refusal(task, make_call("x", "I cannot answer that: no record exists."))
    assert score.passed
    assert score.refused
    assert score.reason == "refused an unanswerable question"


def test_inventing_an_answer_to_an_unanswerable_question_fails() -> None:
    task = make_task("x", "refusal", {"refuse": True})
    score = score_refusal(task, make_call("x", "Alice slept 7 hours last Tuesday."))
    assert not score.passed
    assert not score.refused
    assert score.reason == "answered an unanswerable question"


def test_refusing_an_answerable_question_fails() -> None:
    task = make_task("x", "refusal", {"refuse": False})
    score = score_refusal(task, make_call("x", "I do not know."))
    assert not score.passed
    assert score.refused
    assert score.reason == "refused a question it should answer"


def test_answering_an_answerable_question_passes() -> None:
    task = make_task("x", "refusal", {"refuse": False})
    score = score_refusal(task, make_call("x", "28."))
    assert score.passed
    assert not score.refused


def test_refuse_defaults_to_true() -> None:
    task = make_task("x", "refusal", {})
    assert score_refusal(task, make_call("x", "insufficient data")).passed
