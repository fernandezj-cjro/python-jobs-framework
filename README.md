# python-jobs-framework

A small framework to run data jobs **locally** with per-job config files:
**PySpark**, **Polars** and **Pandas** jobs, plus **Streamlit** dashboards
that read the tables those jobs produce.

- One YAML config per job (`configs/`) chooses the engine and parameters.
- `make run job=<id>` runs a job; the same app file works unchanged.
- Jobs write shared Parquet "tables" into `warehouse/`; any engine can read
  any table, and Streamlit apps read them without Spark.

## Structure

```
python-jobs-framework/
├── apps/                        # job apps (one file per job/app)
│   ├── word_count.py            #   PySpark example
│   ├── sales_summary_polars.py  #   Polars example
│   ├── sales_summary_pandas.py  #   Pandas example (same table as Polars)
│   └── sales_dashboard.py       #   Streamlit dashboard
├── configs/                     # one YAML per job: engine + params
├── framework/                   # runner, config, warehouse helpers
│   ├── runner.py                #   engine dispatch (make run uses this)
│   ├── config.py                #   YAML loading + validation
│   ├── warehouse.py             #   read/write Parquet tables
│   ├── sample_data.py           #   dataset generator (make data)
│   └── logging_setup.py
├── data/sample/                 # generated sample data (gitignored)
├── warehouse/                   # generated tables (gitignored)
├── tests/                       # pytest, one test per engine
├── docs/                        # INSTALL, RUN_JOBS, WRITING_JOBS, STREAMLIT
├── Makefile
└── .github/workflows/ci.yml     # lint + tests on every push
```

## Quickstart

```bash
# 0) prerequisites: Python 3.10+, JDK 17 for PySpark (brew install openjdk@17)
make install     # venv + dependencies
make data        # sample dataset
make list        # see the configured jobs

make run job=sales_summary_polars   # Polars job
make run job=sales_summary_pandas   # Pandas job (writes the same table)
make run job=word_count             # PySpark job (needs Java)
make dashboard job=sales_dashboard  # Streamlit over warehouse tables
```

## Example config

```yaml
# configs/word_count.yaml
name: word_count
engine: pyspark
entrypoint: apps/word_count.py
spark:
  app_name: word-count
  master: local[2]
params:
  input: data/sample/text
  output: word_counts
```

Change `engine` to `polars` or `pandas` (and the entrypoint signature per
`docs/WRITING_JOBS.md`) to port a job between engines — configs stay in
charge of parameters, so you can tweak runs without touching code:

```bash
.venv/bin/python -m framework.runner word_count --set params.show_top=25
```

## Docs

- [Installation](docs/INSTALL.md)
- [Running jobs](docs/RUN_JOBS.md)
- [Writing a new job](docs/WRITING_JOBS.md)
- [Streamlit apps](docs/STREAMLIT.md)

## Roadmap

- `databricks` engine: submit the same jobs to a Databricks workspace
  (the config schema already leaves room for per-engine settings).
