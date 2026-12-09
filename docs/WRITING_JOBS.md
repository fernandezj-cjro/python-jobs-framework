# Writing a new job

1. **Create the app file** in `apps/`. The signature depends on the engine:

   ```python
   # apps/my_job.py  (engine: polars — pandas is identical)
   from framework.warehouse import write_polars


   def run(params: dict) -> None:
       df = ...  # your transformation
       write_polars(df, params["output"])
   ```

   ```python
   # apps/my_spark_job.py  (engine: pyspark)
   from framework.warehouse import write_spark


   def run(spark, params: dict) -> None:
       df = spark.read.parquet("warehouse/" + params["table"])
       write_spark(df, params["output"])
   ```

   ```python
   # apps/my_app.py  (engine: streamlit)
   import streamlit as st
   import pandas as pd
   from framework.warehouse import read_pandas

   params = ...  # injected as JSON in $PYJOBS_PARAMS (see apps/sales_dashboard.py)
   st.dataframe(read_pandas("my_table"))
   ```

2. **Create the config** `configs/my_job.yaml`:

   ```yaml
   name: my_job
   engine: polars
   entrypoint: apps/my_job.py
   params:
     input: data/sample/sales.csv
     output: my_table
   ```

3. **Run it**: `make run job=my_job` (or `make dashboard job=my_app` for Streamlit).

4. **Add a test** in `tests/test_jobs.py` so the job stays healthy in CI.

## Conventions

- Jobs receive all inputs via `params`; keep the module importable without
  side effects except for Streamlit apps.
- Write results through `framework/warehouse.py` helpers so tables are
  readable by every engine.
- Reuse the shared logger: `from framework.logging_setup import get_logger`.
