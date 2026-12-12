# Changelog

## 0.0.1 - 2026-12-04

First scaffold. No model is called yet; the pipeline is proven against recorded answers.

- Task sets loaded from JSON Lines with validation and line-numbered error messages.
- Four deterministic scorers: exact match, JSON schema compliance, tool-call validation, refusal detection.
- Report aggregation: pass rate per family, refusal rate, p50/p95 latency, token totals, cost.
- `arena tasks` and `arena run` CLI; `--out` writes the report JSON, `--fail-under` gates CI.
- Config from environment variables, prices per model, stdlib logging.
- Gates wired: pytest, mypy --strict, ruff lint + format, pre-commit, GitHub Actions matrix (3.12, 3.13).
