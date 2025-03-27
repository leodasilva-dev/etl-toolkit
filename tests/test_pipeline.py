import pandas as pd

from etl_toolkit.pipeline import Pipeline


def test_pipeline_steps_run_in_order():
    p = Pipeline("t")
    calls = []

    def s1(df):
        calls.append("s1")
        return df.assign(x=1)

    def s2(df):
        calls.append("s2")
        return df.assign(y=df["x"] + 1)

    out, report = p.step("one", s1).step("two", s2).run(pd.DataFrame({"k": [1, 2]}))
    assert calls == ["s1", "s2"]
    assert out["y"].tolist() == [2, 3]
    assert len(report.steps) == 2
    assert report.steps[0].rows_in == 2 and report.steps[0].rows_out == 2


def test_pipeline_short_circuit_on_non_df():
    p = Pipeline("t")
    p.step("bad", lambda df: None)
    try:
        p.run(pd.DataFrame({"a": [1]}))
    except TypeError as exc:
        assert "did not return a DataFrame" in str(exc)
    else:
        raise AssertionError("expected TypeError")


def test_pipeline_report_summary():
    p = Pipeline("t")
    out, report = p.step("pass", lambda df: df).run(pd.DataFrame({"a": [1, 2]}))
    assert "finished" in report.summary()
    assert "pass" in report.summary()
