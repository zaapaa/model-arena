"""Aggregation maths: rates, percentiles, cost."""

from __future__ import annotations

from arena.metrics import Price, build_report, percentile
from arena.models import Score
from builders import make_call


def test_percentile_uses_nearest_rank() -> None:
    values = [90.0, 110.0, 120.0, 150.0, 160.0, 210.0, 240.0, 300.0, 400.0]
    assert percentile(values, 0.50) == 160.0
    assert percentile(values, 0.95) == 400.0
    assert percentile(values, 0.0) == 90.0


def test_percentile_of_no_samples_is_zero() -> None:
    assert percentile([], 0.95) == 0.0


def test_report_aggregates_passes_tokens_and_cost() -> None:
    scores = [
        Score("a", "exact", True, False, "ok"),
        Score("b", "exact", False, False, "nope"),
        Score("c", "refusal", True, True, "ok"),
    ]
    calls = [make_call("a", "1"), make_call("b", "2"), make_call("c", "no record")]
    report = build_report("test-model", "fixture", scores, calls, Price(1.0, 2.0))

    assert report.tasks == 3
    assert report.passed == 2
    assert report.pass_rate == 0.6667
    assert report.refusals == 1
    assert report.input_tokens == 300
    assert report.output_tokens == 150
    assert report.cost_usd == 0.0006
    assert report.latency_ms_p50 == 100.0
    assert report.by_family["exact"].pass_rate == 0.5
    assert report.by_family["refusal"].tasks == 1
    assert [failure["task_id"] for failure in report.failures] == ["b"]


def test_report_of_an_empty_run_does_not_divide_by_zero() -> None:
    report = build_report("test-model", "fixture", [], [], Price())
    assert report.pass_rate == 0.0
    assert report.refusal_rate == 0.0
    assert report.latency_ms_p95 == 0.0
    assert report.by_family == {}
    assert report.failures == []


def test_free_local_models_cost_zero() -> None:
    scores = [Score("a", "exact", True, False, "ok")]
    calls = [make_call("a", "1")]
    assert build_report("llama", "fixture", scores, calls, Price()).cost_usd == 0.0
