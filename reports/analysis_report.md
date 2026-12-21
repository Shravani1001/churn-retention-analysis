# Churn and retention analysis — fictional subscription business

> **All data is simulated** (`churnlab/generate.py`, seed 42). It demonstrates method on planted patterns; it says nothing about any real company.
> Numbers below are produced by `python -m churnlab all` and copied from `reports/outputs/` and `reports/model/`.

## Question
Where and when do subscribers leave, which segments retain better, and how far can simple history-based features flag next-month cancellations?

## Definitions
- **Cohort entry**: calendar month of `signup_date`. **Active in a month**: the account has a row for that month (a cancellation month counts as active: the customer was billed for it).
- **Churn**: cancellation request (voluntary, or involuntary = failed payment). Monthly churn rate = cancels in month / accounts active at the start of the month (tenure > 0). Same-month sign-up-and-cancel accounts are shown separately.
- **Retention at offset k**: share of a cohort still active in month cohort+k.
- **Right-censoring**: data extract date is 2025-12-15, so December 2025 is incomplete and **excluded everywhere**. Cohort/offset cells that are not yet observed are left blank, never treated as churn. Accounts that have not cancelled leave the risk set after their last observed month.

## Data
9,200 accounts, 76,583 account-months, 3,729 cancellations in observed months, Jan 2024 – Dec 2025 (partial).

## Findings
1. **Retention curves decay steadily.** Month-12 retention for the three plans, from life-table survival: basic 50%, standard 55%, premium 63%. Average monthly churn in 2025 (complete months): 4.6% of accounts active at month start.
2. **Plan differences.** Retention at month 12 — basic 50.2% (95% CI 48.0%–52.4%, n=1,984); standard 54.5% (95% CI 51.9%–57.1%, n=1,383); premium 62.9% (95% CI 59.0%–66.7%, n=601). Basic and premium intervals do not overlap. Plan was generated with different hazards, so this recovers a planted effect; in real data plan mix would be confounded with customer type.
3. **Promo cliff.** Accounts on the 50%-off first-3-months promo cancel at 14.5% in tenure month 3 (n at risk 1,561) versus 5.1% for non-promo accounts in the same tenure month. See figure 3. Month-12 retention: promo 48.6% (95% CI 45.6%–51.6%, n=1,037) vs non-promo 55.4% (95% CI 53.6%–57.2%, n=2,931).
4. **Channel.** Month-12 retention: referral 60.3% (95% CI 56.3%–64.2%, n=585); organic 55.7% (95% CI 53.1%–58.2%, n=1,446); paid search 50.3% (95% CI 47.4%–53.1%, n=1,154); partner promo 49.8% (95% CI 46.3%–53.3%, n=783). Several intervals overlap; treat the ordering of organic / paid search / partner promo as unproven.
5. **Early tenure dominates churn.** 45% of churned accounts left within tenure months 0–2, but this is partly because everyone passes through those months while later buckets are still censored.
6. **Stated reasons** (n=3,729): not_using 28%, price 19%, switched_competitor 16%, other 15%, payment_failed 11%, technical_issues 11%. Reasons are self-reported.
7. **Usage is associated with churn, not shown to cause it.** Next-month churn falls from 7.3% (lowest login quartile) to 2.9% (highest). In this simulation a hidden engagement score drives both logins and cancellation by construction, so low logins are a symptom marker, not a lever; boosting logins artificially would not be expected to retain anyone.

![Retention heatmap](figures/01_retention_heatmap.png)
![Survival by plan](figures/02_survival_by_plan.png)
![Hazard promo](figures/03_hazard_promo.png)
![Reasons](figures/04_churn_reasons.png)

## Logistic baseline (after the descriptive work)
- Task: from end-of-month features, flag accounts that will request cancellation **next** month. Features: plan, channel, promo, promo_ends_next_month, tenure_month, logins, logins_change, tickets_last_2m. No cancellation-derived field is used.
- Chronological split by label month: train 2024-02 to 2025-03 (27,380 rows, 5.5% positive); validation 2025-04 to 2025-06 (threshold chosen here: 0.56); test 2025-07 to 2025-11 (23,213 rows, 4.4% positive).
- Class imbalance is severe, so accuracy is not reported. Test results:

| Model | Precision | Recall | F1 | Share flagged |
|---|---|---|---|---|
| logistic_regression | 0.094 | 0.317 | 0.145 | 14.8% |
| always_churn | 0.044 | 1.000 | 0.084 | 100.0% |
| never_churn | 0.000 | 0.000 | 0.000 | 0.0% |
| random_at_train_base_rate | 0.045 | 0.056 | 0.050 | 5.5% |
| rule_logins_le_4 | 0.061 | 0.342 | 0.104 | 24.5% |

Logistic average precision on test: 0.091 (base rate 0.044).

**Reading it honestly:** the model beats trivial baselines (F1 0.145 vs 0.084 for flag-everyone and 0.050 for random), but precision is only 9.4%: roughly 11 flagged accounts for every real cancellation. It is a weak, screening-grade signal, not an accurate predictor. Coefficients (standardised) are associations: see `reports/model/coefficients.csv`.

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
