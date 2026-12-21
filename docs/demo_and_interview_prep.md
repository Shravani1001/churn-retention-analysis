# Demo walkthrough (about 4 minutes) and interview prep
1. Problem and data: fictional subscription business, 9,200 synthetic accounts, planted patterns, December excluded (right-censoring).
2. Open `reports/figures/01_retention_heatmap.png`: blank triangle is censoring, not churn.
3. Figure 3: promo cliff at tenure month 3 (14.5% vs 5.1%). Say: association in synthetic data; an experiment would be needed in real life.
4. Wilson intervals in q04: why overlapping intervals mean "unproven".
5. Model: chronological split, trivial baselines, precision 9.4%: honest weak result.
6. Tests: hand-calculated fixture, validation of duplicates, incomplete-month exclusion.

## Five interview questions
1. What is right-censoring and how did you keep it from inflating churn? (Unobserved months blank; December excluded; risk set shrinks.)
2. Why is monthly churn's denominator accounts active at month start, and what happens to same-month cancellations?
3. Why can't you say low logins cause churn here? (Hidden engagement drives both; association only.)
4. How did you avoid leakage in the model? (Features from month m, label m+1, no cancel-derived columns, chronological split, threshold on validation only.)
5. The model's precision is 9%. Is it useful? (Better than trivial baselines, but a screening list at best; need uplift testing before acting.)

## Sample resume bullet (factual, from this run)
Built a churn and retention analysis on a simulated 9,200-account subscription dataset using Python, DuckDB SQL and scikit-learn: cohort retention heatmap, life-table survival, Wilson-interval segment comparison, and a leakage-checked logistic baseline (test F1 0.145 vs 0.084 for flag-all), with 16 automated tests.

## LinkedIn text (draft)
Finished a small churn/retention project on synthetic subscription data: cohort heatmaps, survival curves, a promo-expiry churn spike, and an honestly weak logistic baseline (9% precision). Focus was correct denominators, right-censoring and not confusing correlation with cause. Code and tests are in the repo [add link once published].
