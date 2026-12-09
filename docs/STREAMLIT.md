# Streamlit apps

Streamlit apps are just another kind of job (`engine: streamlit`). They read
the Parquet tables the other jobs write into `warehouse/`, so the dashboard
is always in sync with your jobs no matter which engine produced the data.

## Run the example

```bash
make data                          # sample data
make run job=sales_summary_polars  # writes sales_by_region
make run job=word_count            # writes word_counts (needs Java)
make dashboard job=sales_dashboard # opens http://localhost:8501
```

If a table is missing, the app shows a warning telling you which job to run.

## How params reach the app

The runner injects the job's `params` as JSON in the `PYJOBS_PARAMS`
environment variable:

```yaml
# configs/sales_dashboard.yaml
engine: streamlit
entrypoint: apps/sales_dashboard.py
streamlit:
  server_port: 8501
params:
  tables:
    sales: sales_by_region
    words: word_counts
```

```python
# inside the app
import json, os

params = json.loads(os.environ.get("PYJOBS_PARAMS", "{}"))
```

## Adding another app

Create `apps/my_app.py` and a config with `engine: streamlit`, then
`make dashboard job=my_app`. Everything st.* is available as usual.
