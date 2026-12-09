"""Generate the small sample dataset used by the example jobs and tests.

Run with::

    make data          # or: python -m framework.sample_data

Creates:
  * data/sample/text/*.txt   - plain text lines for the word_count job
  * data/sample/sales.csv    - small sales table for the summary jobs
"""

from __future__ import annotations

import csv
import random

from framework.config import PROJECT_ROOT
from framework.logging_setup import get_logger

logger = get_logger("sample_data")

TEXT_DIR = PROJECT_ROOT / "data" / "sample" / "text"
SALES_CSV = PROJECT_ROOT / "data" / "sample" / "sales.csv"

WORDS = (
    "spark polars pandas data job warehouse parquet python framework streamlit "
    "table engine local run config make test pipeline analytics sample row column "
    "quick brown fox jumps over lazy dog pack my box with five dozen liquor jugs"
).split()

TEXT_FILENAMES = ["article_a.txt", "article_b.txt", "article_c.txt"]

REGIONS = ["north", "south", "east", "west"]
PRODUCTS = ["widget", "gadget", "gizmo", "doodad"]


def write_text_files() -> None:
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)
    for filename in TEXT_FILENAMES:
        path = TEXT_DIR / filename
        if path.exists():
            continue
        lines = [" ".join(rng.choice(WORDS) for _ in range(rng.randint(6, 14))) for _ in range(120)]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info("Sample text files ready in %s", TEXT_DIR)


def write_sales_csv() -> None:
    SALES_CSV.parent.mkdir(parents=True, exist_ok=True)
    if SALES_CSV.exists():
        logger.info("Sample sales file already exists: %s", SALES_CSV)
        return
    rng = random.Random(7)
    with open(SALES_CSV, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["order_id", "region", "product", "quantity", "revenue"])
        for i in range(1, 501):
            region = rng.choice(REGIONS)
            product = rng.choice(PRODUCTS)
            quantity = rng.randint(1, 10)
            unit = {"widget": 9.5, "gadget": 15.0, "gizmo": 24.0, "doodad": 3.75}[product]
            writer.writerow([i, region, product, quantity, round(quantity * unit, 2)])
    logger.info("Sample sales file ready: %s", SALES_CSV)


def main() -> None:
    write_text_files()
    write_sales_csv()


if __name__ == "__main__":
    main()
