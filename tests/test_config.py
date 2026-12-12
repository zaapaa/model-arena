"""Settings loaded from the environment. No secrets in code, no secrets in reports."""

from __future__ import annotations

from pathlib import Path

import pytest

from arena.config import configure_logging, load_settings
from arena.errors import ConfigError
from arena.metrics import Price


def test_defaults_when_environment_is_empty() -> None:
    settings = load_settings({})
    assert settings.data_dir == Path("data")
    assert settings.log_level == "INFO"
    assert settings.prices == {}
    assert settings.price_for("some-model") == Price()


def test_data_dir_and_log_level_come_from_environment() -> None:
    settings = load_settings({"ARENA_DATA_DIR": "runs/2026-02", "ARENA_LOG_LEVEL": "debug"})
    assert settings.data_dir == Path("runs/2026-02")
    assert settings.log_level == "DEBUG"


def test_prices_are_read_from_environment_and_normalised() -> None:
    env = {
        "ARENA_PRICE_LLAMA_3_1_8B_IN": "0.05",
        "ARENA_PRICE_LLAMA_3_1_8B_OUT": "0.10",
    }
    settings = load_settings(env)
    assert settings.price_for("llama-3.1-8b") == Price(0.05, 0.10)
    assert settings.price_for("LLAMA_3_1_8B") == Price(0.05, 0.10)


def test_unknown_log_level_is_rejected() -> None:
    with pytest.raises(ConfigError, match="ARENA_LOG_LEVEL"):
        load_settings({"ARENA_LOG_LEVEL": "LOUD"})


def test_non_numeric_price_is_rejected() -> None:
    with pytest.raises(ConfigError, match="must be a number"):
        load_settings({"ARENA_PRICE_MODEL_IN": "free"})


def test_price_key_without_direction_is_rejected() -> None:
    with pytest.raises(ConfigError, match="_IN or _OUT"):
        load_settings({"ARENA_PRICE_MODEL": "1.0"})


def test_configure_logging_accepts_a_validated_level() -> None:
    configure_logging("INFO")
