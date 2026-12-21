# ChurnLab — churn and retention analysis (synthetic subscription business)

A small portfolio project: where and when do subscribers leave, how do segments compare, and how weak or strong is a simple logistic baseline?
Python, pandas, NumPy, **DuckDB SQL**, matplotlib, scikit-learn, pytest.

> **All data is simulated** by `churnlab/generate.py` (seed 42). Findings show method on planted patterns, not facts about any real business.

## Dataset provenance
9,200 synthetic accounts, 76,583 account-months, 3,974 cancellations, signups 2024-01-01 to 2025-12-15 (extract date). No real people or private data; nothing downloaded. Definitions and the planted effects are in [docs/data_dictionary.md](docs/data_dictionary.md). `data/` is git-ignored and regenerated.

## Setup and run
Windows (PowerShell):
```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m churnlab all      # generate -> validate -> SQL -> charts -> model -> report (~10 s)
python -m pytest -q
```
Linux / macOS:
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m churnlab all && python -m pytest -q
```
Individual steps: `python -m churnlab generate | validate | analyze`. Notebook: `jupyter lab notebooks/churn_analysis.ipynb` (run `all` first).

## Method and metrics
- **Cohort** = signup month. **Active** = billed that month. **Churn** = cancellation request (voluntary or failed payment).
- **Monthly churn** = cancels / accounts active at month start. **Retention at k** = cohort share active k months later. **Hazard / survival** via a life table.
- **Right-censoring**: extract date is 2025-12-15, so December is excluded; unobserved cohort cells are blank, not churn.
- Descriptive work first (q01–q07 in `sql/questions/`), then a **logistic baseline**: chronological train / validation / test, features known at month end, label = cancels next month, no cancellation-derived features, compared with trivial baselines, reported with precision / recall / F1.

## Evidence (all from `python -m churnlab all`; full text in [reports/analysis_report.html](reports/analysis_report.html))
| Finding | Number |
|---|---|
| Month-12 retention basic / standard / premium | 50.2% / 54.5% / 62.9% (n = 1,984 / 1,383 / 601) |
| Tenure-month-3 cancel rate, promo vs no promo | 14.5% (n 1,561) vs 5.1% (n 4,601) |
| Next-month churn, lowest vs highest login quartile | 7.3% vs 2.9% (association only) |
| Logistic test precision / recall / F1 | 0.094 / 0.317 / 0.145 (flag-all F1 0.084; test positive rate 4.4%) |

The model beats trivial baselines but is a weak screen: about 11 flagged accounts per real cancellation.
Charts: `reports/figures/` (retention heatmap, survival by plan, promo hazard, reasons).

## Tests
`python -m pytest -q` → 16 passed: a 10-account fixture with hand-derived answers ([docs/fixture_walkthrough.md](docs/fixture_walkthrough.md)) covering a known cohort, customer-month uniqueness, denominators and incomplete-month exclusion; validator tests (missing, duplicate, invalid, gaps); generator determinism and size (>= 8,000 accounts); model leakage and chronological-split guards.

## Limitations
Synthetic data with planted effects; no causal claims (price, promo, plan, channel and engagement are entangled); later cohorts have fewer observable offsets; no seasonality, reactivation or plan changes; single test window.

## Status
Nothing is pushed or published. CI (`.github/workflows/ci.yml`) has never run on GitHub. No license chosen ([LICENSE_NOTE.md](LICENSE_NOTE.md)). Demo and interview prep: [docs/demo_and_interview_prep.md](docs/demo_and_interview_prep.md). For a public demo, upload `reports/` to GitHub Pages manually after you push.
