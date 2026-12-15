"""Task 3 of the Dec-2026 revision: does the criterion add anything over simpler
structural policies? Local computation only; no model is called.

For every DevBench (22) and RealBench (61) design graph it compares the criterion
(G7: average-linkage hierarchy + MQ) with
  CCH  class-constrained hierarchy: classes are atomic, merged by average linkage
       on the same duty weights (intra-class weights kept), scored with the same MQ
  CC   connected components of the duty graph (one agent per component)
  GC   one agent per class (unit)
  IM   Infomap on the duty graph (seeded; may return one module)
  LV   Louvain on the duty graph (seeded)
  S1   always one agent
and reports k, cut share, MQ, largest-group share, classes split and agreement
(ARI) with G7. It also reports the full lambda curve, the runtime of the
criterion and, for graphs with at most 10 duties, the gap between the best MQ
inside the hierarchy and the best MQ over all partitions (exhaustive).

  python scripts/structural_alternatives.py --devbench <DevBench> --realbench <root with level1..level4>
Writes results/alternatives/{alternatives.csv, lambda.csv, optimality.csv, summary.json}.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import networkx as nx
import numpy as np
from sklearn.metrics import adjusted_rand_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from objectgraph.criterion import mq, cut_weight, select_k              # noqa: E402
from objectgraph.graph import build_duty_graph                          # noqa: E402
from objectgraph.uml import parse_class_diagram                         # noqa: E402
from objectgraph.realbench import load_realbench                        # noqa: E402
from run_structural import find_projects as devbench_projects, infomap_labels, louvain_labels, SEED  # noqa: E402
from run_realbench_structural import find_projects as realbench_projects  # noqa: E402

OUT = ROOT / "results" / "alternatives"
LAMBDAS = [0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0]


def class_constrained(W: np.ndarray, owner: list[str]) -> tuple[int, np.ndarray]:
    """Average linkage over whole classes (distance 1 - W averaged over duty pairs), MQ-selected."""
    classes = sorted(set(owner))
    idx = {c: [i for i, o in enumerate(owner) if o == c] for c in classes}
    D = 1.0 - W
    clusters = [list(idx[c]) for c in classes]
    cuts = {}

    def labels(cl):
        lab = np.zeros(W.shape[0], dtype=int)
        for g, members in enumerate(cl):
            lab[members] = g
        return lab

    cuts[len(clusters)] = labels(clusters)
    while len(clusters) > 1:
        best, pair = None, None
        for a in range(len(clusters)):
            for b in range(a + 1, len(clusters)):
                d = D[np.ix_(clusters[a], clusters[b])].mean()
                if best is None or d < best - 1e-12:
                    best, pair = d, (a, b)
        a, b = pair
        clusters[a] = clusters[a] + clusters[b]
        del clusters[b]
        cuts[len(clusters)] = labels(clusters)
    curve = {k: mq(W, lab) for k, lab in cuts.items()}
    top = max(curve.values())
    k = min(k for k, v in curve.items() if np.isclose(v, top))
    return k, cuts[k]


def components(W: np.ndarray) -> np.ndarray:
    G = nx.from_numpy_array((W > 0).astype(int))
    lab = np.zeros(W.shape[0], dtype=int)
    for g, comp in enumerate(sorted(nx.connected_components(G), key=min)):
        lab[list(comp)] = g
    return lab


def describe(W: np.ndarray, lab: np.ndarray, cls: np.ndarray, ref: np.ndarray) -> dict:
    k = int(len(np.unique(lab)))
    tot = W.sum() / 2
    sizes = np.bincount(np.unique(lab, return_inverse=True)[1])
    return dict(k=k, mq=round(mq(W, lab), 4), cut_share=round(cut_weight(W, lab) / tot, 4) if tot > 0 else 0.0,
                largest_share=round(sizes.max() / sizes.sum(), 4),
                classes_split=int(sum(len(set(lab[cls == c])) > 1 for c in np.unique(cls))),
                ari_vs_g7=round(adjusted_rand_score(ref, lab), 4) if len(lab) > 1 else 1.0)


def set_partitions(n: int):
    """All partitions of range(n) as label arrays (restricted growth strings)."""
    a = [0] * n

    def rec(i: int, m: int):
        if i == n:
            yield np.array(a)
            return
        for v in range(m + 2):
            a[i] = v
            yield from rec(i + 1, max(m, v))
    yield from rec(1, 0)


def analyse_graph(bench: str, name: str, W: np.ndarray, owner: list[str]) -> tuple[dict, dict, dict | None]:
    n = W.shape[0]
    cls = np.array([sorted(set(owner)).index(o) for o in owner])
    t0 = time.perf_counter()
    k7, lab7, curve = select_k(W, 0.0)
    runtime = time.perf_counter() - t0
    row = dict(benchmark=bench, project=name, duties=n, classes=int(len(set(owner))),
               edges=int((W > 0).sum() // 2), runtime_ms=round(1000 * runtime, 2))
    pol = {"G7": lab7, "GC": cls, "S1": np.zeros(n, dtype=int), "CC": components(W)}
    kcc, labcc = class_constrained(W, owner)
    pol["CCH"] = labcc
    if n > 1 and W.sum() > 0:
        pol["IM"] = infomap_labels(W, SEED)
        pol["LV"] = louvain_labels(W, SEED)
    for p, lab in pol.items():
        for key, v in describe(W, lab, cls, lab7).items():
            row[f"{p}_{key}"] = v
    lam = dict(benchmark=bench, project=name, **{f"lambda_{l}": int(select_k(W, l)[0]) for l in LAMBDAS})
    opt = None
    if 2 <= n <= 10 and W.sum() > 0:
        best_all = max(mq(W, lab) for lab in set_partitions(n))
        opt = dict(benchmark=bench, project=name, duties=n, best_hierarchy_mq=round(max(curve.values()), 6),
                   best_any_partition_mq=round(best_all, 6),
                   gap=round(best_all - max(curve.values()), 6))
    return row, lam, opt


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--devbench", type=Path, required=True)
    ap.add_argument("--realbench", type=Path, required=True)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    rows, lams, opts = [], [], []
    for lang, proj, path in devbench_projects(a.devbench):
        g = build_duty_graph(parse_class_diagram(path.read_text(encoding="utf-8")))
        r, l, o = analyse_graph("DevBench", f"{lang}/{proj}", g.W, g.owner)
        rows.append(r); lams.append(l); opts += [o] if o else []
    seen = set()
    for level, cat, proj, uml in realbench_projects(a.realbench):
        if proj in seen:
            continue
        diagram, _ = load_realbench(uml, uml.parent / "dag.json", True)
        if not diagram.classes:
            continue
        g = build_duty_graph(diagram)
        if g.n == 0:
            continue
        seen.add(proj)
        r, l, o = analyse_graph("RealBench", f"{level}/{proj}", g.W, g.owner)
        rows.append(r); lams.append(l); opts += [o] if o else []
    for fname, data in [("alternatives.csv", rows), ("lambda.csv", lams), ("optimality.csv", opts)]:
        keys = sorted({k for d in data for k in d}, key=lambda k: list(data[0]).index(k) if k in data[0] else 999)
        with open(OUT / fname, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(data)
    summ = {}
    for bench in ["DevBench", "RealBench"]:
        rs = [r for r in rows if r["benchmark"] == bench]
        ls = [l for l in lams if l["benchmark"] == bench]
        multi = [r for r in rs if r["G7_k"] > 1]
        s = dict(projects=len(rs), g7_split=len(multi), g7_single=len(rs) - len(multi),
                 g7_splits_a_class=sum(1 for r in rs if r["G7_classes_split"] > 0),
                 runtime_ms_median=round(float(np.median([r["runtime_ms"] for r in rs])), 2),
                 runtime_ms_max=round(float(np.max([r["runtime_ms"] for r in rs])), 2),
                 duties_max=max(r["duties"] for r in rs))
        for p in ["CCH", "CC", "GC", "IM", "LV", "S1"]:
            have = [r for r in rs if f"{p}_k" in r]
            s[p] = dict(same_k_as_g7=sum(1 for r in have if r[f"{p}_k"] == r["G7_k"]),
                        identical_team=sum(1 for r in have if r[f"{p}_ari_vs_g7"] >= 0.9999),
                        n=len(have),
                        single_agent=sum(1 for r in have if r[f"{p}_k"] == 1),
                        mean_ari_vs_g7_on_split=round(float(np.mean([r[f"{p}_ari_vs_g7"] for r in have if r["G7_k"] > 1])), 3)
                        if any(r["G7_k"] > 1 for r in have) else None,
                        splits_a_class=sum(1 for r in have if r[f"{p}_classes_split"] > 0),
                        mq_higher_than_g7=sum(1 for r in have if r[f"{p}_mq"] > r["G7_mq"] + 1e-9))
        s["lambda_changes_k"] = {str(l): sum(1 for x in ls if x[f"lambda_{l}"] != x["lambda_0.0"]) for l in LAMBDAS[1:]}
        o = [x for x in opts if x["benchmark"] == bench]
        s["exhaustive_check"] = dict(graphs=len(o), hierarchy_optimal=sum(1 for x in o if x["gap"] <= 1e-9),
                                     max_gap=max((x["gap"] for x in o), default=None))
        summ[bench] = s
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
