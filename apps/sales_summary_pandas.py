"""Example Pandas job: revenue summary by region and product.

Same business logic as the Polars job, written with pandas. It writes the
same table name, showing that engines are interchangeable behind the
warehouse.

Entrypoint contract for ``engine: pandas`` jobs::

    def run(params) -> None

Config: configs/sales_summary_pandas.yaml
Run:    make run job=sales_summary_pandas
"""

from __future__ import annotations

from framework.logging_setup import get_logger
from framework.warehouse import read_pandas, write_pandas

logger = get_logger("sales_summary_pandas")


def summarize(df):
    return (
        df.groupby("region")
        .agg(revenue=("revenue", "sum"), units=("quantity", "sum"), orders=("revenue", "size"))
        .reset_index()
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )


def run(params: dict) -> None:
    input_path = params["input"]
    table = params["output"]

    df = read_pandas(input_path) if not input_path.endswith(".csv") else read_csv(input_path)
    summary = summarize(df)

    write_pandas(summary, table, mode=params.get("mode", "overwrite"))
    logger.info("Revenue by region:\n%s", summary.to_string(index=False))
    logger.info("Wrote table '%s' to the warehouse", table)


def read_csv(path: str):
    import pandas as pd

    return pd.read_csv(path)
