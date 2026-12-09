"""Shared fixtures: temporary warehouse + sample data."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture()
def sample_data(tmp_path, monkeypatch):
    """Generate the sample dataset inside a temporary directory."""
    data_dir = tmp_path / "sample"
    data_dir.mkdir()
    (data_dir / "text").mkdir()

    words = (
        "spark polars pandas data job warehouse parquet python framework streamlit "
        "table engine local run config make test pipeline analytics sample"
    ).split()
    import random

    rng = random.Random(42)
    for name in ("article_a.txt", "article_b.txt", "article_c.txt"):
        lines = [" ".join(rng.choice(words) for _ in range(rng.randint(6, 12))) for _ in range(60)]
        (data_dir / "text" / name).write_text("\n".join(lines) + "\n", encoding="utf-8")

    import csv

    regions = ["north", "south", "east", "west"]
    products = {"widget": 9.5, "gadget": 15.0, "gizmo": 24.0, "doodad": 3.75}
    with open(data_dir / "sales.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["order_id", "region", "product", "quantity", "revenue"])
        for i in range(1, 201):
            product = rng.choice(list(products))
            quantity = rng.randint(1, 10)
            writer.writerow(
                [i, rng.choice(regions), product, quantity, round(quantity * products[product], 2)]
            )
    return data_dir


@pytest.fixture()
def warehouse(tmp_path, monkeypatch):
    """Point the warehouse at a temporary directory for the test."""
    monkeypatch.setenv("PYJOBS_WAREHOUSE", str(tmp_path / "warehouse"))
    import framework.warehouse

    importlib.reload(framework.warehouse)
    yield framework.warehouse
    monkeypatch.delenv("PYJOBS_WAREHOUSE", raising=False)


def java_available() -> bool:
    import shutil

    return shutil.which("java") is not None


@pytest.fixture()
def spark():
    """A local SparkSession, skipped when no JDK is available."""
    if not java_available():
        pytest.skip("Java not available: PySpark tests are skipped")
    from pyspark.sql import SparkSession

    session = SparkSession.builder.master("local[2]").appName("tests").getOrCreate()
    session.sparkContext.setLogLevel("ERROR")
    yield session
    session.stop()
