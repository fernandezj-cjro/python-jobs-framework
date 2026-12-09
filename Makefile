# python-jobs-framework
# Usage:  make help
#         make install
#         make data
#         make run job=word_count
#         make dashboard job=sales_dashboard
#         make test | lint | fmt

VENV        := .venv
PYTHON      := $(VENV)/bin/python
PIP         := $(VENV)/bin/pip
CONFIGS_DIR := configs
DATA_DIR    := data/sample
WAREHOUSE   := warehouse

# PySpark needs a JDK. If openjdk@17 is installed via Homebrew, use it.
JDK17 := $(shell brew --prefix openjdk@17 2>/dev/null)
ifneq ($(JDK17),)
export JAVA_HOME := $(JDK17)
endif

.DEFAULT_GOAL := help
.PHONY: help install data run list dashboard test lint fmt check clean venv

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

install: venv ## Create .venv, install dependencies, check Java
	@command -v java >/dev/null 2>&1 || [ -n "$(JDK17)" ] || { \
		echo ""; \
		echo "  !! Java not found. PySpark needs a JDK (17 or 21)."; \
		echo "     Install it with:  brew install openjdk@17"; \
		echo "     (then re-run 'make install')"; \
		echo ""; \
		exit 1; }
	@command -v java >/dev/null 2>&1 || echo "  Using $(JDK17) via JAVA_HOME"
	$(PIP) install -r requirements.txt
	@echo "  Done. Next: make data && make run job=word_count"

venv: $(PYTHON)

$(PYTHON):
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip

data: ## Generate the sample dataset
	$(PYTHON) -m framework.sample_data

run: ## Run a job locally: make run job=word_count
	@test -n "$(job)" || { echo "Usage: make run job=<job_id>  (see: make list)"; exit 1; }
	$(PYTHON) -m framework.runner $(job)

dashboard: ## Run a Streamlit app: make dashboard job=sales_dashboard
	@test -n "$(job)" || { echo "Usage: make dashboard job=<job_id>  (see: make list)"; exit 1; }
	$(PYTHON) -m framework.runner $(job)

list: ## List configured jobs
	@$(PYTHON) -m framework.runner --list

test: ## Run the test suite
	$(PYTHON) -m pytest -q

lint: ## Run the linter
	$(PYTHON) -m ruff check .

fmt: ## Format and fix the code
	$(PYTHON) -m ruff format .
	$(PYTHON) -m ruff check --fix .

check: lint test ## Lint + tests (used by CI)

clean: ## Remove generated outputs (warehouse, caches)
	rm -rf $(WAREHOUSE) .pytest_cache .ruff_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
