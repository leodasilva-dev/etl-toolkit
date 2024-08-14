"""Extraction helpers: CSV, SQL, and JSON APIs."""

from __future__ import annotations

import io
import json
import logging
import time
from typing import Any, Iterable, Optional, Union

import pandas as pd

log = logging.getLogger(__name__)

# Encodings to try in order when pandas can't decode a file.
ENCODING_FALLBACKS = ("utf-8", "latin-1", "cp1252", "utf-16")


def read_csv(
    path: str,
    encoding: Optional[str] = None,
    chunksize: Optional[int] = None,
    **kwargs: Any,
) -> Union[pd.DataFrame, Iterable[pd.DataFrame]]:
    """Read a CSV, falling back through common encodings on decode errors.

    Pass ``chunksize`` to stream the file in chunks instead of loading it
    all into memory.
    """
    encodings = [encoding] if encoding else list(ENCODING_FALLBACKS)
    last_err: Optional[Exception] = None
    for enc in encodings:
        try:
            log.debug("trying encoding %s for %s", enc, path)
            if chunksize:
                return pd.read_csv(path, encoding=enc, chunksize=chunksize, **kwargs)
            return pd.read_csv(path, encoding=enc, **kwargs)
        except UnicodeDecodeError as exc:
            last_err = exc
            log.warning("encoding %s failed for %s: %s", enc, path, exc)
    raise last_err or ValueError(f"could not read {path}")


def read_sql(
    query: str,
    connection_url: str,
    params: Optional[dict] = None,
    chunksize: int = 100_000,
) -> Iterable[pd.DataFrame]:
    """Read a SQL query into DataFrames in chunks.

    Yields one DataFrame per chunk so wide or long tables don't blow up
    memory on the extract side.
    """
    from sqlalchemy import create_engine

    engine = create_engine(connection_url)
    try:
        for chunk in pd.read_sql_query(
            query, engine, params=params, chunksize=chunksize
        ):
            yield chunk
    finally:
        engine.dispose()


def read_api(
    url: str,
    headers: Optional[dict] = None,
    params: Optional[dict] = None,
    retries: int = 3,
    backoff: float = 1.5,
    timeout: float = 30.0,
) -> pd.DataFrame:
    """Fetch a JSON endpoint (optionally paginated with ``?page=``) into a DataFrame.

    Supports two common pagination shapes:
    - list at the top level, optionally wrapped in ``{"results": [...]}``
    - ``next``/``previous`` links (DRF-style) via the ``next`` key

    Retries with exponential backoff on 5xx and connection errors.
    """
    import urllib.error
    import urllib.parse
    import urllib.request

    def _fetch(page: Optional[int]) -> dict:
        q = dict(params or {})
        if page is not None:
            q["page"] = page
        url_with_q = url
        if q:
            url_with_q = f"{url}?{urllib.parse.urlencode(q)}"
        req = urllib.request.Request(url_with_q, headers=headers or {})
        attempt = 0
        while True:
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
                attempt += 1
                if attempt > retries:
                    raise
                wait = backoff ** attempt
                log.warning("api call failed (%s), retrying in %.1fs", exc, wait)
                time.sleep(wait)

    first = _fetch(1)
    if isinstance(first, dict) and "results" in first:
        rows: list = list(first["results"])
        nxt = first.get("next")
        while nxt:
            parsed = urllib.parse.urlparse(nxt)
            page = urllib.parse.parse_qs(parsed.query).get("page", [None])[0]
            chunk = _fetch(int(page) if page else None)
            rows.extend(chunk.get("results", chunk if isinstance(chunk, list) else []))
            nxt = chunk.get("next") if isinstance(chunk, dict) else None
        return pd.DataFrame(rows)
    if isinstance(first, list):
        return pd.DataFrame(first)
    if isinstance(first, dict):
        # single object response
        return pd.DataFrame([first])
    raise ValueError(f"unexpected API response shape from {url}")


def read_json_lines(path: str, chunksize: int = 50_000) -> Iterable[pd.DataFrame]:
    """Stream newline-delimited JSON into DataFrames in chunks."""
    buf: list[dict] = []
    with io.open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            buf.append(json.loads(line))
            if len(buf) >= chunksize:
                yield pd.DataFrame(buf)
                buf = []
    if buf:
        yield pd.DataFrame(buf)
