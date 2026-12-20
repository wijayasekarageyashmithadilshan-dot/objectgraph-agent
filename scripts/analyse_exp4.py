"""Experiment 4 (plan v1.15): registered analysis, written before any Experiment 4 model call.

Contract-first teams. Unit of analysis: project (runs averaged within project). Pools: A (fresh large
RealBench team designs, 9 <= k* <= 20) and B (the nine Experiment 2 tasks, never run with this model's
contract conditions). Primary analysis pools A and B; each pool is also reported alone.

Registered comparisons (90% project-bootstrap intervals, exact one-sided sign-flip tests, Holm over Q1-Q3):
  Q1  pass(G7c) - pass(G7) > 0                       contracts make the criterion's team more correct
  Q2  integ(G7) - integ(G7c) > 0                     contracts reduce integration failures (share of runs)
  Q3  pass(G7c) - pass(G2) > 0                       a contract team beats a single agent
Reported without a test: G7c - G2c (non-inferiority margin 0.10), G2c - G2, the interaction
(G7c - G7) - (G2c - G2), and median token ratios with 95% intervals. Floor projects (no condition passes
any test) are kept and a sensitivity analysis without them is reported for every comparison.
Integration failure uses the classifier of scripts/diagnose_exp3.py unchanged.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyse_exp3 as A                                          # noqa: E402
from diagnose_exp3 import classify                                # noqa: E402


def integ_share(runs: Path, task: str, cond: str) -> float | None:
    """Share of a condition's runs that failed at integration.

    Uses the raw runs when they are present. Without them (a fresh clone), it reads the same
    per-run categories from results/experiment_4/diagnosis.csv, written by diagnose_exp3.classify.
    """
    d = runs / task.replace("/", "__") / cond
    if not runs.exists():
        import csv
        rows = [r for r in csv.DictReader(open(ROOT / "results/experiment_4/diagnosis.csv"))
                if r["project"] == task and r["condition"] == cond]
        return statistics.mean(int(r["category"] == "integration") for r in rows) if rows else None
    vals = []
    for f in sorted(d.glob("run*/summary.json")):
        s = json.loads(f.read_text())
        sc = json.loads((f.parent / "score.json").read_text()) if (f.parent / "score.json").exists() else {}
        vals.append(int(classify(s, sc)[0] == "integration"))
    return statistics.mean(vals) if vals else None


def paired(diffs):
    """Same bootstrap (10,000 resamples, seed 20261215) and sign-flip test as Experiment 3."""
    return statistics.mean(diffs), A.boot(list(diffs), statistics.mean, 0.90, A.SEED), round(A.sign_flip(list(diffs)), 4)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=ROOT / "results" / "experiment_4")
    ap.add_argument("--runs", type=Path, default=ROOT / "runs" / "experiment_4")
    a = ap.parse_args()
    plan = yaml.safe_load((ROOT / "prereg" / "plan.yaml").read_text())["experiment_4"]
    m = plan["margins"]
    proj = A.load(a.results)
    pools = plan["pools"]
    tasks = {p: [t for t in proj if t in set(pools[p])] for p in pools}
    tasks["pooled"] = tasks["A"] + tasks["B"]
    floor = [t for t in tasks["pooled"] if all(v["pass"] == 0 for k, v in proj[t].items() if not k.startswith("_"))]
    out = {"tasks": tasks, "floor_projects": floor, "questions": {}, "sensitivity_without_floor": {}}
    for scope, ts_all in (("questions", tasks["pooled"]), ("sensitivity_without_floor", [t for t in tasks["pooled"] if t not in floor])):
        q = {}
        for pool in ("pooled", "A", "B"):
            ts = [t for t in ts_all if pool == "pooled" or t in tasks[pool]]
            if len(ts) < 2:
                continue
            q[f"{pool}_Q1_G7c_vs_G7"] = A.compare(proj, ts, "G7c", "G7", m)
            q[f"{pool}_Q3_G7c_vs_G2"] = A.compare(proj, ts, "G7c", "G2", m)
            q[f"{pool}_G7c_vs_G2c"] = A.compare(proj, ts, "G7c", "G2c", m)
            q[f"{pool}_G2c_vs_G2"] = A.compare(proj, ts, "G2c", "G2", m)
            inter = [(proj[t]["G7c"]["pass"] - proj[t]["G7"]["pass"]) - (proj[t]["G2c"]["pass"] - proj[t]["G2"]["pass"])
                     for t in ts if all(c in proj[t] for c in ("G7c", "G7", "G2c", "G2"))]
            if inter:
                mu, ci, p = paired(inter)
                q[f"{pool}_interaction"] = {"projects": len(inter), "mean": round(mu, 4), "ci90": ci, "sign_flip_p_one_sided": p}
            di = []
            for t in ts:
                g7, g7c = integ_share(a.runs, t, "G7"), integ_share(a.runs, t, "G7c")
                if g7 is not None and g7c is not None:
                    di.append(g7 - g7c)
            if di:
                mu, ci, p = paired(di)
                q[f"{pool}_Q2_integration_G7_minus_G7c"] = {"projects": len(di), "mean": round(mu, 4), "ci90": ci,
                                                           "wins": int(sum(x > 0 for x in di)), "losses": int(sum(x < 0 for x in di)),
                                                           "sign_flip_p_one_sided": p}
        out[scope] = q
    fam = {k: out["questions"][k]["sign_flip_p_one_sided"] for k in
           ("pooled_Q1_G7c_vs_G7", "pooled_Q2_integration_G7_minus_G7c", "pooled_Q3_G7c_vs_G2") if k in out["questions"]}
    order = sorted(fam, key=fam.get); holm, prev = {}, 0.0
    for i, k in enumerate(order):
        prev = max(prev, min(1.0, (len(order) - i) * fam[k])); holm[k] = round(prev, 4)
    out["holm"] = holm
    a.results.mkdir(parents=True, exist_ok=True)
    (a.results / "summary.json").write_text(json.dumps(out, indent=2))
    lines = ["# Experiment 4 (registered analysis)", "", f"Pool A: {len(tasks['A'])}, pool B: {len(tasks['B'])}, floor: {len(floor)}", ""]
    for k, v in out["questions"].items():
        lines.append(f"- {k}: " + json.dumps({kk: vv for kk, vv in v.items() if kk != 'per_project'}))
    lines.append(""); lines.append(f"Holm: {holm}")
    (a.results / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
