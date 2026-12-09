"""Tests for the framework pieces: config, runner, warehouse."""

from __future__ import annotations

from framework.config import ConfigError, deep_merge, list_jobs, load_config, resolve_config
from framework.runner import parse_set_args
from framework.warehouse import table_dir, table_exists


class TestConfig:
    def test_loads_example_config(self):
        config = load_config("configs/word_count.yaml")
        assert config["engine"] == "pyspark"
        assert config["entrypoint_path"].endswith("apps/word_count.py")
        assert config["params"]["output"] == "word_counts"

    def test_resolve_by_job_id(self):
        config = resolve_config("sales_summary_polars")
        assert config["engine"] == "polars"

    def test_unknown_job_raises(self):
        try:
            resolve_config("no_such_job")
        except ConfigError as exc:
            assert "no_such_job" in str(exc)
        else:
            raise AssertionError("expected ConfigError")

    def test_bad_engine_raises(self, tmp_path):
        bad = tmp_path / "bad.yaml"
        bad.write_text("engine: java\nentrypoint: apps/word_count.py\n")
        try:
            load_config(bad)
        except ConfigError as exc:
            assert "engine" in str(exc)
        else:
            raise AssertionError("expected ConfigError")

    def test_list_jobs_includes_examples(self):
        jobs = list_jobs()
        assert {
            "word_count",
            "sales_summary_polars",
            "sales_summary_pandas",
            "sales_dashboard",
        } <= set(jobs)

    def test_deep_merge(self):
        merged = deep_merge({"a": 1, "params": {"x": 1, "y": 2}}, {"params": {"y": 3}})
        assert merged == {"a": 1, "params": {"x": 1, "y": 3}}


class TestSetArgs:
    def test_scalar_and_nested(self):
        overrides = parse_set_args(["params.limit=5", "spark.master=local[4]"])
        assert overrides == {"params": {"limit": 5}, "spark": {"master": "local[4]"}}

    def test_yaml_values(self):
        overrides = parse_set_args(["params.tables=[a, b]", "params.enabled=true"])
        assert overrides["params"]["tables"] == ["a", "b"]
        assert overrides["params"]["enabled"] is True


class TestWarehouse:
    def test_table_dir_creates_directory(self, warehouse):
        path = table_dir("t1")
        assert path.is_dir()
        assert not table_exists("t1")

    def test_rejects_bad_names(self, warehouse):
        for bad in ("", "/abs", "../escape", "a/../b"):
            try:
                table_dir(bad)
            except ValueError:
                pass
            else:
                raise AssertionError(f"expected ValueError for {bad!r}")
