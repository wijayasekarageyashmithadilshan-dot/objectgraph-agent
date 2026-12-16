"""Exploratory analyses requested by external reviewers (added after the Experiment 3 results).

1. Best tested size ("oracle among tested sizes"): for each project, the condition with the highest mean pass
   rate among the sizes along the criterion's own hierarchy that were run (k = 1, k* - 1, k*, k* + 1), and the
   criterion's shortfall from it. Picking the best of noisy means favours the oracle; this is an upper bound.
2. Design coupling vs run-time integration failure: across all multi-agent runs, the cut weight of the team
   (design coupling between agents) against whether the run failed by integration (diagnosis.csv).
Writes results/experiment_3/oracle_coupling.json.
"""
import csv, json, statistics
from pathlib import Path
from scipy.stats import spearmanr, mannwhitneyu
ROOT = Path(__file__).resolve().parents[1]
res = ROOT / "results/experiment_3"
diag = {(r["project"], r["condition"], r["run_id"]): r for r in csv.DictReader(open(res / "diagnosis.csv"))}

per, regrets, picked_best, n = [], [], 0, 0
cuts, integ = [], []
for f in sorted(res.glob("level*.json")):
    d = json.loads(f.read_text())
    rows = d["rows"]; ks = rows[0]["k_star"]
    by = {}
    for r in rows:
        by.setdefault(r["condition"], []).append(r)
        if r["k"] > 1 and r["condition"] in ("G7", "G4", "G4a", "Hm", "Hp", "GC", "G6"):
            dg = diag.get((r["project"], r["condition"], str(r["run_id"])))
            if dg:
                cuts.append(r["cut"] / max(r["duties"], 1)); integ.append(int(dg["category"] == "integration"))
    hier = {"G2": 1}
    if ks > 1:
        hier.update({"Hm": None, "G7": ks, "Hp": None})
    else:
        hier.update({"Hp": None})
    means = {}
    for c in hier:
        if c in by:
            means[c] = (by[c][0]["k"], statistics.mean(r["pass_rate"] for r in by[c]))
    crit = "G7" if ks > 1 else "G2"
    best = max(v[1] for v in means.values())
    if best == 0:
        continue                                  # floor project: every size passes nothing
    n += 1
    reg = best - means[crit][1]
    regrets.append(reg); picked_best += int(reg <= 1e-9)
    per.append({"task": d["task"], "k_star": ks, "sizes": {c: {"k": v[0], "pass": round(v[1], 3)} for c, v in means.items()},
                "criterion_pass": round(means[crit][1], 3), "best_tested_pass": round(best, 3), "shortfall": round(reg, 3)})
team = [p for p in per if p["k_star"] > 1]; single = [p for p in per if p["k_star"] == 1]
rho, p_rho = spearmanr(cuts, integ)
fail_cut = [c for c, i in zip(cuts, integ) if i]; ok_cut = [c for c, i in zip(cuts, integ) if not i]
out = {"projects_with_signal": n,
       "criterion_size_is_best_tested": {"all": picked_best, "single": sum(p["shortfall"] <= 1e-9 for p in single),
                                         "team": sum(p["shortfall"] <= 1e-9 for p in team),
                                         "n_single": len(single), "n_team": len(team)},
       "mean_shortfall": {"single": round(statistics.mean(p["shortfall"] for p in single), 3),
                          "team": round(statistics.mean(p["shortfall"] for p in team), 3)},
       "per_project": per,
       "coupling_vs_integration": {"runs": len(cuts), "integration_failures": sum(integ),
                                   "spearman_rho": round(rho, 3), "p": round(p_rho, 4),
                                   "median_cut_per_duty_failed": round(statistics.median(fail_cut), 3),
                                   "median_cut_per_duty_other": round(statistics.median(ok_cut), 3),
                                   "mannwhitney_p": round(mannwhitneyu(fail_cut, ok_cut).pvalue, 4)}}
(res / "oracle_coupling.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != "per_project"}, indent=1))
for p in team: print(p["task"], p["sizes"], "shortfall", p["shortfall"])
