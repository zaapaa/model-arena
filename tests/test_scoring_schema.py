"""Structured-output compliance: JSON that parses versus JSON that is correct."""

from __future__ import annotations

from arena.scoring.schema import score_schema
from builders import make_call, make_task

GOLD = {
    "required": {"service": "string", "port": "int", "replicas": "int"},
    "enum": {"replicas": [1, 2, 3, 5]},
}


def test_valid_json_object_passes() -> None:
    task = make_task("x", "schema", GOLD)
    score = score_schema(task, make_call("x", '{"service": "auth", "port": 8080, "replicas": 2}'))
    assert score.passed
    assert score.reason == "JSON object satisfies 3 field(s)"


def test_markdown_fence_is_tolerated() -> None:
    task = make_task("x", "schema", GOLD)
    output = '```json\n{"service": "auth", "port": 8080, "replicas": 1}\n```'
    assert score_schema(task, make_call("x", output)).passed


def test_prose_instead_of_json_fails() -> None:
    task = make_task("x", "schema", GOLD)
    score = score_schema(
        task, make_call("x", "The auth service runs on port 8080 with 2 replicas.")
    )
    assert not score.passed
    assert score.reason == "output is not a JSON object"


def test_missing_field_is_named() -> None:
    task = make_task("x", "schema", GOLD)
    score = score_schema(task, make_call("x", '{"service": "auth", "replicas": 2}'))
    assert not score.passed
    assert score.reason == "missing port"


def test_wrong_type_is_named() -> None:
    task = make_task("x", "schema", GOLD)
    score = score_schema(task, make_call("x", '{"service": "auth", "port": "lots", "replicas": 2}'))
    assert not score.passed
    assert "port is str, expected int" in score.reason


def test_bool_is_not_an_integer() -> None:
    task = make_task("x", "schema", GOLD)
    score = score_schema(task, make_call("x", '{"service": "auth", "port": true, "replicas": 2}'))
    assert not score.passed
    assert "port is bool" in score.reason


def test_enum_violation_is_named() -> None:
    task = make_task("x", "schema", GOLD)
    score = score_schema(task, make_call("x", '{"service": "auth", "port": 8080, "replicas": 9}'))
    assert not score.passed
    assert "replicas=9 not in [1, 2, 3, 5]" in score.reason


def test_gold_contract_missing_fails_the_task() -> None:
    task = make_task("x", "schema", {})
    score = score_schema(task, make_call("x", '{"anything": 1}'))
    assert not score.passed
    assert score.reason == "gold 'required' contract missing"
