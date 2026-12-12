"""Runtime settings from environment variables. Secrets stay in .env, never in code.

Prices are read as ``ARENA_PRICE_<MODEL>_IN`` / ``ARENA_PRICE_<MODEL>_OUT`` in USD
per 1M tokens, so a run can report what it would have cost on a hosted model.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from arena.errors import ConfigError
from arena.metrics import Price

DEFAULT_LOG_LEVEL = "INFO"
_LOG_LEVELS = ("CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG")
_PRICE_PREFIX = "ARENA_PRICE_"


@dataclass(frozen=True)
class Settings:
    """Everything the CLI needs that is not a command line flag."""

    data_dir: Path
    log_level: str
    prices: dict[str, Price]

    def price_for(self, model: str) -> Price:
        """Price for a model name; unknown models cost 0.0 rather than crashing."""
        return self.prices.get(_normalise_model(model), Price())


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """Build settings from ``environ`` (defaults to ``os.environ``)."""
    env: Mapping[str, str] = os.environ if environ is None else environ
    data_dir = Path(env.get("ARENA_DATA_DIR", "data"))
    log_level = env.get("ARENA_LOG_LEVEL", DEFAULT_LOG_LEVEL).upper()
    if log_level not in _LOG_LEVELS:
        raise ConfigError(f"ARENA_LOG_LEVEL must be one of: {', '.join(_LOG_LEVELS)}")
    return Settings(data_dir=data_dir, log_level=log_level, prices=_load_prices(env))


def configure_logging(level: str) -> None:
    """Configure stdlib logging once, from the validated settings."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def _load_prices(env: Mapping[str, str]) -> dict[str, Price]:
    prices: dict[str, Price] = {}
    for key, raw in env.items():
        if not key.startswith(_PRICE_PREFIX):
            continue
        remainder = key[len(_PRICE_PREFIX) :]
        if "_" not in remainder:
            raise ConfigError(f"{key} must end in _IN or _OUT")
        model_part, direction = remainder.rsplit("_", 1)
        if direction not in ("IN", "OUT"):
            raise ConfigError(f"{key} must end in _IN or _OUT")
        try:
            amount = float(raw)
        except ValueError as exc:
            raise ConfigError(f"{key} must be a number (USD per 1M tokens)") from exc
        model = _normalise_model(model_part)
        current = prices.get(model, Price())
        if direction == "IN":
            prices[model] = Price(input_per_mtok=amount, output_per_mtok=current.output_per_mtok)
        else:
            prices[model] = Price(input_per_mtok=current.input_per_mtok, output_per_mtok=amount)
    return prices


def _normalise_model(name: str) -> str:
    """Model names arrive as env keys (LLAMA_3_1_8B) and CLI labels (llama-3.1-8b)."""
    return name.strip().lower().replace("_", "-").replace(".", "-")
