"""Graphical abstract for IEEE Access: Fig. 9 (synthesis) and Fig. 8(b) side by side, 660 x 295 px JPG under 45 KB."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "results/experiment_3/summary.json").read_text())["questions"]
D = json.loads((ROOT / "results/experiment_3/diagnosis.json").read_text())["by_team_size"]
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "axes.edgecolor": MUTED, "xtick.color": MUTED})
fig, (ax, bx) = plt.subplots(1, 2, figsize=(6.6, 2.95), dpi=100, gridspec_kw={"width_ratios": [1.25, 1]})
SY = json.loads((ROOT / "results/synthesis/summary.json").read_text())["team_minus_one_agent"]
SHORT = {"Experiment 2": "Exp. 2", "Experiment 2b": "Exp. 2b", "Experiment 3 (team stratum)": "Exp. 3",
         "Experiment 4": "Exp. 4", "Experiments 3 and 4 pooled": "Exp. 3 + 4 pooled"}
n = len(SY)
for i, r in enumerate(SY):
    y = n - 1 - i
    lo, hi = r["ci90"]
    pooled = "pooled" in r["experiment"]
    ax.plot([lo, hi], [y, y], color=INK, lw=1.6 if pooled else 1.2, solid_capstyle="butt")
    ax.plot(r["mean"], y, "D" if pooled else "s", ms=5.5 if pooled else 4.5, color=INK, mec="white", mew=0.6)
    ax.text(-0.62, y, f"{SHORT[r['experiment']]} · {r['model']}", va="center", ha="left", fontsize=6.3,
            color=INK, fontweight="bold" if pooled else "normal")
    ax.text(0.26, y, f"×{r['median_token_ratio']:.1f}", va="center", ha="right", fontsize=6.3, color=INK)
ax.text(0.26, n - 0.45, "tokens", va="bottom", ha="right", fontsize=5.8, color=MUTED)
ax.axvline(0, color=INK, lw=0.7)
for xv in (-0.10, 0.10):
    ax.axvline(xv, color=MUTED, lw=0.7, ls=(0, (3, 2)))
ax.set_xlim(-0.62, 0.27); ax.set_ylim(-0.6, n - 0.05); ax.set_yticks([])
ax.set_xticks([-0.3, -0.2, -0.1, 0, 0.1]); ax.set_xticklabels(["−0.3", "−0.2", "−0.1", "0", "0.1"], fontsize=6.3)
for s_ in ("top", "right", "left"): ax.spines[s_].set_visible(False)
ax.set_xlabel("Team − one agent, share of tests passed (90% CI)", fontsize=6.6, loc="right")
ax.set_title("Is one coding agent enough? No team reliably beat it", loc="left", fontsize=8.5, color=INK, fontweight="bold")
bands = list(D); x = range(len(bands))
integ = [D[b]["integration_share"] for b in bands]
other = [D[b]["zero_pass_share"] - D[b]["integration_share"] for b in bands]
bx.bar(x, integ, width=0.62, color=ORANGE, label="modules did not fit", edgecolor="white", linewidth=1)
bx.bar(x, other, width=0.62, bottom=integ, color=BLUE, label="other failure", edgecolor="white", linewidth=1)
for i, b in enumerate(bands):
    bx.text(i, D[b]["zero_pass_share"] + 0.03, f"{D[b]['zero_pass_share']:.0%}", ha="center", fontsize=6.5, color=INK)
bx.set_xticks(list(x)); bx.set_xticklabels([b.replace("k=", "") for b in bands], fontsize=6.5)
bx.set_xlabel("Number of agents", fontsize=6.8); bx.set_ylim(0, 1.05)
bx.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0)); bx.tick_params(labelsize=6.5)
bx.grid(axis="y", color=GRID, lw=0.6); bx.set_axisbelow(True)
for s in ("top", "right"): bx.spines[s].set_visible(False)
bx.legend(frameon=False, fontsize=6.2, loc="upper left")
bx.set_title("Runs passing no test (Exp. 3)", loc="left", fontsize=8.5, color=INK, fontweight="bold")
fig.tight_layout(w_pad=1.5)
png = ROOT / "paper/figures_docx/graphical_abstract.png"
fig.savefig(png, dpi=100)
im = Image.open(png).convert("RGB").resize((660, 295), Image.LANCZOS)
out = ROOT / "paper/graphical_abstract.jpg"
for q in (90, 85, 80, 75, 70):
    im.save(out, quality=q, optimize=True)
    if out.stat().st_size < 45_000:
        break
print(out, im.size, out.stat().st_size, "bytes, quality", q)
