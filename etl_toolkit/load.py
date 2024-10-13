"""Load helpers: get DataFrames out of memory and into storage."""

from __future__ import annotations

import logging
from typing import Iterable, Optional

import pandas as pd

log = logging.getLogger(__name__)


def to_csv(df: pd.DataFrame, path: str, index: bool = False, **kwargs) -> None:
    """Write a DataFrame to CSV (gzip if the path ends in .gz)."""
    df.to_csv(path, index=index, **kwargs)


def to_parquet(df: pd.DataFrame, path: str, index: bool = False, **kwargs) -> None:
    """Write a DataFrame to Parquet (requires pyarrow or fastparquet)."""
    df.to_parquet(path, index=index, **kwargs)


def to_postgres(
    df: pd.DataFrame,
    table: str,
    connection_url: str,
    if_exists: str = "append",
    chunksize: int = 10_000,
    upsert_key: Optional[str] = None,
) -> None:
    """Load a DataFrame into Postgres.

    ``upsert_key`` enables PostgreSQL ``ON CONFLICT DO UPDATE`` via a
    temp-table + merge, which avoids the row-by-row UPSERT trap.
    """
    from sqlalchemy import create_engine, text

    engine = create_engine(connection_url)
    try:
        if upsert_key is None:
            df.to_sql(table, engine, if_exists=if_exists, index=False, chunksize=chunksize)
            return

        staging = f"{table}_staging"
        with engine.begin() as conn:
            df.to_sql(staging, conn, if_exists="replace", index=False, chunksize=chunksize)
            cols = ", ".join(f'"{c}"' for c in df.columns)
            updates = ", ".join(
                f'"{c}" = EXCLUDED."{c}"' for c in df.columns if c != upsert_key
            )
            conn.execute(
                text(
                    f"""
                    INSERT INTO "{table}" ({cols})
                    SELECT {cols} FROM "{staging}"
                    ON CONFLICT ("{upsert_key}") DO UPDATE SET {updates}
                    """
                )
            )
            conn.execute(text(f'DROP TABLE "{staging}"'))
        log.info("upserted %d rows into %s", len(df), table)
    finally:
        engine.dispose()


def stream_to_postgres(
    chunks: Iterable[pd.DataFrame],
    table: str,
    connection_url: str,
    if_exists: str = "append",
    chunksize: int = 10_000,
) -> int:
    """Load a stream of DataFrames into Postgres, returning total rows written."""
    total = 0
    first = True
    for chunk in chunks:
        to_postgres(
            chunk,
            table,
            connection_url,
            if_exists="replace" if first and if_exists == "replace" else "append",
            chunksize=chunksize,
        )
        total += len(chunk)
        first = False
    return total
