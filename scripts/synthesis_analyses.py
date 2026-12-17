"""Exploratory synthesis analyses (NOT registered), added in paper v1.23 after every registered analysis.

No model calls: everything is computed from the saved project-level results. Nothing here changes a
registered result; each output is labelled exploratory in the paper and in prereg/deviations.md.

  python scripts/synthesis_analyses.py        -> results/synthesis/summary.json

1. Team (G7) minus one agent (G2) in every agent experiment, and the same-model pooled estimate
   (Experiment 3 team stratum + Experiment 4, gpt-6-luna, 21 distinct projects), each with a 90%
   project-bootstrap interval and an equivalence reading against the registered margin of 0.10.
2. The criterion's policy (one agent when k* = 1, its team when k* > 1) against always using one agent:
   registered in Experiment 3 (Q2), extended descriptively to all 35 gpt-6-luna projects.
3. Minimum detectable effect of every registered test (80% power, one-sided alpha 0.05, normal
   approximation on project-level differences).
4. Leave-one-project-out robustness of the only significant registered result (Experiment 3, G2 - Hp).
5. Design size and the team effect: Spearman correlation of G7 - G2 with the number of duties.
6. The single agent and its output limit: share of G2 runs that left expected files unwritten or were
   stopped by the token budget.
"""
from __future__ import annotations

import json
import statistics as st
import sys
from pathlib import Path

import yaml
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyse_exp3 as A                                          # noqa: E402

import numpy as np                                                # noqa: E402


def fast_sign_flip(d):
    """Exact one-sided sign-flip p-value, identical to analyse_exp3.sign_flip but vectorised.

    Zero differences do not change any signed sum, so they are dropped. Above 25 non-zero
    differences a Monte Carlo estimate with 2,000,000 sign draws (seed 20261215) is used.
    """
    x = np.array([v for v in d if abs(v) > 1e-12])
    obs = float(np.sum(d))
    if len(x) == 0:
        return 1.0
    if len(x) <= 25:
        sums = np.zeros(1)
        for v in x:
            sums = np.concatenate([sums + v, sums - v])
        return float(np.mean(sums >= obs - 1e-12))
    rng = np.random.default_rng(20261215)
    hits = 0
    for _ in range(20):
        s = rng.choice([-1.0, 1.0], size=(100000, len(x))) @ x
        hits += int(np.sum(s >= obs - 1e-12))
    return hits / 2000000


A.sign_flip = fast_sign_flip

DELTA = 0.10
Z = stats.norm.ppf(0.95) + stats.norm.ppf(0.80)


def rows(res: Path):
    for f in sorted(res.glob("level*.json")):
        d = json.loads(f.read_text())
        for r in d["rows"]:
            yield d["task"], r


def duties(res: Path) -> dict:
    return {t: r["duties"] for t, r in rows(res)}


def diffs(proj, tasks, a, b):
    return [proj[t][a]["pass"] - proj[t][b]["pass"] for t in tasks if a in proj[t] and b in proj[t]]


def mde(d):
    return round(Z * st.stdev(d) / len(d) ** 0.5, 3) if len(d) > 2 else None


def equivalence(ci):
    lo, hi = ci
    if lo > -DELTA and hi < DELTA:
        return "equivalent within 0.10"
    if hi < 0:
        return "worse"
    if lo > 0:
        return "better"
    if lo <= -DELTA:
        return "inconclusive (a loss of 0.10 or more is not excluded)"
    return "inconclusive (a gain of 0.10 or more is not excluded)"


def summarise(proj, tasks, a, b, margins):
    c = A.compare(proj, tasks, a, b, margins)
    d = diffs(proj, tasks, a, b)
    return {"projects": c["projects"], "wins": c["wins"], "losses": c["losses"], "mean": c["mean_pass_diff"],
            "ci90": c["pass_diff_ci90"], "reading": equivalence(c["pass_diff_ci90"]),
            "median_token_ratio": c["median_token_ratio"], "token_ratio_ci95": c["token_ratio_ci95"],
            "sign_flip_p_one_sided": c["sign_flip_p_one_sided"], "mde_80": mde(d)}


def main() -> None:
    plan = yaml.safe_load((ROOT / "prereg/plan.yaml").read_text())
    m3, m4 = plan["experiment_3"]["margins"], plan["experiment_4"]["margins"]
    r3, r4 = ROOT / "results/experiment_3", ROOT / "results/experiment_4"
    p3, p4 = A.load(r3), A.load(r4)
    dev = set(plan["experiment_3"]["development_tasks"])
    ev3 = [t for t in p3 if t not in dev]
    team3 = [t for t in ev3 if p3[t]["_k_star"] > 1]
    single3 = [t for t in ev3 if p3[t]["_k_star"] == 1]
    all4 = list(p4)
    out = {"note": "Exploratory, not registered. No model calls.", "margin": DELTA}

    # 1. team minus one agent, every experiment
    pair = json.loads((ROOT / "results/reanalysis/paired_summary.json").read_text())["paired"]
    forest = []
    for key, label, model in (("deepseek-v4.1-flash", "Experiment 2", "DeepSeek V4.1 Flash"),
                              ("nemotron-3-ultra", "Experiment 2b", "Nemotron 3 Ultra")):
        g = pair[key]["G2"]
        forest.append({"experiment": label, "model": model, "projects": g["n_projects"], "wins": g["wins"],
                       "losses": g["losses"], "mean": round(g["mean_diff_pass"], 4), "ci90": g["mean_diff_pass_ci90"],
                       "reading": equivalence(g["mean_diff_pass_ci90"]), "median_token_ratio": g["median_of_ratios"]})
    e3 = summarise(p3, team3, "G7", "G2", m3)
    e4 = summarise(p4, all4, "G7", "G2", m4)
    forest.append({"experiment": "Experiment 3 (team stratum)", "model": "gpt-6-luna", **e3})
    forest.append({"experiment": "Experiment 4", "model": "gpt-6-luna", **e4})
    pooled = {f"e3:{t}": p3[t] for t in team3} | {f"e4:{t}": p4[t] for t in all4}
    pl = summarise(pooled, list(pooled), "G7", "G2", m3)
    forest.append({"experiment": "Experiments 3 and 4 pooled", "model": "gpt-6-luna", **pl})
    out["team_minus_one_agent"] = forest

    # 2. the criterion's policy against always one agent
    for t in ev3:
        p3[t]["P"] = p3[t]["G7"] if t in team3 else p3[t]["G2"]
    for t in all4:
        p4[t]["P"] = p4[t]["G7"]
    both = {f"e3:{t}": p3[t] for t in ev3} | {f"e4:{t}": p4[t] for t in all4}
    out["policy_vs_always_one_agent"] = {
        "experiment_3_registered_Q2": summarise(p3, ev3, "P", "G2", m3),
        "all_gpt6luna_projects": summarise(both, list(both), "P", "G2", m3),
        "projects_where_policy_differs_from_one_agent": len(team3) + len(all4)}

    # 3. minimum detectable effects of the registered tests
    reg = {"Exp3 Q4: G2 - Hp (single stratum)": diffs(p3, single3, "G2", "Hp"),
           "Exp3 Q1: G7 - G4a (team stratum)": diffs(p3, team3, "G7", "G4a"),
           "Exp3 Q2: policy - G2 (all)": diffs(p3, ev3, "P", "G2"),
           "Exp3: G7 - G2 (team stratum)": diffs(p3, team3, "G7", "G2"),
           "Exp4 Q1: G7c - G7": diffs(p4, all4, "G7c", "G7"),
           "Exp4 Q3: G7c - G2": diffs(p4, all4, "G7c", "G2"),
           "Exp3+4 pooled: G7 - G2": diffs(pooled, list(pooled), "G7", "G2")}
    out["minimum_detectable_effect_80"] = {k: {"projects": len(v), "sd": round(st.stdev(v), 3), "mde": mde(v)}
                                          for k, v in reg.items()}

    # 4. leave-one-project-out for the significant registered result
    loo = []
    for drop in single3:
        keep = [t for t in single3 if t != drop]
        c = A.compare(p3, keep, "G2", "Hp", m3)
        loo.append({"dropped": drop, "mean": c["mean_pass_diff"], "ci90": c["pass_diff_ci90"],
                    "p_one_sided": c["sign_flip_p_one_sided"]})
    out["loo_exp3_G2_minus_Hp"] = {"min_mean": min(x["mean"] for x in loo), "max_mean": max(x["mean"] for x in loo),
                                   "min_lower_bound": min(x["ci90"][0] for x in loo),
                                   "all_lower_bounds_above_zero": all(x["ci90"][0] > 0 for x in loo),
                                   "max_p_one_sided": max(x["p_one_sided"] for x in loo), "runs": loo}

    # 5. design size and the team effect (same model, 21 team projects)
    du = {f"e3:{t}": v for t, v in duties(r3).items()} | {f"e4:{t}": v for t, v in duties(r4).items()}
    ks = list(pooled)
    rho, p = stats.spearmanr([du[k] for k in ks], [pooled[k]["G7"]["pass"] - pooled[k]["G2"]["pass"] for k in ks])
    rho2, p2 = stats.spearmanr([du[k] for k in both], [both[k]["G2"]["pass"] for k in both])
    out["size_and_team_effect"] = {"projects": len(ks), "duties_range": [min(du[k] for k in ks), max(du[k] for k in ks)],
                                   "duties_max_all35": max(du[k] for k in both), "projects_all": len(both),
                                   "spearman_duties_vs_G7_minus_G2": [round(rho, 3), round(p, 3)],
                                   "spearman_duties_vs_G2_pass_all35": [round(rho2, 3), round(p2, 3)]}

    # 6. the single agent and its output limit
    g2 = [(t, r) for res in (r3, r4) for t, r in rows(res) if r["condition"] == "G2" and t not in dev]
    missing = [1 for _, r in g2 if set(r.get("source_files_expected") or []) - set(r.get("files_written") or [])]
    stopped = [1 for _, r in g2 if r.get("stopped_by_budget")]
    out["single_agent_output"] = {"runs": len(g2), "runs_with_expected_files_missing": len(missing),
                                  "runs_stopped_by_budget": len(stopped),
                                  "max_output_tokens_one_call": max(r["output_tokens"] for _, r in g2),
                                  "completion_limit": 16000}
    dst = ROOT / "results/synthesis"
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "loo_exp3_G2_minus_Hp"}, indent=1))
    print(json.dumps({k: v for k, v in out["loo_exp3_G2_minus_Hp"].items() if k != "runs"}))


if __name__ == "__main__":
    main()
