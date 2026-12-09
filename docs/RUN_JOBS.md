# Running jobs

Every job is defined by one YAML file in `configs/`. The file name is the
**job id** used on the command line.

```bash
make list                      # list all configured jobs
make run job=word_count        # run locally with its config
```

`make run` is a shortcut for:

```bash
.venv/bin/python -m framework.runner word_count
# or with an explicit config:
.venv/bin/python -m framework.runner --config configs/word_count.yaml
```

## Choosing the engine

The `engine` key in the config decides how the job runs — the job file itself
never changes:

| engine      | entrypoint signature      | extra config keys |
| ----------- | ------------------------- | ----------------- |
| `pyspark`   | `run(spark, params)`      | `spark:` (app_name, master, conf) |
| `polars`    | `run(params)`             | —                 |
| `pandas`    | `run(params)`             | —                 |
| `streamlit` | module (Streamlit app)    | `streamlit:` (server_port, headless) |

## Overriding config on the command line

Use `--set key=value` (dotted paths, YAML-typed values) to tweak a run
without editing the config:

```bash
.venv/bin/python -m framework.runner word_count --set params.show_top=25
.venv/bin/python -m framework.runner word_count --set spark.master="local[4]" --set params.output=word_counts_v2
```

## The warehouse

Jobs write Parquet "tables" into `warehouse/<table_name>/`. Any engine can
read any table, regardless of which engine wrote it:

- Spark: `spark.read.parquet("warehouse/sales_by_region")`
- Polars: `framework.warehouse.read_polars("sales_by_region")`
- Pandas: `framework.warehouse.read_pandas("sales_by_region")`
- Plain files: `warehouse/sales_by_region/*.parquet`

Streamlit apps read the same tables — see `docs/STREAMLIT.md`.

Other useful commands:

```bash
make test      # test suite
make lint      # ruff check
make fmt       # ruff format + autofix
make clean     # remove warehouse/ and caches
```
