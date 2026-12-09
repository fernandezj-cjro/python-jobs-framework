"""Test that the Streamlit dashboard is healthy without launching a server."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def load_module(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, PROJECT_ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def dashboard_app():
    # executes the module top-to-bottom; st.* calls are no-ops in bare mode
    return load_module("sales_dashboard", "apps/sales_dashboard.py")


def test_dashboard_loads_with_empty_warehouse(warehouse, dashboard_app):
    assert dashboard_app.DEFAULT_PARAMS["tables"]["sales"] == "sales_by_region"
    assert dashboard_app.load_params()["tables"]["words"] == "word_counts"


def test_dashboard_tables_appear_when_jobs_run(sample_data, warehouse, dashboard_app):
    from framework.warehouse import table_exists

    assert not table_exists("sales_by_region")

    polars_app = load_module("sales_summary_polars", "apps/sales_summary_polars.py")
    polars_app.run({"input": str(sample_data / "sales.csv"), "output": "sales_by_region"})

    assert table_exists("sales_by_region")
    assert not table_exists("word_counts")  # needs the pyspark job (skipped without Java)
