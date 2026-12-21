"""Checks the three raw CSVs before loading. Returns a list of human-readable problems (empty = clean)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import config as C


def read_raw(raw_dir: Path) -> dict[str, pd.DataFrame]:
    return {
        "accounts": pd.read_csv(raw_dir / "accounts.csv", dtype={"account_id": str}),
        "account_months": pd.read_csv(raw_dir / "account_months.csv", dtype={"account_id": str}),
        "cancellations": pd.read_csv(raw_dir / "cancellations.csv", dtype={"account_id": str}),
    }


def validate_frames(acc: pd.DataFrame, am: pd.DataFrame, can: pd.DataFrame, as_of) -> list[str]:
    issues: list[str] = []
    as_of = pd.Timestamp(as_of)
    for name, df in [("accounts", acc), ("account_months", am), ("cancellations", can)]:
        n_missing = int(df.isna().sum().sum())
        if n_missing:
            issues.append(f"{name}: {n_missing} missing values")
    if acc.account_id.duplicated().any():
        issues.append(f"accounts: {int(acc.account_id.duplicated().sum())} duplicate account_id")
    if am.duplicated(["account_id", "month"]).any():
        issues.append(f"account_months: {int(am.duplicated(['account_id', 'month']).sum())} duplicate (account_id, month)")
    if can.account_id.duplicated().any():
        issues.append(f"cancellations: {int(can.account_id.duplicated().sum())} accounts cancelled twice")
    bad_plan = ~acc.plan.isin(list(C.PLANS))
    if bad_plan.any():
        issues.append(f"accounts: {int(bad_plan.sum())} invalid plan")
    bad_ch = ~acc.channel.isin(C.CHANNELS)
    if bad_ch.any():
        issues.append(f"accounts: {int(bad_ch.sum())} invalid channel")
    bad_reason = ~can.reason.isin(C.REASONS)
    if bad_reason.any():
        issues.append(f"cancellations: {int(bad_reason.sum())} invalid reason")
    if (am[["logins", "support_tickets", "mrr"]] < 0).any().any():
        issues.append("account_months: negative logins/tickets/mrr")

    signup = pd.to_datetime(acc.set_index("account_id").signup_date, errors="coerce")
    if signup.isna().any() or (signup > as_of).any():
        issues.append("accounts: unparseable or future signup_date")
    months = pd.to_datetime(am.month, errors="coerce")
    if months.isna().any() or (months.dt.day != 1).any():
        issues.append("account_months: month must be the first day of a month")
    orphan = ~am.account_id.isin(acc.account_id)
    if orphan.any():
        issues.append(f"account_months: {int(orphan.sum())} rows for unknown accounts")
    if (~can.account_id.isin(acc.account_id)).any():
        issues.append("cancellations: unknown account_id")
    if issues:
        return issues

    # structural checks: contiguous months from signup month, tenure consistent, rows stop at cancellation
    s_month = signup.dt.to_period("M").dt.to_timestamp()
    exp_month = s_month.reindex(am.account_id).to_numpy().astype("datetime64[M]") + am.tenure_month.to_numpy()
    if (exp_month != months.to_numpy().astype("datetime64[M]")).any():
        issues.append("account_months: month does not equal signup month + tenure_month (gap or wrong tenure)")
    cnt = am.groupby("account_id").tenure_month.agg(["count", "max"])
    if ((cnt["count"] != cnt["max"] + 1).any()):
        issues.append("account_months: gap in an account's monthly rows (missing customer-month)")
    if (months > as_of).any():
        issues.append("account_months: rows after the as-of date")
    flagged = set(am.loc[am.cancel_requested == 1, "account_id"])
    if flagged != set(can.account_id):
        issues.append("cancel_requested flags do not match cancellations.csv")
    last = am.sort_values("tenure_month").groupby("account_id").tail(1)
    after_cancel = am.merge(am.loc[am.cancel_requested == 1, ["account_id", "tenure_month"]],
                            on="account_id", suffixes=("", "_c"))
    if (after_cancel.tenure_month > after_cancel.tenure_month_c).any():
        issues.append("account_months: activity after the cancellation month")
    alive = last[last.cancel_requested == 0]
    if (pd.to_datetime(alive.month).dt.to_period("M") != as_of.to_period("M")).any():
        issues.append("account_months: non-cancelled account stops before the as-of month")
    cd = pd.to_datetime(can.set_index("account_id").cancel_date, errors="coerce")
    cm = am.loc[am.cancel_requested == 1].set_index("account_id").month
    if (cd.dt.to_period("M") != pd.to_datetime(cm.reindex(cd.index)).dt.to_period("M")).any():
        issues.append("cancellations: cancel_date is not in the flagged cancel month")
    if (cd < signup.reindex(cd.index)).any():
        issues.append("cancellations: cancel_date before signup_date")
    return issues


def validate_dir(raw_dir: Path) -> list[str]:
    f = read_raw(raw_dir)
    as_of = (raw_dir / "AS_OF.txt").read_text().strip()
    return validate_frames(f["accounts"], f["account_months"], f["cancellations"], as_of)
