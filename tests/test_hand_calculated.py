"""Known answers computed by hand from tests/fixtures (10 accounts, as-of 2025-04-15, so April 2025 is incomplete).
See docs/fixture_walkthrough.md for the derivations."""
from datetime import date

import pandas as pd

from churnlab import db
from churnlab import config as C
from churnlab.survival import survival_from_hazard


def q(con, name):
    return db.run_question(con, C.SQL_DIR / "questions" / f"{name}.sql")


def test_last_complete_month():
    assert C.last_complete_month(date(2025, 4, 15)) == date(2025, 3, 1)
    assert C.last_complete_month(date(2025, 3, 31)) == date(2025, 3, 1)


def test_known_cohort_retention(con):
    r = q(con, "q01_cohort_retention")
    r["cohort_month"] = r.cohort_month.astype(str)
    jan = r[r.cohort_month == "2025-01-01"].set_index("month_offset")
    assert jan.cohort_size.iloc[0] == 4
    assert jan.retained.to_dict() == {0: 4, 1: 3, 2: 2}          # A4 gone after Jan, A2 after Feb
    assert jan.retention_rate.to_dict() == {0: 1.0, 1: 0.75, 2: 0.5}
    feb = r[r.cohort_month == "2025-02-01"].set_index("month_offset")
    assert feb.retained.to_dict() == {0: 3, 1: 3}                # A6 cancels in March but is still active in March


def test_incomplete_month_excluded(con):
    r = q(con, "q01_cohort_retention")
    assert "2025-04-01" not in set(r.cohort_month.astype(str))   # April cohort (A10) excluded
    assert r.month_offset.max() == 2                              # Jan cohort: Jan, Feb, Mar only
    m = q(con, "q02_monthly_churn")
    assert list(m.month.astype(str)) == ["2025-01-01", "2025-02-01", "2025-03-01"]


def test_monthly_churn_denominator(con):
    m = q(con, "q02_monthly_churn").set_index(q(con, "q02_monthly_churn").month.astype(str))
    assert m.loc["2025-02-01", ["active_at_start", "churned_from_start"]].tolist() == [3, 1]
    assert m.loc["2025-02-01", "churn_rate"] == 0.3333
    assert m.loc["2025-03-01", ["active_at_start", "churned_from_start", "same_month_churn"]].tolist() == [5, 2, 1]
    assert m.loc["2025-03-01", "churn_rate"] == 0.4
    assert m.loc["2025-01-01", "same_month_churn"] == 1 and pd.isna(m.loc["2025-01-01", "churn_rate"])


def test_hazard_and_survival(con):
    h = q(con, "q03_hazard_by_tenure")
    a = h[(h.segment == "all")].set_index("tenure_month")
    assert a.at_risk.tolist() == [9, 6, 2] and a.cancels.tolist() == [2, 2, 1]
    s = survival_from_hazard(h[h.segment == "all"]).set_index("month").survival
    assert abs(s[1] - 7 / 9) < 1e-9 and abs(s[2] - 7 / 9 * 4 / 6) < 1e-9 and abs(s[3] - 7 / 9 * 4 / 6 * 1 / 2) < 1e-9


def test_segment_retention_only_uses_observable_accounts(con):
    r = q(con, "q04_retention_by_segment")
    assert r.empty            # no cohort has month +3 fully observed in this fixture


def test_reasons_and_tenure(con):
    r = q(con, "q05_churn_reasons")
    assert r.cancellations.sum() == 5 and set(r.reason) == {"price"}
    t = q(con, "q06_tenure_distribution").set_index(["status", "tenure_bucket"])
    assert t.loc[("churned", "0-2"), "accounts"] == 5      # A2,A3,A4,A6,A9
    assert t.loc[("active_censored", "0-2"), "accounts"] == 4     # A1 (month 2), A5, A7 (month 1), A8 (month 0)
