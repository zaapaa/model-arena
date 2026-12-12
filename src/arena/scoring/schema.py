"""Structured-output compliance: is the answer a JSON object with the promised shape?"""

from __future__ import annotations

import json
from typing import Any

from arena.models import ModelCall, Score, Task

_TYPE_NAMES: dict[str, tuple[type[Any], ...]] = {
    "string": (str,),
    "int": (int,),
    "float": (float, int),
    "number": (int, float),
    "bool": (bool,),
    "list": (list,),
    "dict": (dict,),
}

_NUMERIC = ("int", "float", "number")


def score_schema(task: Task, call: ModelCall) -> Score:
    """Pass when the output is a JSON object satisfying the gold field contract.

    Gold keys: ``required`` (field name -> type name), optional ``enum``
    (field name -> list of allowed values).
    """
    required = task.gold.get("required")
    if not isinstance(required, dict) or not required:
        return Score(task.id, task.family, False, False, "gold 'required' contract missing")

    payload = _parse_json_object(call.output)
    if payload is None:
        return Score(task.id, task.family, False, False, "output is not a JSON object")

    problems: list[str] = []
    for field_name, type_name in required.items():
        if not isinstance(field_name, str) or not isinstance(type_name, str):
            return Score(task.id, task.family, False, False, "gold contract keys must be strings")
        allowed = _TYPE_NAMES.get(type_name)
        if allowed is None:
            return Score(task.id, task.family, False, False, f"unsupported gold type {type_name!r}")
        if field_name not in payload:
            problems.append(f"missing {field_name}")
            continue
        value = payload[field_name]
        if isinstance(value, bool) and type_name in _NUMERIC:
            problems.append(f"{field_name} is bool, expected {type_name}")
        elif not isinstance(value, allowed):
            problems.append(f"{field_name} is {type(value).__name__}, expected {type_name}")

    enum_contract = task.gold.get("enum")
    if isinstance(enum_contract, dict):
        for field_name, options in enum_contract.items():
            if not isinstance(field_name, str) or not isinstance(options, list):
                return Score(task.id, task.family, False, False, "gold 'enum' must map to lists")
            if field_name in payload and payload[field_name] not in options:
                problems.append(f"{field_name}={payload[field_name]!r} not in {options!r}")

    if problems:
        return Score(task.id, task.family, False, False, "; ".join(problems))
    verdict = f"JSON object satisfies {len(required)} field(s)"
    return Score(task.id, task.family, True, False, verdict)


def _parse_json_object(text: str) -> dict[str, Any] | None:
    """Parse JSON from raw output, tolerating a markdown code fence.

    The fence tolerance is an honest concession: models wrap JSON in fences even
    when told not to. It is not a general "find JSON in prose" scraper.
    """
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = _strip_fence(stripped)
    try:
        loaded = json.loads(stripped)
    except json.JSONDecodeError:
        return None
    if not isinstance(loaded, dict):
        return None
    return loaded


def _strip_fence(text: str) -> str:
    lines = text.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip().startswith("```"):
        lines = lines[:-1]
    return "\n".join(lines)
