"""Survival curve from the life-table hazards produced by q03 (right-censoring handled via the at-risk counts)."""
from __future__ import annotations

import pandas as pd


def survival_from_hazard(hz: pd.DataFrame) -> pd.DataFrame:
    """hz: columns segment, value, tenure_month, at_risk, cancels, hazard (one segment/value or many).
    Returns S(k) = P(still active at the start of tenure month k) for k = 0 .. max_tenure + 1."""
    out = []
    for (seg, val), g in hz.sort_values("tenure_month").groupby(["segment", "value"], sort=False):
        s = 1.0
        out.append((seg, val, 0, 1.0, int(g.at_risk.iloc[0])))
        for row in g.itertuples():
            s *= 1 - row.cancels / row.at_risk
            out.append((seg, val, row.tenure_month + 1, s, int(row.at_risk)))
    return pd.DataFrame(out, columns=["segment", "value", "month", "survival", "at_risk_prev_month"])
