"""Exploratory, post hoc (added in v1.27 after an external pre-submission review): does the graph rule's
"one agent" verdict add anything over simple design-size rules? No model calls; uses saved results only.

  python scripts/detector_baselines.py --designs <folder with level1..level4 (uml_output is enough)>

Writes results/synthesis/detector_baselines.json and results/synthesis/project_table.csv.

A. Project table: the 20 Experiment 3 and 15 Experiment 4 projects, with design size (files, classes,
   module functions, duties, dependency edges, connected components), k*, and the mean pass rate and tokens
   of one agent (G2), the two-agent hierarchy cut (k = 2) where one was run, and the criterion's team (G7).
B. Matched one agent minus two-agent cut, by stratum (Experiment 3 only, same model and runs). The k = 2 cut is
   Hp in the single-agent stratum and G7 for the team projects with k* = 2; the three team projects with
   k* = 6, 8, 8 have no k = 2 run and are reported as missing (not substituted).
C. Label "one agent is enough" = one agent's pass rate is no more than the registered margin 0.10 below the
   two-agent cut's (one agent also used fewer tokens in every project). Rules that predict the label: always
   one agent; the graph rule (k* = 1); one-feature size thresholds, each threshold chosen by leave-one-project-
   out on the other projects only (maximise accuracy; ties: the smallest threshold). Accuracy with a 90%
   project bootstrap interval.
D. Policy value on all 35 gpt-6-luna projects: each rule decides "one agent" (use G2) or "split" (use the
   criterion's team G7 when k* > 1, or the hierarchy's two-agent cut Hp when k* = 1, the only split run there). Compared with always one agent; LOO thresholds as in C, chosen to maximise mean pass rate.
Seed 20261215, 10,000 resamples. Everything here is exploratory and labelled so in the paper.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import statistics as st
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from objectgraph.realbench_task import load_task          # noqa: E402
from objectgraph.graph import build_duty_graph            # noqa: E402

SEED, B, DELTA = 20261215, 10000, 0.10
FEATURES = ["files", "classes", "module_functions", "duties", "edges", "components"]


def boot_ci(vals, fn=st.mean, level=0.90, seed=SEED):
    rng = random.Random(seed)
    n = len(vals)
    s = sorted(fn([vals[rng.randrange(n)] for _ in range(n)]) for _ in range(B))
    return [round(s[int((1 - level) / 2 * B)], 4), round(s[int((1 + level) / 2 * B) - 1], 4)]


def design_features(designs: Path, task: str) -> dict:
    level, name = task.split("/", 1)
    d = next(p for p in (designs / level).glob(f"*/{name}") if p.is_dir())
    t = load_task(d)
    g = build_duty_graph(t["design"]["diagram"])
    A = (g.W > 0).astype(int)
    n = g.n
    seen, comps = set(), 0
    for i in range(n):                                     # connected components of the duty graph
        if i in seen:
            continue
        comps += 1
        stack = [i]
        while stack:
            j = stack.pop()
            if j in seen:
                continue
            seen.add(j)
            stack.extend(int(x) for x in np.nonzero(A[j])[0] if x not in seen)
    return {"files": t["mapping"]["files"], "classes": t["mapping"]["classes"],
            "module_functions": t["mapping"]["module_functions"], "duties_local": n,
            "edges": int(A.sum() // 2), "components": comps}


def per_condition(rows):
    out = {}
    for r in rows:
        out.setdefault(r["condition"], []).append(r)
    return {c: {"pass": st.mean(r["pass_rate"] for r in rs), "tokens": st.mean(r["tokens"] for r in rs),
                "k": rs[0].get("k"), "runs": len(rs)} for c, rs in out.items()}


def loo_threshold_predict(rows, feat, objective):
    """For each project, choose a threshold t on the OTHER projects ("one agent if feature <= t"),
    maximising objective(train_rows, t); then apply it to the held-out project."""
    preds = {}
    for i, r in enumerate(rows):
        train = rows[:i] + rows[i + 1:]
        cands = sorted({x[feat] for x in train}) + [max(x[feat] for x in train) + 1]
        best = max(cands, key=lambda t: (objective(train, feat, t), -t))
        preds[r["task"]] = r[feat] <= best
    return preds


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--designs", required=True)
    a = ap.parse_args()
    designs = Path(a.designs)

    sel3 = json.loads((ROOT / "results/experiment_3/exp3_selected.json").read_text())
    stratum = {k["task"]: s for s, ks in sel3["kept"].items() for k in ks}
    projects = []
    for exp, folder in (("3", "experiment_3"), ("4", "experiment_4")):
        for f in sorted((ROOT / "results" / folder).glob("level*.json")):
            d = json.loads(f.read_text())
            t = d["task"]
            if exp == "3" and t not in stratum:
                continue
            pc = per_condition(d["rows"])
            k2 = None
            if exp == "3":
                if stratum[t] == "single" and "Hp" in pc and pc["Hp"]["k"] == 2:
                    k2 = pc["Hp"]
                elif stratum[t] == "team" and pc["G7"]["k"] == 2:
                    k2 = pc["G7"]
            split = pc["G7"] if "G7" in pc else pc["Hp"]
            r0 = d["rows"][0]
            row = {"task": t, "experiment": exp, "stratum": stratum.get(t, "team"), "k_star": r0["k_star"],
                   "duties": r0["duties"], **design_features(designs, t),
                   "G2_pass": pc["G2"]["pass"], "G2_tokens": pc["G2"]["tokens"],
                   # the split a rule would use: the criterion's team when k* > 1, else the hierarchy's k = 2 cut (Hp)
                   "G7_pass": split["pass"], "G7_tokens": split["tokens"], "G7_k": split["k"],
                   "k2_pass": k2["pass"] if k2 else None, "k2_tokens": k2["tokens"] if k2 else None}
            projects.append(row)
    assert len(projects) == 35, len(projects)
    mism = [p["task"] for p in projects if p["duties"] != p["duties_local"]]

    # A. table
    out_dir = ROOT / "results" / "synthesis"
    with open(out_dir / "project_table.csv", "w", newline="") as fh:
        cols = ["task", "experiment", "stratum", "k_star", *FEATURES, "G2_pass", "k2_pass", "G7_pass", "G7_k",
                "G2_tokens", "k2_tokens", "G7_tokens"]
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for p in projects:
            w.writerow({c: (round(p[c], 4) if isinstance(p[c], float) else p[c]) for c in cols})

    # B. matched G2 - k2 by stratum (Experiment 3)
    e3 = [p for p in projects if p["experiment"] == "3"]
    matched = [p for p in e3 if p["k2_pass"] is not None]
    B_res = {}
    for name, grp in (("single (k* = 1)", [p for p in matched if p["stratum"] == "single"]),
                      ("team, k* = 2", [p for p in matched if p["stratum"] == "team"]),
                      ("all matched", matched)):
        dif = [p["G2_pass"] - p["k2_pass"] for p in grp]
        B_res[name] = {"projects": len(grp), "mean_G2_minus_k2": round(st.mean(dif), 4),
                       "ci90": boot_ci(dif) if len(grp) > 1 else None,
                       "G2_better": sum(x > 1e-9 for x in dif), "ties": sum(abs(x) <= 1e-9 for x in dif),
                       "k2_better": sum(x < -1e-9 for x in dif),
                       "G2_fewer_tokens": sum(p["G2_tokens"] < p["k2_tokens"] for p in grp)}
    s_d = [p["G2_pass"] - p["k2_pass"] for p in matched if p["stratum"] == "single"]
    t_d = [p["G2_pass"] - p["k2_pass"] for p in matched if p["stratum"] == "team"]
    rng = random.Random(SEED + 7)
    contrast = sorted(st.mean([rng.choice(s_d) for _ in s_d]) - st.mean([rng.choice(t_d) for _ in t_d]) for _ in range(B))
    B_res["contrast_single_minus_team"] = {"value": round(st.mean(s_d) - st.mean(t_d), 4),
                                           "ci90": [round(contrast[int(0.05 * B)], 4), round(contrast[int(0.95 * B) - 1], 4)]}
    B_res["missing_k2"] = sorted(p["task"] for p in e3 if p["k2_pass"] is None)

    # C. label and rules (matched Experiment 3 projects)
    for p in matched:
        p["label_one_enough"] = p["G2_pass"] >= p["k2_pass"] - DELTA

    def acc_obj(train, feat, t):
        return sum((x[feat] <= t) == x["label_one_enough"] for x in train)

    rules = {"always one agent": {p["task"]: True for p in matched},
             "graph rule (k* = 1)": {p["task"]: p["k_star"] == 1 for p in matched}}
    for f in FEATURES:
        rules[f"{f} <= t (LOO)"] = loo_threshold_predict(matched, f, acc_obj)
    C_res = {"projects": len(matched), "label_one_enough": sum(p["label_one_enough"] for p in matched), "rules": {}}
    for name, pred in rules.items():
        hits = [1.0 if pred[p["task"]] == p["label_one_enough"] else 0.0 for p in matched]
        said_one = [p for p in matched if pred[p["task"]]]
        said_split = [p for p in matched if not pred[p["task"]]]
        C_res["rules"][name] = {
            "accuracy": round(st.mean(hits), 4), "accuracy_ci90": boot_ci(hits),
            "says_one_agent": len(said_one),
            "precision_one_agent": round(st.mean(p["label_one_enough"] for p in said_one), 4) if said_one else None,
            "says_split": len(said_split),
            "split_was_needed": sum(not p["label_one_enough"] for p in said_split)}

    # D. policy value over all 35 projects
    def value(p, one):
        return p["G2_pass"] if one else p["G7_pass"]

    def mean_obj(train, feat, t):
        return st.mean(value(x, x[feat] <= t) for x in train)

    pol = {"always one agent": {p["task"]: True for p in projects},
           "graph rule (k* = 1 -> one agent)": {p["task"]: p["k_star"] == 1 for p in projects}}
    for f in FEATURES:
        pol[f"{f} <= t (LOO)"] = loo_threshold_predict(projects, f, mean_obj)
    D_res = {"projects": len(projects), "policies": {}}
    for name, pred in pol.items():
        v = [value(p, pred[p["task"]]) for p in projects]
        tok = [p["G2_tokens"] if pred[p["task"]] else p["G7_tokens"] for p in projects]
        diff = [vv - p["G2_pass"] for vv, p in zip(v, projects)]
        D_res["policies"][name] = {"mean_pass": round(st.mean(v), 4), "minus_always_one": round(st.mean(diff), 4),
                                   "minus_always_one_ci90": boot_ci(diff), "chose_one_agent": sum(pred.values()),
                                   "mean_tokens": round(st.mean(tok))}
    best = [max(p["G2_pass"], p["G7_pass"]) for p in projects]
    D_res["oracle_best_of_two (descriptive)"] = {"mean_pass": round(st.mean(best), 4),
                                                 "projects_where_G7_beat_G2": sum(p["G7_pass"] > p["G2_pass"] + 1e-9 for p in projects)}
    rho = {}
    for f in FEATURES:
        x = np.array([p[f] for p in projects], float)
        y = np.array([p["G7_pass"] - p["G2_pass"] for p in projects], float)
        rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
        rho[f] = round(float(np.corrcoef(rx, ry)[0, 1]), 3)
    D_res["spearman_feature_vs_team_minus_one"] = rho

    out = {"note": "exploratory, post hoc (v1.27); not registered", "duty_count_mismatches": mism,
           "A_projects": len(projects), "B_matched_one_vs_two": B_res, "C_no_split_label": C_res,
           "D_policy_value": D_res}
    (out_dir / "detector_baselines.json").write_text(json.dumps(out, indent=2))
    print(json.dumps({k: v for k, v in out.items() if k != "A_projects"}, indent=1)[:6000])


if __name__ == "__main__":
    main()
