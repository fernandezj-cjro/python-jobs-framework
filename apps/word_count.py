"""Example PySpark job: word count over the sample text files.

Entrypoint contract for ``engine: pyspark`` jobs::

    def run(spark, params) -> None

Config: configs/word_count.yaml
Run:    make run job=word_count
"""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from framework.logging_setup import get_logger
from framework.warehouse import write_spark

logger = get_logger("word_count")


def count_words(lines: DataFrame) -> DataFrame:
    return (
        lines.select(F.explode(F.split(F.col("value"), r"\s+")).alias("word"))
        .select(F.lower(F.regexp_replace(F.col("word"), r"[^a-zA-Z']", "")).alias("word"))
        .where(F.col("word") != "")
        .groupBy("word")
        .agg(F.count("*").alias("count"))
        .orderBy(F.col("count").desc(), F.col("word"))
    )


def run(spark, params: dict) -> None:
    input_path = params["input"]
    table = params["output"]

    lines = spark.read.text(input_path)
    counts = count_words(lines)

    write_spark(counts, table)
    top = counts.limit(int(params.get("show_top", 10)))
    logger.info("Top %s words in %s:", params.get("show_top", 10), input_path)
    for row in top.collect():
        logger.info("  %-20s %s", row["word"], row["count"])
    logger.info("Wrote table '%s' to the warehouse", table)
