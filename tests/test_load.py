import pandas as pd

from etl_toolkit.load import to_csv, to_postgres


def test_to_csv_roundtrip(tmp_path):
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    p = tmp_path / "out.csv"
    to_csv(df, str(p))
    back = pd.read_csv(p)
    assert back["a"].tolist() == [1, 2]


def test_to_postgres_sqlite_backend(tmp_path):
    import sqlalchemy as sa

    url = f"sqlite:///{tmp_path / 'db.sqlite'}"
    df = pd.DataFrame({"id": [1, 2, 3], "name": ["a", "b", "c"]})
    to_postgres(df, "items", url)
    engine = sa.create_engine(url)
    with engine.connect() as conn:
        rows = conn.execute(sa.text("SELECT count(*) FROM items")).scalar()
    assert rows == 3


def test_to_postgres_upsert(tmp_path):
    import sqlalchemy as sa

    url = f"sqlite:///{tmp_path / 'db2.sqlite'}"
    first = pd.DataFrame({"id": [1, 2], "name": ["a", "b"]})
    to_postgres(first, "items", url)
    update = pd.DataFrame({"id": [2, 3], "name": ["B", "c"]})
    to_postgres(update, "items", url, upsert_key="id")

    engine = sa.create_engine(url)
    with engine.connect() as conn:
        rows = dict(conn.execute(sa.text("SELECT id, name FROM items")).all())
    assert rows == {1: "a", 2: "B", 3: "c"}
