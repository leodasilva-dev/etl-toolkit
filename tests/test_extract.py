import pandas as pd
import pytest

from etl_toolkit.extract import read_csv


def test_read_csv_utf8(tmp_path):
    p = tmp_path / "ok.csv"
    p.write_text("a,b\n1,2\n3,4\n", encoding="utf-8")
    df = read_csv(str(p))
    assert list(df.columns) == ["a", "b"]
    assert len(df) == 2


def test_read_csv_encoding_fallback(tmp_path):
    p = tmp_path / "latin.csv"
    p.write_bytes("name,note\nJos\u00e9,cr\u00e8me\n".encode("latin-1"))
    df = read_csv(str(p))
    assert df.iloc[0]["name"] == "Jos\u00e9"


def test_read_csv_chunks(tmp_path):
    p = tmp_path / "big.csv"
    p.write_text("a,b\n" + "".join(f"{i},{i}\n" for i in range(250)), encoding="utf-8")
    chunks = list(read_csv(str(p), chunksize=100))
    assert len(chunks) == 3
    assert sum(len(c) for c in chunks) == 250


def test_read_csv_missing_file_raises(tmp_path):
    with pytest.raises((FileNotFoundError, ValueError)):
        read_csv(str(tmp_path / "nope.csv"))
