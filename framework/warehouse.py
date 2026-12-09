"""The warehouse: shared Parquet "tables" that any engine can read or write.

A table is simply a directory under ``warehouse/<table_name>/`` containing
Parquet files. Spark, Polars and Pandas all read it natively, and Streamlit
apps read it without any of those dependencies, so jobs written with
different engines can feed the same app.

The warehouse root can be overridden with the ``PYJOBS_WAREHOUSE`` environment
variable (useful for tests).
"""

from __future__ import annotations

import os
from pathlib import Path

from framework.config import PROJECT_ROOT


def warehouse_dir() -> Path:
    """Root directory holding all tables."""
    override = os.environ.get("PYJOBS_WAREHOUSE")
    path = Path(override) if override else PROJECT_ROOT / "warehouse"
    path.mkdir(parents=True, exist_ok=True)
    return path


def table_dir(table: str) -> Path:
    """Directory holding the Parquet files of a single table."""
    if not table or table.startswith("/") or ".." in Path(table).parts:
        raise ValueError(f"Invalid table name: {table!r}")
    path = warehouse_dir() / table
    path.mkdir(parents=True, exist_ok=True)
    return path


def table_exists(table: str) -> bool:
    path = warehouse_dir() / table
    return path.is_dir() and any(path.glob("*.parquet"))


# ---------------------------------------------------------------- readers ----


def read_pandas(table: str):
    """Read a table as a pandas DataFrame."""
    import pandas as pd

    return pd.read_parquet(table_dir(table))


def read_polars(table: str):
    """Read a table as a polars DataFrame."""
    import polars as pl

    return pl.read_parquet(str(table_dir(table) / "*.parquet"))


def read_spark(spark, table: str):
    """Read a table as a Spark DataFrame."""
    return spark.read.parquet(str(table_dir(table)))


# ---------------------------------------------------------------- writers ----


def write_pandas(df, table: str, mode: str = "overwrite"):
    """Write a pandas DataFrame as a table (a directory of Parquet files)."""
    path = table_dir(table)
    if mode != "overwrite" and table_exists(table):
        raise FileExistsError(f"Table already exists: {table}")
    df.to_parquet(path / "part-0.parquet", index=False)
    return path


def write_polars(df, table: str, mode: str = "overwrite"):
    """Write a polars DataFrame as a table (a directory of Parquet files)."""
    path = table_dir(table)
    if mode != "overwrite" and table_exists(table):
        raise FileExistsError(f"Table already exists: {table}")
    df.write_parquet(str(path / "part-0.parquet"))
    return path


def write_spark(df, table: str, mode: str = "overwrite"):
    """Write a Spark DataFrame as a table (a directory of Parquet files)."""
    path = table_dir(table)
    df.write.mode(mode).parquet(str(path))
    return path
