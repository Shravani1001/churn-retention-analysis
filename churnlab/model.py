"""Interpretable logistic baseline for 'will this account cancel next month?', built AFTER the descriptive work.

* chronological split: train on label months up to TRAIN_END, choose the threshold on a later validation window,
  report once on the final test window (never seen during fitting or threshold choice);
* features are all known at the end of the month before the label month (see sql/model_features.sql);
* compared with trivial baselines; we report precision / recall / F1 / average precision and the class balance.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from . import config as C

CAT = ["plan", "channel"]
NUM = ["promo", "promo_ends_next_month", "tenure_month", "logins", "logins_change", "tickets_last_2m"]
FORBIDDEN = {"cancel_date", "reason", "churn_type", "cancel_requested"}   # cancellation-derived: never features


def features(con) -> pd.DataFrame:
    df = con.execute((C.SQL_DIR / "model_features.sql").read_text()).df()
    df["label_month"] = pd.to_datetime(df.label_month)
    return df


def split(df: pd.DataFrame, train_end="2025-03-01", valid_end="2025-06-01"):
    lm = df.label_month
    return (df[lm <= train_end], df[(lm > train_end) & (lm <= valid_end)], df[lm > valid_end])


def _scores(y, pred, prob=None) -> dict:
    d = {"precision": round(float(precision_score(y, pred, zero_division=0)), 4),
         "recall": round(float(recall_score(y, pred, zero_division=0)), 4),
         "f1": round(float(f1_score(y, pred, zero_division=0)), 4),
         "flagged_share": round(float(np.mean(pred)), 4)}
    if prob is not None:
        d["average_precision"] = round(float(average_precision_score(y, prob)), 4)
    return d


def _best_threshold(y, score, grid) -> float:
    f1s = [f1_score(y, score >= t, zero_division=0) for t in grid]
    return float(grid[int(np.argmax(f1s))])


def run(con, out_dir: Path = C.MODEL_DIR) -> dict:
    df = features(con)
    assert not FORBIDDEN & set(CAT + NUM)
    tr, va, te = split(df)
    pipe = Pipeline([
        ("prep", ColumnTransformer([("cat", OneHotEncoder(drop="first"), CAT), ("num", StandardScaler(), NUM)])),
        ("lr", LogisticRegression(max_iter=1000, class_weight="balanced")),
    ])
    pipe.fit(tr[CAT + NUM], tr.churn_next_month)
    p_va = pipe.predict_proba(va[CAT + NUM])[:, 1]
    thr = _best_threshold(va.churn_next_month, p_va, np.round(np.arange(0.30, 0.96, 0.01), 2))
    p_te = pipe.predict_proba(te[CAT + NUM])[:, 1]
    y = te.churn_next_month.to_numpy()

    # rule baseline: "low logins this month", cut-off chosen on the validation window the same way
    login_cut = _best_threshold(va.churn_next_month, -va.logins.to_numpy(), -np.arange(0, 15)) * -1
    rng = np.random.default_rng(C.SEED)
    base_rate_train = float(tr.churn_next_month.mean())
    res = {
        "windows": {k: {"label_months": f"{d.label_month.min():%Y-%m} to {d.label_month.max():%Y-%m}",
                        "rows": int(len(d)), "positives": int(d.churn_next_month.sum()),
                        "positive_rate": round(float(d.churn_next_month.mean()), 4)}
                    for k, d in [("train", tr), ("validation", va), ("test", te)]},
        "threshold_from_validation": thr,
        "test": {
            "logistic_regression": _scores(y, p_te >= thr, p_te),
            "always_churn": _scores(y, np.ones_like(y)),
            "never_churn": _scores(y, np.zeros_like(y)),
            "random_at_train_base_rate": _scores(y, rng.random(len(y)) < base_rate_train),
            f"rule_logins_le_{int(login_cut)}": _scores(y, te.logins.to_numpy() <= login_cut),
        },
        "features": CAT + NUM,
    }
    names = pipe.named_steps["prep"].get_feature_names_out()
    coefs = pd.DataFrame({"feature": names, "coef_std": pipe.named_steps["lr"].coef_[0]})
    coefs["odds_ratio"] = np.exp(coefs.coef_std)
    coefs = coefs.sort_values("coef_std", key=abs, ascending=False).round(4)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps(res, indent=2) + "\n")
    coefs.to_csv(out_dir / "coefficients.csv", index=False)
    res["coefficients"] = coefs
    return res
