"""CLI: python -m churnlab {generate,validate,load,analyze,all}"""
from __future__ import annotations

import sys

from . import config as C
from . import db, figures, generate, model, report, survival, validate


def cmd_generate():
    print("generated:", generate.generate())


def cmd_validate():
    issues = validate.validate_dir(C.RAW_DIR)
    if issues:
        print("VALIDATION FAILED:\n - " + "\n - ".join(issues))
        sys.exit(1)
    print("validation passed: no missing, duplicate, invalid or structurally inconsistent records")


def cmd_analyze():
    con = db.load(C.RAW_DIR, C.DB_PATH)
    res = db.run_all(con, C.OUT_DIR)
    for k, v in res.items():
        print(f"{k}: {len(v)} rows")
    surv = survival.survival_from_hazard(res["q03_hazard_by_tenure"])
    surv.to_csv(C.OUT_DIR / "survival_curves.csv", index=False)
    C.FIG_DIR.mkdir(parents=True, exist_ok=True)
    figures.retention_heatmap(res["q01_cohort_retention"], C.FIG_DIR / "01_retention_heatmap.png")
    figures.survival_by_plan(surv, C.FIG_DIR / "02_survival_by_plan.png")
    figures.hazard_promo(res["q03_hazard_by_tenure"], C.FIG_DIR / "03_hazard_promo.png")
    figures.reasons_bar(res["q05_churn_reasons"], C.FIG_DIR / "04_churn_reasons.png")
    m = model.run(con)
    print("model test metrics:", m["test"])
    report.build()
    print("report written to reports/analysis_report.md and .html")


COMMANDS = {"generate": [cmd_generate], "validate": [cmd_validate], "analyze": [cmd_analyze],
            "all": [cmd_generate, cmd_validate, cmd_analyze]}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        sys.exit(f"usage: python -m churnlab {{{','.join(COMMANDS)}}}")
    for f in COMMANDS[sys.argv[1]]:
        f()
