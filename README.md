# etl-toolkit

Small helpers I keep reaching for when I build pandas-based ETL pipelines for
client work. Not a framework — just the boring, reusable bits: reading files
and databases without losing my mind over encodings, cleaning column names,
and loading into Postgres without a 400-line insert loop.

## What's inside

| Module | What it does |
| --- | --- |
| `etl_toolkit.extract` | CSV reading with encoding fallbacks, chunked SQL reads, JSON API pulls with retry |
| `etl_toolkit.transform` | Column name cleanup, dtype normalization, dedupe, null handling |
| `etl_toolkit.load` | Chunked/batched loads to CSV, Parquet, and Postgres (upsert support) |
| `etl_toolkit.pipeline` | A small `Pipeline` class to chain steps and log row counts as you go |
| `etl_toolkit.cli` | `etl-toolkit` CLI for quick extract → transform → load runs |

## Quick start

```python
from etl_toolkit.pipeline import Pipeline
from etl_toolkit.extract import read_csv
from etl_toolkit.transform import clean_columns
from etl_toolkit.load import to_postgres

p = Pipeline("orders")
p.step("extract", lambda: read_csv("data/orders_2024.csv"))
p.step("clean", lambda df: clean_columns(df, snake_case=True))
p.step("load", lambda df: to_postgres(df, "orders", connection_url))

report = p.run()
print(report)
```

## CLI

```bash
# Extract a CSV, clean it, write Parquet
etl-toolkit run --extract data/raw.csv --transform config.yaml --load output/clean.parquet
```

## Notes

- Requires Python 3.9+. Tested against pandas 1.5–2.x and SQLAlchemy 2.x.
- Postgres loading needs `psycopg2-binary` (install with `pip install etl-toolkit[postgres]`).
- The pipeline logs a row-count checkpoint after every step, which has saved me
  more than once when a transform silently dropped rows.

## License

MIT
