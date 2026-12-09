"""Example Streamlit app: dashboard over the tables produced by the jobs.

Reads directly from the warehouse (Parquet), so it works whether the tables
were written by the Spark, Polars or Pandas jobs.

Entrypoint contract for ``engine: streamlit`` jobs::

    the module builds itself with st.* at import time; params arrive as JSON
    in the ``PYJOBS_PARAMS`` environment variable (set by the runner).

Config: configs/sales_dashboard.yaml
Run:    make dashboard job=sales_dashboard
"""

from __future__ import annotations

import json
import os

import pandas as pd
import streamlit as st

from framework.warehouse import table_dir, table_exists, warehouse_dir

DEFAULT_PARAMS = {
    "tables": {
        "sales": "sales_by_region",
        "words": "word_counts",
    }
}


def load_params() -> dict:
    raw = os.environ.get("PYJOBS_PARAMS")
    if not raw:
        return DEFAULT_PARAMS
    params = json.loads(raw)
    return {**DEFAULT_PARAMS, **params}


params = load_params()
sales_table = params["tables"]["sales"]
words_table = params["tables"]["words"]

st.set_page_config(page_title="Jobs Warehouse", page_icon=":bar_chart:", layout="wide")

st.title("Jobs Warehouse Dashboard")
st.caption(f"Reading tables from `{warehouse_dir()}`")

missing = [
    name
    for name, table in [("sales", sales_table), ("words", words_table)]
    if not table_exists(table)
]
if missing:
    st.warning(
        "The following tables are not in the warehouse yet: "
        + ", ".join(f"`{t}`" for t in missing)
        + ". Run the sample jobs first: `make data` then `make run job=...`."
    )

# --------------------------------------------------------------- sales -------
if table_exists(sales_table):
    st.header("Revenue by region")
    sales = pd.read_parquet(table_dir(sales_table))
    cols = st.columns(len(sales)) if len(sales) <= 4 else st.columns(4)
    for col, (_, row) in zip(cols, sales.iterrows(), strict=False):
        col.metric(row["region"].title(), f"${row['revenue']:,.0f}", f"{int(row['orders'])} orders")

    st.bar_chart(sales.set_index("region")["revenue"])
    with st.expander("Table details"):
        st.dataframe(sales, use_container_width=True)
else:
    st.info(f"Run `make run job=sales_summary_polars` to create `{sales_table}`.")

# --------------------------------------------------------------- words --------
if table_exists(words_table):
    st.header("Word counts")
    words = pd.read_parquet(table_dir(words_table))
    top = int(params.get("words_top", 15))
    with st.expander(f"Top {top} words", expanded=True):
        st.bar_chart(words.head(top).set_index("word")["count"])
        st.dataframe(words, use_container_width=True, height=400)
else:
    st.info("Run `make run job=word_count` to create `word_counts`.")
