"""Job configuration loading and validation.

Every job is described by a single YAML file in ``configs/``:

    name: word_count
    engine: pyspark            # pyspark | polars | pandas | streamlit
    entrypoint: apps/word_count.py
    spark:                     # only used when engine == pyspark
      app_name: word-count
      master: local[2]
      conf: {}
    streamlit:                 # only used when engine == streamlit
      server_port: 8501
    params: {}                 # free-form, passed to the job/app

The file name (without extension) is the job id used by ``make run job=...``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "configs"

VALID_ENGINES = {"pyspark", "polars", "pandas", "streamlit"}


class ConfigError(Exception):
    """Raised when a job config is missing or invalid."""


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge ``override`` into ``base`` (override wins)."""
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(path: str | Path) -> dict[str, Any]:
    """Load and validate a job YAML config file."""
    path = Path(path).resolve()
    if not path.exists():
        raise ConfigError(f"Config file not found: {path}")
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}

    if not isinstance(data, dict):
        raise ConfigError(f"Config must be a mapping: {path}")

    if "engine" not in data:
        raise ConfigError(f"Config is missing required key 'engine': {path}")
    if data["engine"] not in VALID_ENGINES:
        raise ConfigError(
            f"Invalid engine '{data['engine']}' in {path}. Valid engines: {sorted(VALID_ENGINES)}"
        )
    if "entrypoint" not in data:
        raise ConfigError(f"Config is missing required key 'entrypoint': {path}")

    entrypoint = (PROJECT_ROOT / data["entrypoint"]).resolve()
    if not entrypoint.exists():
        raise ConfigError(f"Entrypoint file does not exist: {entrypoint}")
    data["entrypoint_path"] = str(entrypoint)

    if "name" not in data:
        data["name"] = path.stem
    if "params" not in data:
        data["params"] = {}

    return data


def resolve_config(job: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    """Resolve a job id (config file stem) or explicit path into a config dict."""
    candidates = []
    if Path(job).suffix in {".yaml", ".yml"} or "/" in job:
        candidates.append(Path(job))
    candidates.append(CONFIG_DIR / f"{job}.yaml")
    candidates.append(CONFIG_DIR / f"{job}.yml")

    for candidate in candidates:
        if candidate.exists():
            config = load_config(candidate)
            break
    else:
        raise ConfigError(
            f"No config found for job '{job}'. Looked in {CONFIG_DIR}. Available: {list_jobs()}"
        )

    if overrides:
        config = deep_merge(config, overrides)
    return config


def list_jobs() -> list[str]:
    """Return the ids of every configured job."""
    if not CONFIG_DIR.exists():
        return []
    return sorted(p.stem for p in CONFIG_DIR.glob("*.yaml"))
