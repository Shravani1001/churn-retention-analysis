# CLAUDE.md — how to resume
- Read PLAN.md and PROGRESS.md, then verify by running: `python -m pytest -q` and `python -m churnlab all` (about 10 s).
- Data is synthetic and must stay labelled so. Never claim a result that a run did not produce. `data/` is git-ignored (regenerated, seed 42).
- SQL lives in `sql/questions/qNN_*.sql` (one SELECT each, header comment gives grain and definitions) and `sql/model_features.sql`.
- Right-censoring rule: only months <= `params.last_complete_month` count (as-of 2025-12-15 so Dec 2025 is excluded).
- If you change a SQL question, update `tests/test_hand_calculated.py` only after re-deriving the answer by hand (docs/fixture_walkthrough.md).
- Do not push or publish without the owner's approval.
