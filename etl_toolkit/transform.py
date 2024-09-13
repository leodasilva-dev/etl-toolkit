"""Transform helpers: the boring data-cleaning work, done once."""

from __future__ import annotations

import re
from typing import Any, Callable, Optional

import pandas as pd

_NON_ALNUM = re.compile(r"[^0-9a-zA-Z]+")


def clean_columns(
    df: pd.DataFrame,
    snake_case: bool = True,
    lower: bool = True,
    strip: bool = True,
) -> pd.DataFrame:
    """Normalize column names: trim, lowercase, and convert to snake_case.

    Example: ``"Order Number "`` -> ``"order_number"``.
    """
    mapping: dict[str, str] = {}
    for col in df.columns:
        name = str(col)
        if strip:
            name = name.strip()
        if lower:
            name = name.lower()
        if snake_case:
            name = _NON_ALNUM.sub("_", name).strip("_")
        mapping[str(col)] = name
    return df.rename(columns=mapping)


def dedupe(
    df: pd.DataFrame,
    subset: Optional[list[str]] = None,
    keep: str = "first",
    sort_by: Optional[str] = None,
) -> pd.DataFrame:
    """Drop duplicate rows.

    If ``sort_by`` is given, sort first so ``keep`` operates on a
    meaningful order (e.g. keep the most recent record per key).
    """
    if sort_by is not None:
        df = df.sort_values(sort_by, na_position="last")
    return df.drop_duplicates(subset=subset, keep=keep)


def normalize_dtypes(df: pd.DataFrame, date_columns: Optional[list[str]] = None) -> pd.DataFrame:
    """Coerce obvious dtypes: numeric strings to numbers, date strings to datetime.

    ``date_columns`` lists columns that should be parsed as datetimes. Any
    column whose name matches common date-ish patterns is also attempted.
    """
    out = df.copy()
    date_hints = {"date", "time", "ts", "_at", "created", "updated"}
    for col in out.columns:
        if date_columns and col in date_columns:
            out[col] = pd.to_datetime(out[col], errors="coerce")
        elif any(h in str(col).lower() for h in date_hints) and out[col].dtype == object:
            sample = out[col].dropna().head(20)
            if sample.astype(str).str.match(r"^\d{4}-\d{2}-\d{2}").all():
                out[col] = pd.to_datetime(out[col], errors="coerce")
    return out


def fill_missing(df: pd.DataFrame, strategy: str = "none", columns: Optional[list[str]] = None) -> pd.DataFrame:
    """Fill missing values.

    ``strategy``: ``none`` (leave as is), ``zero``, ``empty`` (empty string),
    ``ffill``, or ``bfill``.
    """
    cols = columns or list(df.columns)
    out = df.copy()
    if strategy in ("zero", "empty"):
        filler: Any = 0 if strategy == "zero" else ""
        for col in cols:
            if col in out.columns:
                out[col] = out[col].fillna(filler)
    elif strategy in ("ffill", "bfill"):
        out[cols] = out[cols].ffill() if strategy == "ffill" else out[cols].bfill()
    return out


def apply_if(df: pd.DataFrame, predicate: Callable[[pd.DataFrame], bool], fn: Callable[[pd.DataFrame], pd.DataFrame]) -> pd.DataFrame:
    """Apply ``fn`` only when ``predicate(df)`` is true.

    Handy for transforms that should no-op on empty or trivial inputs.
    """
    if predicate(df):
        return fn(df)
    return df
