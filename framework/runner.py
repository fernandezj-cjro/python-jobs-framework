"""The runner: load a job config and execute it with the right engine.

Usage::

    python -m framework.runner --config configs/word_count.yaml
    python -m framework.runner --config configs/word_count.yaml \\
        --set params.extra_words=3

Engines:
  * pyspark    -> creates the SparkSession from config['spark'] and calls
                  ``run(spark, params)`` in the entrypoint module.
  * polars     -> calls ``run(params)``.
  * pandas     -> calls ``run(params)``.
  * streamlit  -> launches the app with ``streamlit run``, passing ``params``
                  via the ``PYJOBS_PARAMS`` environment variable (JSON).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
from types import ModuleType
from typing import Any

from framework.config import PROJECT_ROOT, ConfigError, deep_merge, list_jobs, load_config
from framework.logging_setup import get_logger

logger = get_logger("runner")


def parse_set_args(pairs: list[str]) -> dict[str, Any]:
    """Parse ``--set key=value`` pairs into an override dict.

    Keys are dotted paths, values are parsed as YAML scalars
    (numbers, booleans, lists, null...).
    """
    import yaml

    overrides: dict[str, Any] = {}
    for pair in pairs:
        if "=" not in pair:
            raise ConfigError(f"--set expects key=value, got: {pair}")
        key, raw = pair.split("=", 1)
        value = yaml.safe_load(raw)
        node = overrides
        parts = key.split(".")
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = value
    return overrides


def load_entrypoint(path: str) -> ModuleType:
    """Import an entrypoint .py file as a module, project root on sys.path."""
    sys.path.insert(0, str(PROJECT_ROOT))
    spec = importlib.util.spec_from_file_location("job_entrypoint", path)
    if spec is None or spec.loader is None:
        raise ConfigError(f"Cannot load entrypoint module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_spark_session(spark_cfg: dict[str, Any]):
    from pyspark.sql import SparkSession

    builder = SparkSession.builder.appName(spark_cfg.get("app_name", "python-jobs-framework"))
    master = spark_cfg.get("master", "local[2]")
    if master:
        builder = builder.master(master)
    for key, value in (spark_cfg.get("conf") or {}).items():
        builder = builder.config(key, value)
    return builder.getOrCreate()


def run_pyspark(config: dict[str, Any]) -> None:
    module = load_entrypoint(config["entrypoint_path"])
    if not hasattr(module, "run"):
        raise ConfigError(f"Entrypoint must define run(spark, params): {config['entrypoint']}")

    spark = build_spark_session(config.get("spark") or {})
    try:
        module.run(spark, config["params"])
    finally:
        spark.stop()


def run_pandas(config: dict[str, Any]) -> None:
    module = load_entrypoint(config["entrypoint_path"])
    if not hasattr(module, "run"):
        raise ConfigError(f"Entrypoint must define run(params): {config['entrypoint']}")
    module.run(config["params"])


def run_streamlit(config: dict[str, Any]) -> None:
    entrypoint = config["entrypoint_path"]
    streamlit_cfg = config.get("streamlit") or {}
    env = os.environ.copy()
    env["PYJOBS_PARAMS"] = json.dumps(config["params"])
    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        entrypoint,
        "--server.port",
        str(streamlit_cfg.get("server_port", 8501)),
    ]
    if streamlit_cfg.get("headless", False):
        command.append("--server.headless=true")
    logger.info("Launching Streamlit app: %s", entrypoint)
    raise SystemExit(subprocess.call(command, env=env, cwd=str(PROJECT_ROOT)))


ENGINES = {
    "pyspark": run_pyspark,
    "polars": run_pandas,
    "pandas": run_pandas,
    "streamlit": run_streamlit,
}


def run(config: dict[str, Any]) -> None:
    engine = config["engine"]
    name = config.get("name", "unknown")
    logger.info("Running job '%s' with engine '%s'", name, engine)
    if engine not in ENGINES:
        raise ConfigError(f"Unknown engine: {engine}")
    ENGINES[engine](config)
    if engine != "streamlit":
        logger.info("Job '%s' finished", name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m framework.runner")
    parser.add_argument("--config", help="Path to a job YAML config")
    parser.add_argument("job", nargs="?", help="Job id (config file stem)")
    parser.add_argument(
        "--set",
        nargs="*",
        default=[],
        dest="sets",
        help="Config overrides, e.g. --set params.limit=10",
    )
    parser.add_argument("--list", action="store_true", help="List configured jobs")
    args = parser.parse_args(argv)

    if args.list:
        print("\n".join(list_jobs()))
        return 0

    try:
        if args.config:
            config = load_config(args.config)
        elif args.job:
            config = load_config(str(PROJECT_ROOT / "configs" / f"{args.job}.yaml"))
        else:
            parser.error("provide --config PATH or a job id")
            return 2
        config = deep_merge(config, parse_set_args(args.sets)) if args.sets else config
        run(config)
    except ConfigError as exc:
        logger.error(str(exc))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
