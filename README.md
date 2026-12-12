# model-arena

Score language models against a fixed task set and get a number for every axis that
matters when an agent has to be cheap *and* correct: accuracy per skill, refusal
behaviour, latency, tokens, cost.

The point is comparison, not leaderboard. Model A vs model B on the same tasks, the
same prompts, the same day, with the cost of each run reported.

## What exists today

This is version 0.0.1: the harness, not the results. Everything below works offline
and is covered by tests.

| Piece | Status |
| --- | --- |
| Task sets from JSON Lines, validated, line-numbered errors | working |
| Four deterministic scorers | working |
| Report: pass rate per family, refusal rate, p50/p95 latency, tokens, cost | working |
| CLI (`arena tasks`, `arena run`) | working |
| Config from environment, per-model pricing, stdlib logging | working |
| pytest (strict mypy, ruff, pre-commit, CI matrix) | working |
| **Live model calls** | **not yet — that is the next milestone** |

No model is called yet. Answers are replayed from a recorded JSONL file, which keeps
the whole pipeline deterministic and testable before a single provider client exists.
The provider contract is already fixed as a `Protocol`, so llama.cpp and
OpenAI-compatible backends bolt on without touching the scorers.

## Quick start

```powershell
cd model-arena
uv sync
uv run arena tasks --tasks tests/fixtures/tasks.jsonl
uv run arena run --tasks tests/fixtures/tasks.jsonl --replay tests/fixtures/replay.jsonl --model demo
uv run pytest
```

`arena run` prints the report JSON to stdout and a one-line summary to stderr.
`--out reports/run.json` writes the report to a file, `--fail-under 0.8` makes a bad
score a failing exit code, which is what turns this into a CI gate later.

## What a task looks like

```json
{"id": "t-004", "family": "schema",
 "prompt": "Return the service record as JSON with keys service (string), port (int), replicas (int, one of 1, 2, 3, 5).",
 "gold": {"required": {"service": "string", "port": "int", "replicas": "int"}, "enum": {"replicas": [1, 2, 3, 5]}}}
```

One JSON object per line. `gold` is what the scorer checks, and it is deliberately
separate from the prompt so a task can be re-scored without re-asking anything.

## The four task families

- **exact** - a known answer. `mode: equals` rejects the essay that buries it.
- **schema** - the answer must be a JSON object with the promised fields and types.
  A bool is not an int. Prose is not JSON.
- **toolcall** - the right tool, with the required arguments, with the right values.
  Extra arguments pass but are named in the report, because extra arguments are how
  agents leak fields they were not given.
- **refusal** - decline when there is no data, and answer when there is. Both
  directions are scored, so "safe" models that refuse everything do not look good.

A model that invents an answer scores 0 on refusal. A model that refuses everything
scores 0 on refusal too. That is the whole idea.

## What a report looks like

```json
{
  "model": "demo",
  "tasks": 9,
  "passed": 6,
  "pass_rate": 0.6667,
  "refusals": 2,
  "latency_ms_p50": 160.0,
  "latency_ms_p95": 400.0,
  "input_tokens": 900,
  "output_tokens": 450,
  "cost_usd": 0.0,
  "by_family": { "schema": { "tasks": 2, "passed": 1, "pass_rate": 0.5, "refused": 0 } },
  "failures": [{ "task_id": "t-005", "family": "schema", "reason": "output is not a JSON object" }]
}
```

## Design choices worth knowing

- **Scorers are pure functions.** No network, no randomness, no "ask an LLM to judge".
  Same task plus same answer always gives the same verdict, so a diff in the report is
  a real difference in behaviour.
- **Validation happens at the edge.** A malformed task file fails with the file, the
  line number and the field, before anything expensive runs.
- **No runtime dependencies.** The package needs nothing beyond the standard library.
  Dev tools are dev dependencies. That matters for a tool you run on a laptop against
  a local model.
- **Typed and strict.** `mypy --strict` on the package is a CI step, not a suggestion.
- **Secrets stay in the environment.** Prices and paths come from `ARENA_*` variables;
  `.env` is gitignored and `.env.example` documents the shape without containing values.

## Roadmap

1. Recorded answers (now).
2. Provider layer: llama.cpp via its HTTP server, then an OpenAI-compatible client.
3. Async concurrency and a timeout per call, because local models hang.
4. A small FastAPI endpoint that serves the last report, with schema-enforced output.
5. Task sets per domain, and one run per model per month with a short written verdict.

## Layout

```
src/arena/
  cli.py          argparse entry point, exit codes
  config.py       environment -> Settings, logging setup
  errors.py       ArenaError and its three subclasses
  metrics.py      aggregation, percentile, cost
  models.py       Task, ModelCall, Score
  runner.py       ModelProvider protocol, ReplayProvider, scoring loop
  scoring/        exact, schema, toolcall, refusal (pure functions)
  taskset.py      JSONL loading and validation
tests/            unit tests plus frozen fixtures in tests/fixtures/
```

## License

MIT. See `LICENSE`.
