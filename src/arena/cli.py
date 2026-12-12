"""Command line entry point: ``arena tasks`` and ``arena run``."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import asdict
from pathlib import Path

from arena import __version__
from arena.config import Settings, configure_logging, load_settings
from arena.errors import ArenaError
from arena.metrics import build_report
from arena.runner import ReplayProvider, score_all
from arena.taskset import load_task_set

LOGGER = logging.getLogger("arena.cli")


def build_parser() -> argparse.ArgumentParser:
    """Build the argparse tree. Separate from main() so tests can drive it directly."""
    parser = argparse.ArgumentParser(
        prog="arena",
        description="Score models against a fixed task set and report cost and latency.",
    )
    parser.add_argument("--version", action="version", version=f"model-arena {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    tasks = subparsers.add_parser("tasks", help="Validate a task file and print its shape.")
    tasks.add_argument("--tasks", type=Path, required=True)

    run = subparsers.add_parser("run", help="Score one model's answers against a task set.")
    run.add_argument("--tasks", type=Path, required=True)
    run.add_argument("--replay", type=Path, required=True, help="JSONL of recorded answers.")
    run.add_argument("--model", required=True, help="Model label used in the report.")
    run.add_argument("--out", type=Path, default=None, help="Write the report JSON here.")
    run.add_argument("--fail-under", type=float, default=0.0, help="Exit 1 below this pass rate.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI. Returns a process exit code; never raises for a user error."""
    parser = build_parser()
    if argv is None and not sys.argv[1:]:
        # Bare `arena` prints help rather than a raw argparse usage error.
        parser.print_help()
        return 2
    args = parser.parse_args(argv)
    try:
        settings = load_settings()
    except ArenaError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2

    configure_logging(settings.log_level)
    try:
        if args.command == "tasks":
            return _command_tasks(args.tasks)
        return _command_run(args, settings)
    except ArenaError as exc:
        LOGGER.error("%s", exc)
        return 2


def _command_tasks(tasks_path: Path) -> int:
    task_set = load_task_set(tasks_path)
    print(f"{task_set.name}: {len(task_set.tasks)} tasks")
    for family, count in sorted(task_set.families().items()):
        print(f"  {family:<9} {count}")
    return 0


def _command_run(args: argparse.Namespace, settings: Settings) -> int:
    task_set = load_task_set(args.tasks)
    provider = ReplayProvider(args.model, args.replay)
    scores, calls = score_all(task_set.tasks, provider)
    price = settings.price_for(args.model)
    report = build_report(args.model, task_set.name, scores, calls, price)

    payload = json.dumps(asdict(report), indent=2, ensure_ascii=False)
    if args.out is None:
        print(payload)
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(f"{payload}\n", encoding="utf-8")
        LOGGER.info("report written to %s", args.out)

    summary = f"{report.model}: {report.passed}/{report.tasks} passed ({report.pass_rate:.1%})"
    print(summary, file=sys.stderr)

    if report.pass_rate < args.fail_under:
        LOGGER.error("pass rate %.4f is below --fail-under %.4f", report.pass_rate, args.fail_under)
        return 1
    return 0
