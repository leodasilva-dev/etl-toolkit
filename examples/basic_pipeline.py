"""Example: clean a raw orders export and load it into Postgres.

Usage:
    pip install -e .[postgres]
    python examples/basic_pipeline.py
"""

import os

import pandas as pd

from etl_toolkit.extract import read_csv
from etl_toolkit.load import to_postgres
from etl_toolkit.pipeline import Pipeline
from etl_toolkit.transform import clean_columns, dedupe, normalize_dtypes

DB_URL = os.environ.get(
    "DATABASE_URL", "postgresql://localhost:5432/warehouse"
)


def main() -> None:
    p = Pipeline("orders_daily")
    p.step("extract", lambda df: read_csv("data/orders_export.csv"))
    p.step("clean", lambda df: clean_columns(df))
    p.step("dtypes", lambda df: normalize_dtypes(df, date_columns=["order_date"]))
    p.step("dedupe", lambda df: dedupe(df, subset=["order_id"]))
    p.step(
        "load",
        lambda df: to_postgres(
            df, "orders", DB_URL, upsert_key="order_id", if_exists="append"
        ),
    )

    _, report = p.run(pd.DataFrame())
    print(report.summary())


if __name__ == "__main__":
    main()
