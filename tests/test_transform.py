import pandas as pd

from etl_toolkit.transform import clean_columns, dedupe, fill_missing, normalize_dtypes


def test_clean_columns_snake_case():
    df = pd.DataFrame({"Order Number ": [1], "customer-ID": [2], "  Net Total  ": [3]})
    out = clean_columns(df)
    assert list(out.columns) == ["order_number", "customer_id", "net_total"]


def test_dedupe_keeps_first():
    df = pd.DataFrame({"id": [1, 1, 2], "v": ["a", "b", "c"]})
    out = dedupe(df, subset=["id"])
    assert len(out) == 2
    assert out.iloc[0]["v"] == "a"


def test_dedupe_sort_then_keep():
    df = pd.DataFrame({"id": [1, 1], "ts": ["2024-01-01", "2024-01-02"]})
    out = dedupe(df, subset=["id"], sort_by="ts", keep="last")
    assert out.iloc[0]["ts"] == "2024-01-02"


def test_normalize_dtypes_dates():
    df = pd.DataFrame({"created_at": ["2024-03-01", "2024-03-02"]})
    out = normalize_dtypes(df)
    assert str(out["created_at"].dtype).startswith("datetime64")


def test_fill_missing_zero():
    df = pd.DataFrame({"n": [1, None, 3]})
    out = fill_missing(df, strategy="zero")
    assert out["n"].tolist() == [1, 0, 3]
