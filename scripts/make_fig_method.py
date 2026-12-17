"""Fig. 2 (method overview) on DevBench stocktrends: (a) duty graph and the criterion's team,
(b) MQ of the average-linkage hierarchy by team size.

Agents are told apart by marker shape as well as colour, and cut edges are dashed, so the
figure reads in black and white. Needs DevBench (scripts/fetch_devbench.sh).
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from objectgraph.pipeline import load_project            # noqa: E402
from objectgraph.uml import parse_class_diagram           # noqa: E402
from objectgraph.graph import build_duty_graph            # noqa: E402
from objectgraph.criterion import select_k                # noqa: E402

COLORS = ["#1D9E75", "#7F77DD", "#D85A30", "#378ADD"]
MARKERS = ["o", "s", "^", "D"]


def main(project="python/stocktrends"):
    proj = load_project(ROOT / "DevBench", project)
    diagram = parse_class_diagram(proj["gold_text"])
    g = build_duty_graph(diagram)
    k, labels, curve = select_k(g.W, 0.0)
    groups = sorted(set(labels.tolist()), key=lambda x: int(np.flatnonzero(labels == x)[0]))
    agent_of = {grp: i for i, grp in enumerate(groups)}
    n = g.W.shape[0]
    G = nx.Graph()
    for i in range(n):
        for j in range(i + 1, n):
            if g.W[i, j] > 0:
                G.add_edge(i, j, weight=float(g.W[i, j]))
    G.add_nodes_from(range(n))
    pos = nx.spring_layout(G, seed=7, weight="weight", k=0.9)
    fig, (a, b) = plt.subplots(1, 2, figsize=(3.6, 1.85), gridspec_kw={"width_ratios": [1.05, 1]})
    for i, j, d in G.edges(data=True):
        same = labels[i] == labels[j]
        a.plot([pos[i][0], pos[j][0]], [pos[i][1], pos[j][1]],
               color="#B4B2A9" if same else "#444441", lw=0.5 + 1.6 * d["weight"] if same else 0.5,
               ls="-" if same else (0, (2, 1.5)), zorder=1)
    owners = getattr(g, "owner", None)
    for grp in groups:
        idx = np.flatnonzero(labels == grp)
        ai = agent_of[grp]
        cls = sorted({owners[i] for i in idx}) if owners is not None else []
        a.scatter([pos[i][0] for i in idx], [pos[i][1] for i in idx], s=16, marker=MARKERS[ai],
                  color=COLORS[ai], edgecolor="black", linewidth=0.4, zorder=3,
                  label=f"Agent {ai + 1}: {', '.join(cls)}")
    a.plot([], [], color="#444441", lw=0.5, ls=(0, (2, 1.5)), label="cut edge (between agents)")
    a.set_axis_off()
    a.set_title("(a) duty graph and team", fontsize=6.5)
    a.legend(fontsize=4.6, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.02), handlelength=1.6)
    ks = sorted(curve)
    b.plot(ks, [curve[x] for x in ks], color="#3B6D11", marker="o", ms=2, lw=0.9)
    b.axvline(k, color="#444441", ls="--", lw=0.7)
    b.set_title(f"(b) MQ by team size (k* = {k})", fontsize=6.5)
    b.set_xlabel("Number of agents k", fontsize=6)
    b.set_ylabel("MQ", fontsize=6)
    b.set_xticks([1, 5, 10] if max(ks) >= 10 else ks)
    b.tick_params(labelsize=5.5)
    fig.tight_layout(pad=0.3)
    fig.savefig(ROOT / "paper" / "figures_docx" / "fig_method.png", dpi=300)


if __name__ == "__main__":
    main()
