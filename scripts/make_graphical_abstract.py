"""Graphical abstract for IEEE Access: the two panels of Fig. 8 side by side, 660 x 295 px JPG under 45 KB."""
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
rows = [("Q4_G2_vs_Hp", "k*=1: one agent vs best 2-agent split", True),
        ("Q2_team_G7_vs_G2", "k*>1: criterion team vs one agent", False),
        ("Q2_team_G7_vs_G8", "k*>1: criterion team vs LLM architect", False)]
for y, (k, lab, good) in zip([2.2, 1.1, 0.0], rows):
    q = S[k]; lo, hi = q["pass_diff_ci90"]
    ax.plot([lo, hi], [y, y], color=BLUE if good else ORANGE, lw=2.4, solid_capstyle="round")
    ax.plot(q["mean_pass_diff"], y, "o", ms=5.5, color=BLUE if good else ORANGE, mec="white", mew=1)
    ax.text(-0.5, y + 0.33, lab, fontsize=6.8, color=INK)
ax.text(0.27, 2.2, "Holm p = 0.024", va="center", fontsize=6.5, color=INK)
ax.axvline(0, color=MUTED, lw=0.8); ax.set_xlim(-0.5, 0.45); ax.set_ylim(-0.4, 2.85); ax.set_yticks([])
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.set_xlabel("Difference in pass rate (90% CI)", fontsize=6.8)
ax.set_title("When is one coding agent enough?", loc="left", fontsize=8.5, color=INK, fontweight="bold")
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
bx.set_title("Runs passing no test", loc="left", fontsize=8.5, color=INK, fontweight="bold")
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
