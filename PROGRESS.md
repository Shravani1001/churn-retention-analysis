# PROGRESS
| Milestone | Status | Evidence |
|---|---|---|
| Generator + validation | done | `python -m churnlab validate` passes on 9,200 accounts / 76,583 account-months |
| SQL questions q01-q07 | done | `reports/outputs/` |
| Fixture + tests | done | `python -m pytest -q` -> 16 passed |
| Charts + report | done | `reports/figures/`, `reports/analysis_report.html/.md` |
| Logistic baseline | done | `reports/model/metrics.json` (weak: test precision 9.4%) |
| Notebook | done, executed with 0 errors | `notebooks/churn_analysis.ipynb` |
| CI | written, never run on GitHub (nothing pushed) | `.github/workflows/ci.yml` |

## Known gaps
- No license chosen. Nothing pushed or published. HTML report not opened in a browser by me; PNGs were viewed.
- Notebook outputs were produced locally; no repeated-split uncertainty for the model.
