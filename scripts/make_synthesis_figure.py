"""Fig. 9 (exploratory synthesis): criterion team (G7) minus one agent (G2) in every agent experiment.

Reads results/synthesis/summary.json (scripts/synthesis_analyses.py). One ink colour; the pooled
estimate is a filled diamond; dashed lines mark the pre-registered margin of 0.10. Readable in black
and white. Writes paper/figures_docx/fig_synthesis.png (single column, 3.45 in).
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#d9d9d9"
SHORT = {"Experiment 2": "Exp. 2", "Experiment 2b": "Exp. 2b", "Experiment 3 (team stratum)": "Exp. 3",
         "Experiment 4": "Exp. 4", "Experiments 3 and 4 pooled": "Exp. 3 + 4 pooled"}


def main() -> None:
    S = json.loads((ROOT / "results/synthesis/summary.json").read_text())
    rows = S["team_minus_one_agent"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 6})
    fig, ax = plt.subplots(figsize=(3.45, 1.9), dpi=300)
    n = len(rows)
    for i, r in enumerate(rows):
        y = n - 1 - i
        lo, hi = r["ci90"]
        pooled = "pooled" in r["experiment"]
        ax.plot([lo, hi], [y, y], color=INK, lw=1.1 if pooled else 0.9, solid_capstyle="butt", zorder=2)
        ax.plot(r["mean"], y, marker="D" if pooled else "s", ms=4.2 if pooled else 3.4, color=INK,
                mec="white", mew=0.5, zorder=3)
        ax.text(0.205, y, f"×{r['median_token_ratio']:.1f}", va="center", ha="right", fontsize=6, color=INK)
    ax.text(0.205, n - 0.35, "tokens", va="bottom", ha="right", fontsize=5.5, color=MUTED)
    ax.set_yticks(range(n))
    ax.set_yticklabels([f"{SHORT[r['experiment']]} · {r['model']} · {r['projects']}" for r in rows][::-1], fontsize=5.8)
    for lab in ax.get_yticklabels():
        if "pooled" in lab.get_text():
            lab.set_fontweight("bold")
    ax.axvline(0, color=INK, lw=0.6, zorder=1)
    for x in (-0.10, 0.10):
        ax.axvline(x, color=MUTED, lw=0.6, ls=(0, (3, 2)), zorder=1)
    ax.text(-0.105, n - 0.45, "margin ±0.10", ha="right", va="bottom", fontsize=5.2, color=MUTED)
    ax.set_xlim(-0.30, 0.21)
    ax.set_ylim(-0.6, n - 0.1)
    ax.set_xticks([-0.3, -0.2, -0.1, 0.0, 0.1])
    ax.set_xticklabels(["−0.3", "−0.2", "−0.1", "0", "0.1"])
    ax.grid(axis="x", color=GRID, lw=0.4, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", colors=MUTED, labelcolor=INK, length=2)
    ax.set_xlabel("Team (G7) − one agent (G2), share of tests passed", fontsize=6, loc="right")
    fig.tight_layout(pad=0.3)
    fig.savefig(ROOT / "paper/figures_docx/fig_synthesis.png", dpi=300)


if __name__ == "__main__":
    main()
