"""Exceptions raised by the harness.

Every error the CLI is allowed to show the user is an ``ArenaError``; anything
else is a bug and should surface as a traceback.
"""

from __future__ import annotations


class ArenaError(Exception):
    """Base class for user-facing errors."""


class TaskSetError(ArenaError):
    """A task file is malformed, duplicated, empty or names an unknown family."""


class ReplayError(ArenaError):
    """A recorded model response is missing or malformed."""


class ConfigError(ArenaError):
    """An environment variable is set to a value the harness cannot use."""
