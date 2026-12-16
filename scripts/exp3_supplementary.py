"""Supplementary analyses for Experiment 3 (added after the results; reported as such).

1. Floor sensitivity for every registered question. The registered floor rule asks for a sensitivity analysis
   without projects that pass no test in any condition; analyse_exp3.py computed it for Q1 only, but the three
   floor projects are all in the single-agent stratum. Same functions and margins as the registered analysis.
2. Run-to-run variability: within-project standard deviation of pass rate over the three runs of each condition.
3. Exploratory: k* of the team-stratum designs under the optional per-agent penalty lambda, read from
   results/alternatives/lambda.csv (computed on 15 Dec 2026, before any Experiment 3 call).
Writes results/experiment_3/supplementary.json.
"""
import csv, json, statistics, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import yaml
import analyse_exp3 as A

res = ROOT / "results/experiment_3"
plan = yaml.safe_load((ROOT / "prereg/plan.yaml").read_text())["experiment_3"]
m = plan["margins"]
proj = A.load(res)
dev = set(plan["development_tasks"])
ev = [t for t in proj if t not in dev]
team = [t for t in ev if proj[t]["_k_star"] > 1]
single = [t for t in ev if proj[t]["_k_star"] == 1]
for t in ev:
    proj[t]["P"] = proj[t]["G7"] if t in team and "G7" in proj[t] else proj[t].get("G2")
summary = json.loads((res / "summary.json").read_text())
floor = set(summary["floor_projects"])
evf = [t for t in ev if t not in floor]; tf = [t for t in team if t not in floor]; sf = [t for t in single if t not in floor]
spec = {"Q1_G7_vs_G4a": (tf, "G7", "G4a"), "Q1_G7_vs_G4": (tf, "G7", "G4"), "Q2_team_G7_vs_G2": (tf, "G7", "G2"),
        "Q2_all_P_vs_G2": (evf, "P", "G2"), "Q2_all_P_vs_G8": (evf, "P", "G8"), "Q2_team_G7_vs_G8": (tf, "G7", "G8"),
        "Q2_single_G2_vs_G8": (sf, "G2", "G8"), "Q3_Hm_vs_G7": (tf, "Hm", "G7"), "Q3_Hp_vs_G7": (tf, "Hp", "G7"),
        "Q4_G2_vs_Hp": (sf, "G2", "Hp"), "Q4_G2_vs_G4a": (sf, "G2", "G4a"), "Q4_G2_vs_GC": (sf, "G2", "GC")}
sens = {k: {kk: vv for kk, vv in A.compare(proj, ts, a, b, m).items() if kk != "per_project"} for k, (ts, a, b) in spec.items()}

# run-to-run variability from the per-task result files
sds, zero_flip = [], 0
for f in sorted(res.glob("level*.json")):
    d = json.loads(f.read_text())
    by = {}
    for r in d["rows"]:
        if r.get("same_as"):
            continue
        by.setdefault(r["condition"], []).append(r["pass_rate"])
    for c, v in by.items():
        if len(v) >= 2:
            sds.append(statistics.pstdev(v))
            zero_flip += int(min(v) == 0 < max(v))
var = {"conditions_with_repeats": len(sds), "median_sd": round(statistics.median(sds), 3),
       "max_sd": round(max(sds), 3), "conditions_with_zero_and_nonzero_runs": zero_flip}

lam = {}
for r in csv.DictReader(open(ROOT / "results/alternatives/lambda.csv")):
    if r["benchmark"] == "RealBench" and r["project"] in team:
        lam[r["project"]] = {k.replace("lambda_", ""): int(v) for k, v in r.items() if k.startswith("lambda_")}
out = {"floor_projects": sorted(floor), "sensitivity_without_floor": sens, "run_variability": var,
       "lambda_kstar_team_stratum": lam}
(res / "supplementary.json").write_text(json.dumps(out, indent=1))
for k, v in sens.items():
    print(f"{k:22} n={v['projects']:2} W/L={v['wins']}/{v['losses']} diff={v['mean_pass_diff']:+.3f} {v['pass_diff_ci90']} p={v['sign_flip_p_one_sided']}")
print(var); print(json.dumps(lam))
