# Installation

## 1. Prerequisites

| Tool       | Version | Check            | Install (macOS)                |
| ---------- | ------- | ---------------- | ------------------------------ |
| Python     | 3.10+   | `python3 -V`     | `brew install python`          |
| Java (JDK) | 17      | `java -version`  | `brew install openjdk@17`      |
| Make       | any     | `make -v`        | included with Xcode CLT        |

Java is only needed for **PySpark** jobs (Polars, Pandas and Streamlit don't
use it). If you skip Java, everything except the `word_count` job still works,
and PySpark tests are skipped automatically.

If you installed `openjdk@17` via Homebrew (a "keg-only" formula), the
Makefile detects it and sets `JAVA_HOME` for you. To export it manually in
your shell:

```bash
export JAVA_HOME=$(brew --prefix openjdk@17)
```

## 2. Install the project

```bash
cd python-jobs-framework
make install
```

This creates a `.venv/` virtual environment and installs all dependencies
from `requirements.txt` (pyspark, polars, pandas, pyarrow, streamlit, pytest,
ruff).

## 3. Generate the sample data

```bash
make data
```

Creates `data/sample/text/*.txt` and `data/sample/sales.csv`, used by the
example jobs.

## 4. Verify

```bash
make list   # shows the configured jobs
make test   # runs the test suite
```

## Troubleshooting

**`PySparkRuntimeError: Java gateway process exited`** — Java is not installed
or not on `PATH`. See step 1.

**Streamlit opens on the wrong port** — change `streamlit.server_port` in the
job's config file, or run `make dashboard job=<job> server_port=8502` style
overrides via `--set streamlit.server_port=8502`.
