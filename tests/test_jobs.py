"""Tests for the example jobs, exercising each engine end to end."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import polars as pl
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def load_app(name: str):
    spec = importlib.util.spec_from_file_location(name, PROJECT_ROOT / "apps" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestPysparkJob:
    def test_word_count_writes_table(self, sample_data, warehouse, spark):
        app = load_app("word_count")
        app.run(spark, {"input": str(sample_data / "text"), "output": "word_counts", "show_top": 3})

        assert warehouse.table_exists("word_counts")
        df = warehouse.read_pandas("word_counts")
        assert list(df.columns) == ["word", "count"]
        assert df["count"].sum() > 0
        # words are lowercase and alphabetic
        assert df["word"].str.isalpha().all() and df["word"].str.islower().all()


class TestPolarsJob:
    def test_sales_summary_writes_table(self, sample_data, warehouse):
        app = load_app("sales_summary_polars")
        app.run({"input": str(sample_data / "sales.csv"), "output": "sales_by_region"})

        assert warehouse.table_exists("sales_by_region")
        df = warehouse.read_polars("sales_by_region")
        assert set(df.columns) == {"region", "revenue", "units", "orders"}
        assert set(df["region"]) == {"north", "south", "east", "west"}

    def test_summarize_matches_input_totals(self, sample_data, warehouse):
        app = load_app("sales_summary_polars")
        raw = pl.read_csv(str(sample_data / "sales.csv"))
        summary = app.summarize(raw)
        assert summary["revenue"].sum() == pytest.approx(raw["revenue"].sum())
        assert summary["orders"].sum() == raw.height


class TestPandasJob:
    def test_sales_summary_writes_same_table(self, sample_data, warehouse):
        app = load_app("sales_summary_pandas")
        app.run({"input": str(sample_data / "sales.csv"), "output": "sales_by_region"})

        assert warehouse.table_exists("sales_by_region")
        df = warehouse.read_pandas("sales_by_region")
        assert list(df.columns) == ["region", "revenue", "units", "orders"]

        # the pandas job must agree with the polars job on the same input
        polars_app = load_app("sales_summary_polars")
        polars_summary = polars_app.summarize(pl.read_csv(str(sample_data / "sales.csv")))
        pd.testing.assert_frame_equal(
            df.reset_index(drop=True).sort_values("region").reset_index(drop=True),
            polars_summary.to_pandas().sort_values("region").reset_index(drop=True),
            check_dtype=False,
        )
