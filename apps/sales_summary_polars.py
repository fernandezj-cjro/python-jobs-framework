"""Example Polars job: revenue summary by region and product.

Entrypoint contract for ``engine: polars`` jobs::

    def run(params) -> None

Config: configs/sales_summary_polars.yaml
Run:    make run job=sales_summary_polars
"""

from __future__ import annotations

import polars as pl

from framework.logging_setup import get_logger
from framework.warehouse import read_polars, write_polars

logger = get_logger("sales_summary_polars")


def summarize(df: pl.DataFrame) -> pl.DataFrame:
    return (
        df.group_by("region")
        .agg(
            pl.col("revenue").sum().alias("revenue"),
            pl.col("quantity").sum().alias("units"),
            pl.len().alias("orders"),
        )
        .sort("revenue", descending=True)
    )


def run(params: dict) -> None:
    input_path = params["input"]
    table = params["output"]

    df = read_polars(input_path) if not input_path.endswith(".csv") else pl.read_csv(input_path)
    summary = summarize(df)

    write_polars(summary, table, mode=params.get("mode", "overwrite"))
    logger.info("Revenue by region:\n%s", summary)
    logger.info("Wrote table '%s' to the warehouse", table)
