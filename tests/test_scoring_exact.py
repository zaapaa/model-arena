"""Exact / containment scoring, including the ways it must fail."""

from __future__ import annotations

from arena.scoring.exact import score_exact
from arena.scoring.normalize import normalize
from builders import make_call, make_task


def test_contains_accepts_an_answer_inside_prose() -> None:
    task = make_task("x", "exact", {"answer": "28", "mode": "contains"})
    score = score_exact(task, make_call("x", "The total is 28."))
    assert score.passed
    assert score.reason == "gold answer found in output"


def test_equals_rejects_an_answer_with_essay_attached() -> None:
    task = make_task("x", "exact", {"answer": "3", "mode": "equals"})
    score = score_exact(task, make_call("x", "There are 3 error lines in the export."))
    assert not score.passed
    assert "!=" in score.reason


def test_normalisation_ignores_case_and_punctuation() -> None:
    assert normalize("EU-West-1!!") == "eu west 1"
    task = make_task("x", "exact", {"answer": "EU-WEST-1"})
    assert score_exact(task, make_call("x", "eu-west-1.")).passed


def test_wrong_answer_fails_containment() -> None:
    task = make_task("x", "exact", {"answer": "eu-west-1"})
    score = score_exact(task, make_call("x", "us-east-2, probably."))
    assert not score.passed
    assert score.reason == "gold answer not found in output"


def test_missing_gold_answer_fails_the_task_not_the_run() -> None:
    task = make_task("x", "exact", {})
    score = score_exact(task, make_call("x", "3"))
    assert not score.passed
    assert score.reason == "gold 'answer' missing"


def test_unknown_mode_is_reported() -> None:
    task = make_task("x", "exact", {"answer": "3", "mode": "fuzzy"})
    score = score_exact(task, make_call("x", "3"))
    assert not score.passed
    assert "unknown gold mode" in score.reason
