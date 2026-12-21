"""Deterministic synthetic data generator. ALL RECORDS ARE SIMULATED.

Planted structure (so the analysis has something real to find, and so the README can be honest about it):
* churn hazard is higher on the basic plan and lower on premium;
* partner_promo accounts (and 20% of paid_search) get 50% off for 3 months; their hazard jumps in tenure month 3;
* a hidden 'engagement' score lowers churn AND raises logins. Logins therefore correlate with churn without
  causing it in the generator. This is deliberate: it is the correlation-vs-cause trap the report warns about;
* hazard falls with tenure; a small constant involuntary (payment_failed) hazard.
"""
from __future__ import annotations

import csv
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from . import config as C

PLAN_P = [0.50, 0.35, 0.15]
PLAN_HAZ = {"basic": 1.25, "standard": 1.0, "premium": 0.75}
CHANNEL_P = [0.35, 0.30, 0.15, 0.20]
CHANNEL_ENG = {"organic": 0.0, "paid_search": -0.25, "referral": 0.35, "partner_promo": -0.15}


def _cancel_reason(rng, cliff: bool, eng: float) -> str:
    w = np.array([0.22, 0.25, 0.20, 0.13, 0.20])
    if cliff:
        w[0] += 0.45            # price
    if eng < -0.5:
        w[1] += 0.30            # not_using
    w = w / w.sum()
    return str(rng.choice(C.REASONS[:5], p=w))


def generate(out_dir: Path = C.RAW_DIR, n_accounts: int = C.N_ACCOUNTS, seed: int = C.SEED,
             as_of: date = C.AS_OF) -> dict[str, int]:
    rng = np.random.default_rng(seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    n_days = (as_of - C.SIGNUP_START).days + 1
    w = 1 + 0.4 * np.arange(n_days) / n_days            # signups grow ~40% over the window
    days = np.sort(rng.choice(n_days, size=n_accounts, p=w / w.sum()))
    as_of_month = C.month_start(as_of)

    accounts, months, cancels = [], [], []
    for i, d in enumerate(days, start=1):
        aid = f"A{i:05d}"
        signup = C.SIGNUP_START + timedelta(days=int(d))
        plan = str(rng.choice(list(C.PLANS), p=PLAN_P))
        channel = str(rng.choice(C.CHANNELS, p=CHANNEL_P))
        promo = channel == "partner_promo" or (channel == "paid_search" and rng.random() < 0.2)
        eng = rng.normal(0, 1) + CHANNEL_ENG[channel]
        price = C.PLANS[plan]
        accounts.append([aid, signup.isoformat(), plan, f"{price:.2f}", channel, int(promo)])

        start = C.month_start(signup)
        t = 0
        while True:
            m = C.add_months(start, t)
            if m > as_of_month:
                break
            logins = int(rng.poisson(max(0.3, 7.0 * np.exp(0.45 * eng + rng.normal(0, 0.35)))))
            tickets = int(rng.poisson(0.12 + (0.08 if plan == "premium" else 0.0)))
            mrr = price * (C.PROMO_DISCOUNT if promo and t < C.PROMO_MONTHS else 1.0)
            tenure_f = 1.25 if t <= 2 else 1.0 / (1 + 0.05 * (t - 2))
            cliff = promo and t == C.PROMO_MONTHS
            hz = 0.040 * PLAN_HAZ[plan] * np.exp(-0.55 * eng) * tenure_f * (2.8 if cliff else 1.0)
            hz = min(hz, 0.9)
            invol = rng.random() < 0.006
            vol = rng.random() < hz
            cancel = invol or vol
            if cancel:
                lo = signup if t == 0 else m
                hi = min(C.add_months(m, 1) - timedelta(days=1), as_of)
                if hi < lo:
                    cancel = False
            months.append([aid, m.isoformat(), t, f"{mrr:.2f}", logins, tickets, int(cancel)])
            if cancel:
                cd = lo + timedelta(days=int(rng.integers(0, (hi - lo).days + 1)))
                reason = "payment_failed" if invol else _cancel_reason(rng, cliff, eng)
                cancels.append([aid, cd.isoformat(), reason, "involuntary" if invol else "voluntary"])
                break
            t += 1

    _write(out_dir / "accounts.csv",
           ["account_id", "signup_date", "plan", "monthly_price", "channel", "promo_first_3m"], accounts)
    _write(out_dir / "account_months.csv",
           ["account_id", "month", "tenure_month", "mrr", "logins", "support_tickets", "cancel_requested"], months)
    _write(out_dir / "cancellations.csv", ["account_id", "cancel_date", "reason", "churn_type"], cancels)
    (out_dir / "AS_OF.txt").write_text(as_of.isoformat() + "\n")
    return {"accounts": len(accounts), "account_months": len(months), "cancellations": len(cancels)}


def _write(path: Path, header: list[str], rows: list[list]) -> None:
    with path.open("w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(header)
        wr.writerows(rows)
