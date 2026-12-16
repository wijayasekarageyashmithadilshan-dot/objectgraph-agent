"""Fig.: Experiment 3 registered comparisons (a) and failure modes by team size (b).
Reads results/experiment_3/summary.json and diagnosis.json; writes paper/figures_docx/fig_exp3.png."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "results/experiment_3/summary.json").read_text())["questions"]
D = json.loads((ROOT / "results/experiment_3/diagnosis.json").read_text())["by_team_size"]
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": INK})

rows = [("Q4_G2_vs_Hp", "One agent − best 2-agent split"),
        ("Q4_G2_vs_G4a", "One agent − class-atomic random"),
        ("Q4_G2_vs_GC", "One agent − one per class"),
        ("Q1_G7_vs_G4a", "Criterion team − class-atomic random"),
        ("Q1_G7_vs_G4", "Criterion team − duty-level random"),
        ("Q2_team_G7_vs_G2", "Criterion team − one agent"),
        ("Q2_team_G7_vs_G8", "Criterion team − LLM architect")]
fig, (ax, bx) = plt.subplots(2, 1, figsize=(3.45, 5.0), gridspec_kw={"height_ratios": [1.45, 1]})
ys = [10.6, 9.3, 8.0, 5.4, 4.1, 2.8, 1.5]
for (k, lab), y in zip(rows, ys):
    q = S[k]
    lo, hi = q["pass_diff_ci90"]
    ax.text(-0.5, y + 0.42, f"{lab} (n = {q['projects']})", ha="left", va="center", fontsize=6.6, color=INK, zorder=3,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
    ax.plot([lo, hi], [y, y], color=BLUE, lw=2, solid_capstyle="round")
    ax.plot(q["mean_pass_diff"], y, "o", ms=5, color=BLUE, mec="white", mew=1)
    if k == "Q4_G2_vs_Hp":
        ax.text(hi + 0.02, y, "Holm p = 0.024", va="center", fontsize=6.4, color=INK)
ax.axvline(0, color=MUTED, lw=0.8)
ax.axvline(-0.10, color=MUTED, lw=0.8, ls=(0, (3, 2)))
ax.text(-0.11, 0.55, "−0.10\nmargin", ha="right", va="center", fontsize=6.0, color=MUTED)
ax.text(-0.5, 11.75, "Single-agent stratum (k* = 1)", fontsize=6.6, color=MUTED, style="italic", fontweight="bold", zorder=3,
        bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
ax.text(-0.5, 6.55, "Team stratum (k* > 1)", fontsize=6.6, color=MUTED, style="italic", fontweight="bold", zorder=3,
        bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
ax.set_xlim(-0.5, 0.44); ax.set_ylim(0.0, 12.2); ax.set_yticks([])
ax.set_xlabel("Difference in pass rate (mean, 90% bootstrap interval)")
for s_ in ("top", "right", "left"): ax.spines[s_].set_visible(False)
ax.set_title("(a) Registered comparisons", loc="left", fontsize=7.5, color=INK)

bands = list(D)
integ = [D[b]["integration_share"] for b in bands]
other = [D[b]["zero_pass_share"] - D[b]["integration_share"] for b in bands]
x = range(len(bands))
bx.bar(x, integ, width=0.6, color=ORANGE, label="Zero: modules do not fit together", edgecolor="white", linewidth=1)
bx.bar(x, other, width=0.6, bottom=integ, color=BLUE, label="Zero: other failure", edgecolor="white", linewidth=1)
for i, b in enumerate(bands):
    bx.text(i, D[b]["zero_pass_share"] + 0.02, f"{D[b]['zero_pass_share']:.0%}", ha="center", fontsize=6.8, color=INK)
bx.set_xticks(list(x)); bx.set_xticklabels([f"{b.replace('k=', '')} agent{'s' if b != 'k=1' else ''}\n({D[b]['runs']} runs)" for b in bands], fontsize=6.8)
bx.set_ylim(0, 1); bx.set_ylabel("Share of runs passing no test")
bx.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
bx.grid(axis="y", color=GRID, lw=0.6); bx.set_axisbelow(True)
for s in ("top", "right"): bx.spines[s].set_visible(False)
bx.legend(frameon=False, fontsize=6.5, loc="upper left")
bx.set_title("(b) Runs passing no test, by team size", loc="left", fontsize=7.5, color=INK)
fig.tight_layout(h_pad=1.2)
out = ROOT / "paper/figures_docx/fig_exp3.png"
fig.savefig(out, dpi=300)
print(out)
