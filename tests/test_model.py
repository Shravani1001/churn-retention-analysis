"""Leakage and split guards for the logistic baseline (run on the small fixture and on the full synthetic set)."""
import pandas as pd

from churnlab import model


def test_features_exclude_cancellation_derived_columns():
    assert not model.FORBIDDEN & set(model.CAT + model.NUM)


def test_fixture_feature_rows_follow_rules(con):
    df = model.features(con)
    # label month must be fully observed (<= March 2025) so features are from Jan/Feb only
    assert df.label_month.max() <= pd.Timestamp("2025-03-01")
    assert (df.month < df.label_month).all()
    assert set(df.churn_next_month) <= {0, 1}
    # A4 and A9 cancel in their signup month, so they never appear as a feature row
    assert not df.account_id.isin(["A4", "A9"]).any()
    # A2: Jan features, cancels in Feb -> label 1 ; A1 Jan -> label 0
    r = df.set_index(["account_id", "month"]).churn_next_month
    assert r[("A2", pd.Timestamp("2025-01-01"))] == 1 and r[("A1", pd.Timestamp("2025-01-01"))] == 0


def test_split_is_chronological(con):
    df = model.features(con)
    tr, va, te = model.split(df, "2025-02-01", "2025-02-01")
    assert len(tr) and len(te) and va.empty
    assert tr.label_month.max() < te.label_month.min()
