"""Test fixtures shared by the suite."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def tasks_path() -> Path:
    return FIXTURES / "tasks.jsonl"


@pytest.fixture
def replay_path() -> Path:
    return FIXTURES / "replay.jsonl"


@pytest.fixture(autouse=True)
def clean_arena_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep runs hermetic: no ARENA_* variables leak in from the developer's shell."""
    for key in list(os.environ):
        if key.startswith("ARENA_"):
            monkeypatch.delenv(key, raising=False)
