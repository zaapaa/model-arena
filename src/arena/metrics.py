"""Aggregation: pass rates, refusal rate, latency percentiles, token and cost totals."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from arena.models import ModelCall, Score


@dataclass(frozen=True)
class Price:
    """USD per 1M tokens for one model."""

    input_per_mtok: float = 0.0
    output_per_mtok: float = 0.0


@dataclass(frozen=True)
class FamilyStats:
    """Per-family breakdown, because a single pass rate hides which skill failed."""

    tasks: int
    passed: int
    pass_rate: float
    refused: int


@dataclass(frozen=True)
class ModelReport:
    """Everything one run of one model produces. Serialisable as-is."""

    model: str
    task_set: str
    tasks: int
    passed: int
    pass_rate: float
    refusals: int
    refusal_rate: float
    latency_ms_p50: float
    latency_ms_p95: float
    input_tokens: int
    output_tokens: int
    cost_usd: float
    by_family: dict[str, FamilyStats]
    failures: list[dict[str, str]]


def percentile(values: Sequence[float], pct: float) -> float:
    """Nearest-rank percentile. Returns 0.0 for an empty sequence."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = min(len(ordered), max(1, math.ceil(pct * len(ordered))))
    return ordered[rank - 1]


def build_report(
    model: str,
    task_set: str,
    scores: Sequence[Score],
    calls: Sequence[ModelCall],
    price: Price,
) -> ModelReport:
    """Turn raw scores and calls into the numbers a write-up quotes."""
    total = len(scores)
    passed = sum(1 for score in scores if score.passed)
    refusals = sum(1 for score in scores if score.refused)

    by_family: dict[str, FamilyStats] = {}
    for family in sorted({score.family for score in scores}):
        family_scores = [score for score in scores if score.family == family]
        family_passed = sum(1 for score in family_scores if score.passed)
        by_family[family] = FamilyStats(
            tasks=len(family_scores),
            passed=family_passed,
            pass_rate=_rate(family_passed, len(family_scores)),
            refused=sum(1 for score in family_scores if score.refused),
        )

    input_tokens = sum(call.input_tokens for call in calls)
    output_tokens = sum(call.output_tokens for call in calls)
    latencies = [call.latency_ms for call in calls]
    cost_usd = (input_tokens / 1_000_000 * price.input_per_mtok) + (
        output_tokens / 1_000_000 * price.output_per_mtok
    )

    failures = [
        {"task_id": score.task_id, "family": score.family, "reason": score.reason}
        for score in scores
        if not score.passed
    ]

    return ModelReport(
        model=model,
        task_set=task_set,
        tasks=total,
        passed=passed,
        pass_rate=_rate(passed, total),
        refusals=refusals,
        refusal_rate=_rate(refusals, total),
        latency_ms_p50=round(percentile(latencies, 0.50), 3),
        latency_ms_p95=round(percentile(latencies, 0.95), 3),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=round(cost_usd, 6),
        by_family=by_family,
        failures=failures,
    )


def _rate(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return round(numerator / denominator, 4)
