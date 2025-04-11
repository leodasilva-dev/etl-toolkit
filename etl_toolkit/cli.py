"""Command-line entry point for quick ETL runs."""

from __future__ import annotations

import logging
import sys
from typing import Optional

import click
import pandas as pd

from etl_toolkit.extract import read_csv
from etl_toolkit.load import to_csv, to_parquet
from etl_toolkit.transform import clean_columns, dedupe, normalize_dtypes


@click.group()
@click.option("-v", "--verbose", count=True, help="Increase log verbosity.")
@click.version_option(package_name="etl-toolkit")
def main(verbose: int) -> None:
    level = logging.WARNING
    if verbose == 1:
        level = logging.INFO
    elif verbose >= 2:
        level = logging.DEBUG
    logging.basicConfig(level=level, format="%(levelname)s %(name)s: %(message)s")


@main.command()
@click.option("--extract", required=True, type=click.Path(exists=True), help="Input CSV.")
@click.option("--load", required=True, type=click.Path(), help="Output path (.csv, .csv.gz, .parquet).")
@click.option("--dedupe/--no-dedupe", default=True, help="Drop duplicate rows.")
@click.option("--dedupe-on", default=None, help="Columns to dedupe on (comma separated).")
@click.option("--encoding", default=None, help="Force input encoding.")
def run(extract: str, load: str, dedupe: bool, dedupe_on: Optional[str], encoding: Optional[str]) -> None:
    """Extract a CSV, clean it, and write the result."""
    df = read_csv(extract, encoding=encoding)
    click.echo(f"read {len(df):,} rows x {len(df.columns)} cols from {extract}")

    df = clean_columns(df)
    df = normalize_dtypes(df)

    subset = dedupe_on.split(",") if dedupe_on else None
    before = len(df)
    if dedupe:
        df = dedupe(df, subset=subset)
        click.echo(f"dedupe removed {before - len(df):,} rows")

    if load.endswith(".parquet"):
        to_parquet(df, load)
    else:
        to_csv(df, load)
    click.echo(f"wrote {len(df):,} rows to {load}")


if __name__ == "__main__":
    sys.exit(main())
