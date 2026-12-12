"""Tool-call validation: the right tool, the required arguments, exact values."""

from __future__ import annotations

from arena.models import ModelCall, Score, Task


def score_toolcall(task: Task, call: ModelCall) -> Score:
    """Pass when the model called the gold tool with at least the gold arguments.

    Gold keys: ``tool`` (required name), ``args`` (object of required
    name/value pairs, matched by value). Extra arguments still pass but are
    named in the reason, because extra arguments are how agents get rate-limited
    or leak fields they were not given permission to read.
    """
    gold_tool = task.gold.get("tool")
    if not isinstance(gold_tool, str) or not gold_tool:
        return Score(task.id, task.family, False, False, "gold 'tool' missing")

    if call.tool_name is None:
        return Score(task.id, task.family, False, False, "model answered without calling a tool")
    if call.tool_name != gold_tool:
        expected_msg = f"called {call.tool_name!r}, expected {gold_tool!r}"
        return Score(task.id, task.family, False, False, expected_msg)

    gold_args = task.gold.get("args", {})
    if not isinstance(gold_args, dict):
        return Score(task.id, task.family, False, False, "gold 'args' must be a JSON object")

    problems: list[str] = []
    for name, expected in gold_args.items():
        if not isinstance(name, str):
            return Score(task.id, task.family, False, False, "gold argument names must be strings")
        if name not in call.tool_args:
            problems.append(f"missing argument {name}")
        elif call.tool_args[name] != expected:
            problems.append(f"{name}={call.tool_args[name]!r}, expected {expected!r}")

    if problems:
        return Score(task.id, task.family, False, False, "; ".join(problems))

    extra = sorted(set(call.tool_args) - set(gold_args))
    reason = f"tool {gold_tool!r} called correctly"
    if extra:
        names = ", ".join(str(name) for name in extra)
        reason = f"{reason} ({len(extra)} extra argument(s): {names})"
    return Score(task.id, task.family, True, False, reason)
