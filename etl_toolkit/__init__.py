"""etl-toolkit: small helpers for pandas-based ETL pipelines."""

__version__ = "0.4.2"

from etl_toolkit.extract import read_api, read_csv, read_sql
from etl_toolkit.load import to_csv, to_parquet, to_postgres
from etl_toolkit.pipeline import Pipeline
from etl_toolkit.transform import clean_columns, dedupe, normalize_dtypes

__all__ = [
    "read_api",
    "read_csv",
    "read_sql",
    "to_csv",
    "to_parquet",
    "to_postgres",
    "Pipeline",
    "clean_columns",
    "dedupe",
    "normalize_dtypes",
    "__version__",
]
