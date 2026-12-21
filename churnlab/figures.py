"""Static PNG charts (matplotlib). Colours: validated default categorical slots 1-3 and a single-hue blue ramp."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

SERIES = ["#257de0", "#f47230", "#00b894"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUES = LinearSegmentedColormap.from_list("blues", ["#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"])
NOTE = "Synthetic data (seed 42), fully observed months only."


def _style(ax):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _finish(fig, path: Path, title: str, subtitle: str):
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, color=INK, fontweight="bold")
    fig.text(0.01, 0.90, subtitle, ha="left", fontsize=9.5, color=INK2)
    fig.text(0.01, 0.01, NOTE, ha="left", fontsize=8, color=INK2)
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def retention_heatmap(q01: pd.DataFrame, path: Path):
    mat = q01.pivot(index="cohort_month", columns="month_offset", values="retention_rate")
    mat.index = pd.to_datetime(mat.index).strftime("%Y-%m")
    fig, ax = plt.subplots(figsize=(11, 7.5))
    fig.subplots_adjust(left=0.09, right=0.93, top=0.84, bottom=0.08)
    im = ax.imshow(mat.values, cmap=BLUES, vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(mat.shape[1]), mat.columns, fontsize=8)
    ax.set_yticks(range(mat.shape[0]), mat.index, fontsize=8)
    ax.set_xlabel("Months since signup (offset)", color=INK2, fontsize=9)
    ax.tick_params(colors=INK2, length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    for (i, j), v in np.ndenumerate(mat.values):
        if not np.isnan(v) and j in (1, 3, 6, 12):
            ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=6.5,
                    color="white" if v > 0.55 else INK)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.ax.tick_params(labelsize=8, colors=INK2)
    cb.outline.set_visible(False)
    _finish(fig, path, "Share of each signup cohort still active, by months since signup",
            "Blank cells are not yet observed (right-censored). Labels shown at offsets 1, 3, 6 and 12.")


def survival_by_plan(surv: pd.DataFrame, path: Path, max_month: int = 18):
    s = surv[(surv.segment == "plan") & (surv.month <= max_month)]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    fig.subplots_adjust(left=0.08, right=0.86, top=0.80, bottom=0.12)
    for color, plan in zip(SERIES, ["basic", "standard", "premium"]):
        g = s[s.value == plan]
        ax.step(g.month, g.survival, where="post", color=color, linewidth=2)
        ax.text(max_month + 0.3, g.survival.iloc[-1], f"{plan} {g.survival.iloc[-1]:.0%}", color=INK,
                fontsize=9, va="center")
        ax.plot([], [], color=color, linewidth=2, label=plan)
    _style(ax)
    ax.set_ylim(0, 1.02)
    ax.set_xlim(0, max_month)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xlabel("Months since signup", color=INK2, fontsize=9)
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    _finish(fig, path, "Estimated share still subscribed, by plan (life-table survival)",
            "Pooled across cohorts; censored accounts leave the risk set after their last observed month.")


def hazard_promo(hz: pd.DataFrame, path: Path, max_month: int = 12):
    h = hz[(hz.segment == "promo") & (hz.tenure_month <= max_month)]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    fig.subplots_adjust(left=0.08, right=0.86, top=0.80, bottom=0.12)
    for color, val, lab in [(SERIES[0], "no_promo", "no promo"), (SERIES[1], "promo", "50% promo, 3 months")]:
        g = h[h.value == val]
        ax.plot(g.tenure_month, g.hazard, color=color, linewidth=2, marker="o", markersize=5)
        ax.plot([], [], color=color, linewidth=2, label=lab)
    pk = h[(h.value == "promo") & (h.tenure_month == 3)]
    if len(pk):
        ax.annotate(f"tenure month 3: {pk.hazard.iloc[0]:.1%}\n(n at risk = {int(pk.at_risk.iloc[0]):,})",
                    (3, pk.hazard.iloc[0]), xytext=(5, pk.hazard.iloc[0]), fontsize=9, color=INK,
                    arrowprops=dict(arrowstyle="-", color=INK2))
    _style(ax)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.set_xlabel("Tenure month (0 = signup month)", color=INK2, fontsize=9)
    ax.set_ylim(0, None)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    _finish(fig, path, "Monthly cancellation hazard: promo accounts spike when full price starts",
            "Hazard = cancellations in tenure month / accounts at risk in that month.")


def reasons_bar(q05: pd.DataFrame, path: Path):
    r = q05.groupby("reason", as_index=False).cancellations.sum().sort_values("cancellations")
    r["share"] = r.cancellations / r.cancellations.sum()
    fig, ax = plt.subplots(figsize=(9, 5))
    fig.subplots_adjust(left=0.22, right=0.92, top=0.82, bottom=0.12)
    ax.barh(r.reason, r.cancellations, color=SERIES[0], height=0.6)
    for y, (n, sh) in enumerate(zip(r.cancellations, r.share)):
        ax.text(n + r.cancellations.max() * 0.01, y, f"{n:,} ({sh:.0%})", va="center", fontsize=9, color=INK)
    _style(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID)
    ax.set_xlabel("Cancellations", color=INK2, fontsize=9)
    _finish(fig, path, "Stated cancellation reasons (all plans)",
            f"n = {r.cancellations.sum():,} cancellations. Self-reported; not proof of cause.")
