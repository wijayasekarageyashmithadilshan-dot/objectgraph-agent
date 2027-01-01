"""Experiment 7 (plan v1.21): the Experiment 3 comparison of one agent with two-agent splits, repeated on the same
20 RealBench projects with a second model (deepseek/deepseek-v4.1-flash-1214-free).

R1 (confirmatory): single stratum, G2 - Hp, one-sided exact sign-flip test, alpha 0.05.
R2-R4 (descriptive): team stratum (G2 - G7, G2 - H2), the criterion's policy against one agent, and the
per-project comparison with Experiment 3 (gpt-6-luna).

  python scripts/analyse_exp7.py --results results/experiment_7
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from analyse_exp3 import boot, compare, load, sign_flip, SEED   # noqa: E402  (same statistics as Experiment 3)

MARGINS = {"delta_pass": 0.10, "meaningful_saving": 0.15}
ALPHA = 0.05


def policy(proj: dict, t: str) -> dict | None:
    return proj[t].get("G2") if proj[t]["_k_star"] == 1 else proj[t].get("G7")


def floor(proj: dict, t: str, conds: list[str]) -> bool:
    return all(proj[t][c]["pass"] == 0 for c in conds if c in proj[t])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(ROOT / "results" / "experiment_7"))
    ap.add_argument("--exp3", default=str(ROOT / "results" / "experiment_3"))
    a = ap.parse_args()
    res = Path(a.results)
    sel = json.loads((res / "exp7_selected.json").read_text())
    single = [k["task"] for k in sel["kept"]["single"]]
    team = [k["task"] for k in sel["kept"]["team"]]
    e7 = load(res)
    e3 = load(Path(a.exp3))

    s_tasks = [t for t in single if t in e7]
    t_tasks = [t for t in team if t in e7]
    r1 = compare(e7, s_tasks, "G2", "Hp", MARGINS)
    if r1:
        r1["replicated_p_lt_0_05"] = r1["sign_flip_p_one_sided"] < ALPHA
        r1["direction_replicated"] = r1["mean_pass_diff"] > 0
        r1["split_beats_one_agent"] = r1["pass_diff_ci90"][1] < 0
        nf = [t for t in s_tasks if not floor(e7, t, ["G2", "Hp"])]
        r1["without_floor_projects"] = compare(e7, nf, "G2", "Hp", MARGINS)
        r1["floor_projects"] = [t for t in s_tasks if floor(e7, t, ["G2", "Hp"])]

    r2 = {"G2_vs_G7": compare(e7, t_tasks, "G2", "G7", MARGINS),
          "G2_vs_H2": compare(e7, t_tasks, "G2", "H2", MARGINS)}

    allt = [t for t in single + team if t in e7 and "G2" in e7[t] and policy(e7, t)]
    dp = [e7[t]["G2"]["pass"] - policy(e7, t)["pass"] for t in allt]
    r3 = {"projects": len(allt), "mean_G2_minus_policy": round(st.mean(dp), 4) if dp else None,
          "ci90": boot(dp, st.mean, 0.90, SEED) if len(dp) >= 2 else None,
          "one_agent_more_tests": sum(x > 1e-9 for x in dp), "ties": sum(abs(x) <= 1e-9 for x in dp)}

    r4 = []
    for t in single + team:
        split = "Hp" if t in single else "G7"
        if t in e7 and t in e3 and all(c in e7[t] for c in ("G2", split)) and all(c in e3[t] for c in ("G2", split)):
            d7 = e7[t]["G2"]["pass"] - e7[t][split]["pass"]
            d3 = e3[t]["G2"]["pass"] - e3[t][split]["pass"]
            r4.append({"task": t, "split": split, "exp3_gpt6luna": round(d3, 4), "exp7_deepseek": round(d7, 4),
                       "same_sign": (d3 > 1e-9 and d7 > 1e-9) or (d3 < -1e-9 and d7 < -1e-9)
                                    or (abs(d3) <= 1e-9 and abs(d7) <= 1e-9)})

    missing = [t for t in single + team if t not in e7]
    out = {"plan": "v1.21", "model": "deepseek/deepseek-v4.1-flash-1214-free", "missing_projects": missing,
           "R1_single_G2_minus_Hp": r1, "R2_team": r2, "R3_policy_overall": r3,
           "R4_cross_model": {"projects": len(r4), "same_sign": sum(x["same_sign"] for x in r4), "per_project": r4}}
    (res / "summary.json").write_text(json.dumps(out, indent=2))

    print(f"Experiment 7 (plan v1.21), model {out['model']}")
    if missing:
        print(f"Missing projects: {missing}")
    if r1:
        print(f"- R1 single stratum ({r1['projects']} projects): G2 - Hp = {r1['mean_pass_diff']:+.3f} "
              f"90% CI {r1['pass_diff_ci90']}, {r1['wins']} wins / {r1['projects'] - r1['wins'] - r1['losses']} ties / "
              f"{r1['losses']} losses, sign-flip p (one-sided) = {r1['sign_flip_p_one_sided']}; "
              f"replicated: {r1['replicated_p_lt_0_05']}; one agent non-inferior: {r1['non_inferior']}; "
              f"median token ratio G2/Hp = {r1['median_token_ratio']}")
    for k, v in r2.items():
        if v:
            print(f"- R2 team {k} ({v['projects']} projects): {v['mean_pass_diff']:+.3f} 90% CI {v['pass_diff_ci90']}, "
                  f"{v['wins']}/{v['projects'] - v['wins'] - v['losses']}/{v['losses']}")
    if r3["projects"]:
        print(f"- R3 G2 - policy ({r3['projects']} projects): {r3['mean_G2_minus_policy']:+.3f} 90% CI {r3['ci90']}")
    print(f"- R4 same sign as Experiment 3 on {out['R4_cross_model']['same_sign']} of {len(r4)} projects")


if __name__ == "__main__":
    main()
