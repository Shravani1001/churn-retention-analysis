"""Build reports/analysis_report.md and .html from the saved outputs, so every number is traceable to a run."""
from __future__ import annotations

import html
import json

import pandas as pd

from . import config as C


def build() -> None:
    o = C.OUT_DIR
    q2 = pd.read_csv(o / "q02_monthly_churn.csv")
    q3 = pd.read_csv(o / "q03_hazard_by_tenure.csv")
    q4 = pd.read_csv(o / "q04_retention_by_segment.csv")
    q5 = pd.read_csv(o / "q05_churn_reasons.csv")
    q6 = pd.read_csv(o / "q06_tenure_distribution.csv")
    q7 = pd.read_csv(o / "q07_usage_vs_next_month_churn.csv")
    surv = pd.read_csv(o / "survival_curves.csv")
    m = json.loads((C.MODEL_DIR / "metrics.json").read_text())
    coefs = pd.read_csv(C.MODEL_DIR / "coefficients.csv")
    n_acc = len(pd.read_csv(C.RAW_DIR / "accounts.csv"))
    n_can = int(q5.cancellations.sum())

    steady = q2[q2.month >= "2025-01-01"]
    avg = steady.churned_from_start.sum() / steady.active_at_start.sum()
    ret = lambda seg, val, k: q4[(q4.segment == seg) & (q4.value == val) & (q4.month_offset == k)].iloc[0]  # noqa: E731

    def row(r):
        return f"{r.retention_rate:.1%} (95% CI {r.ci_low:.1%}–{r.ci_high:.1%}, n={r.n_eligible:,})"

    hz = q3[(q3.segment == "promo")].pivot(index="tenure_month", columns="value", values="hazard")
    hzn = q3[(q3.segment == "promo") & (q3.value == "promo") & (q3.tenure_month == 3)].iloc[0]
    reasons = q5.groupby("reason").cancellations.sum().sort_values(ascending=False)
    s12 = surv[(surv.segment == "plan") & (surv.month == 12)].set_index("value").survival

    t = m["test"]
    lr = t["logistic_regression"]
    md = f"""# Churn and retention analysis — fictional subscription business

> **All data is simulated** (`churnlab/generate.py`, seed {C.SEED}). It demonstrates method on planted patterns; it says nothing about any real company.
> Numbers below are produced by `python -m churnlab all` and copied from `reports/outputs/` and `reports/model/`.

## Question
Where and when do subscribers leave, which segments retain better, and how far can simple history-based features flag next-month cancellations?

## Definitions
- **Cohort entry**: calendar month of `signup_date`. **Active in a month**: the account has a row for that month (a cancellation month counts as active: the customer was billed for it).
- **Churn**: cancellation request (voluntary, or involuntary = failed payment). Monthly churn rate = cancels in month / accounts active at the start of the month (tenure > 0). Same-month sign-up-and-cancel accounts are shown separately.
- **Retention at offset k**: share of a cohort still active in month cohort+k.
- **Right-censoring**: data extract date is {C.AS_OF}, so December 2025 is incomplete and **excluded everywhere**. Cohort/offset cells that are not yet observed are left blank, never treated as churn. Accounts that have not cancelled leave the risk set after their last observed month.

## Data
{n_acc:,} accounts, {int(pd.read_csv(C.RAW_DIR / "account_months.csv").shape[0]):,} account-months, {n_can:,} cancellations in observed months, Jan 2024 – Dec 2025 (partial).

## Findings
1. **Retention curves decay steadily.** Month-12 retention for the three plans, from life-table survival: basic {s12['basic']:.0%}, standard {s12['standard']:.0%}, premium {s12['premium']:.0%}. Average monthly churn in 2025 (complete months): {avg:.1%} of accounts active at month start.
2. **Plan differences.** Retention at month 12 — basic {row(ret('plan','basic',12))}; standard {row(ret('plan','standard',12))}; premium {row(ret('plan','premium',12))}. Basic and premium intervals do not overlap. Plan was generated with different hazards, so this recovers a planted effect; in real data plan mix would be confounded with customer type.
3. **Promo cliff.** Accounts on the 50%-off first-3-months promo cancel at {hzn.hazard:.1%} in tenure month 3 (n at risk {int(hzn.at_risk):,}) versus {hz.loc[3,'no_promo']:.1%} for non-promo accounts in the same tenure month. See figure 3. Month-12 retention: promo {row(ret('promo','promo',12))} vs non-promo {row(ret('promo','no_promo',12))}.
4. **Channel.** Month-12 retention: referral {row(ret('channel','referral',12))}; organic {row(ret('channel','organic',12))}; paid search {row(ret('channel','paid_search',12))}; partner promo {row(ret('channel','partner_promo',12))}. Several intervals overlap; treat the ordering of organic / paid search / partner promo as unproven.
5. **Early tenure dominates churn.** {q6[(q6.status=='churned')&(q6.tenure_bucket=='0-2')].share.iloc[0]:.0%} of churned accounts left within tenure months 0–2, but this is partly because everyone passes through those months while later buckets are still censored.
6. **Stated reasons** (n={n_can:,}): {', '.join(f'{k} {v/n_can:.0%}' for k, v in reasons.items())}. Reasons are self-reported.
7. **Usage is associated with churn, not shown to cause it.** Next-month churn falls from {q7.next_month_churn_rate.iloc[0]:.1%} (lowest login quartile) to {q7.next_month_churn_rate.iloc[-1]:.1%} (highest). In this simulation a hidden engagement score drives both logins and cancellation by construction, so low logins are a symptom marker, not a lever; boosting logins artificially would not be expected to retain anyone.

![Retention heatmap](figures/01_retention_heatmap.png)
![Survival by plan](figures/02_survival_by_plan.png)
![Hazard promo](figures/03_hazard_promo.png)
![Reasons](figures/04_churn_reasons.png)

## Logistic baseline (after the descriptive work)
- Task: from end-of-month features, flag accounts that will request cancellation **next** month. Features: {', '.join(m['features'])}. No cancellation-derived field is used.
- Chronological split by label month: train {m['windows']['train']['label_months']} ({m['windows']['train']['rows']:,} rows, {m['windows']['train']['positive_rate']:.1%} positive); validation {m['windows']['validation']['label_months']} (threshold chosen here: {m['threshold_from_validation']}); test {m['windows']['test']['label_months']} ({m['windows']['test']['rows']:,} rows, {m['windows']['test']['positive_rate']:.1%} positive).
- Class imbalance is severe, so accuracy is not reported. Test results:

| Model | Precision | Recall | F1 | Share flagged |
|---|---|---|---|---|
""" + "\n".join(f"| {k} | {v['precision']:.3f} | {v['recall']:.3f} | {v['f1']:.3f} | {v['flagged_share']:.1%} |" for k, v in t.items()) + f"""

Logistic average precision on test: {lr['average_precision']:.3f} (base rate {m['windows']['test']['positive_rate']:.3f}).

**Reading it honestly:** the model beats trivial baselines (F1 {lr['f1']:.3f} vs {t['always_churn']['f1']:.3f} for flag-everyone and {t['random_at_train_base_rate']['f1']:.3f} for random), but precision is only {lr['precision']:.1%}: roughly {1/lr['precision']:.0f} flagged accounts for every real cancellation. It is a weak, screening-grade signal, not an accurate predictor. Coefficients (standardised) are associations: see `reports/model/coefficients.csv`.

## Limitations
- Synthetic data with planted effects; effect sizes are not evidence about real businesses.
- Retention differences between segments are descriptive; no causal claims (price, promo, plan, channel and engagement are all entangled in the generator and would be in real life).
- Later cohorts have fewer observable offsets, so long-horizon cells rest on early cohorts only; check `n_eligible`.
- The simulation has no seasonality, reactivation, plan changes or price changes.
- Test window is a single 5-month span; no repeated-split uncertainty was estimated.

## Recommendations (if this were real data)
1. Investigate the month-3 promo cliff with an experiment (e.g. step-up pricing or a longer taper) before concluding price is the cause.
2. Watch early-tenure cohorts weekly; a first-90-days intervention has the largest pool of at-risk accounts.
3. Treat low-engagement flags as a triage list for outreach tests, not a retention lever, and measure uplift with a holdout.
4. Collect cancellation-reason data more consistently and add a payment-failure retry flow for involuntary churn.
"""
    (C.ROOT / "reports" / "analysis_report.md").write_text(md)
    body = _md_to_html(md)
    (C.ROOT / "reports" / "analysis_report.html").write_text(
        "<!doctype html><html lang='en'><meta charset='utf-8'><title>Churn and retention analysis</title>"
        "<style>body{font:15px/1.55 system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#191919}"
        "img{max-width:100%}table{border-collapse:collapse}td,th{border:1px solid #ddd;padding:4px 10px;text-align:right}"
        "td:first-child,th:first-child{text-align:left}blockquote{background:#f3f3f3;margin:0;padding:.5rem 1rem;border-left:4px solid #257de0}"
        "code{background:#f3f3f3;padding:1px 4px}</style><body>" + body + "</body></html>")


def _inline(s: str) -> str:
    import re
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


def _md_to_html(md: str) -> str:
    import re
    out, lines, i = [], md.split("\n"), 0
    in_ul = in_ol = False
    def close():
        nonlocal in_ul, in_ol
        if in_ul: out.append("</ul>"); in_ul = False
        if in_ol: out.append("</ol>"); in_ol = False
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("|"):
            close(); rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i]); i += 1
            out.append("<table>")
            for j, r in enumerate(rows):
                if j == 1: continue
                tag = "th" if j == 0 else "td"
                out.append("<tr>" + "".join(f"<{tag}>{_inline(c.strip())}</{tag}>" for c in r.strip("|").split("|")) + "</tr>")
            out.append("</table>"); continue
        if ln.startswith("#"):
            close(); n = len(ln) - len(ln.lstrip("#")); out.append(f"<h{n}>{_inline(ln[n:].strip())}</h{n}>")
        elif ln.startswith("> "):
            close(); out.append(f"<blockquote>{_inline(ln[2:])}</blockquote>")
        elif ln.startswith("!["):
            mm = re.match(r"!\[(.*?)\]\((.*?)\)", ln); close(); out.append(f"<p><img alt='{html.escape(mm[1])}' src='{mm[2]}'></p>")
        elif ln.startswith("- "):
            if not in_ul: close(); out.append("<ul>"); in_ul = True
            out.append(f"<li>{_inline(ln[2:])}</li>")
        elif re.match(r"\d+\. ", ln):
            if not in_ol: close(); out.append("<ol>"); in_ol = True
            out.append(f"<li>{_inline(re.sub(r'^\\d+\\. ', '', ln))}</li>")
        elif ln.strip():
            close(); out.append(f"<p>{_inline(ln)}</p>")
        i += 1
    close()
    return "\n".join(out)
