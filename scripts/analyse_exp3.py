"""Registered analysis of Experiment 3 (plan v1.13). Written before any Experiment 3 call.

  python scripts/analyse_exp3.py --results results/experiment_3

Unit of analysis: the project. Random-team conditions (G4, G4a) are averaged over
their three runs within a project first. Intervals: project bootstrap (10,000
resamples, seed 20261215). Exact one-sided sign-flip tests are secondary; p > 0.05
is never read as parity. Development tasks are reported apart and never pooled.
Writes summary.json and summary.md next to the results.
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
import statistics as st
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
B, SEED = 10000, 20261215


def load(res: Path) -> dict:
    proj = {}
    for f in sorted(res.glob("level*.json")):
        d = json.loads(f.read_text())
        if not d["rows"]:          # every run failed at the provider: the project has no scored run (Exp. 7 rule)
            continue
        by = {}
        for r in d["rows"]:
            by.setdefault(r["condition"], []).append(r)
        proj[d["task"]] = {c: {"pass": st.mean(x["pass_rate"] for x in rs), "tokens": st.mean(x["tokens"] for x in rs),
                               "k": rs[0]["k"], "runs": len(rs)} for c, rs in by.items()}
        proj[d["task"]]["_k_star"] = d["rows"][0]["k_star"]
    return proj


def boot(vals, fn, level, seed):
    rng = random.Random(seed)
    n = len(vals)
    s = sorted(fn([vals[rng.randrange(n)] for _ in range(n)]) for _ in range(B))
    return [round(s[int((1 - level) / 2 * B)], 4), round(s[int((1 + level) / 2 * B) - 1], 4)]


def sign_flip(d):
    obs = sum(d)
    return sum(sum(s * x for s, x in zip(sg, d)) >= obs - 1e-12 for sg in itertools.product([1, -1], repeat=len(d))) / 2 ** len(d)


def compare(proj: dict, tasks: list[str], a: str, b: str, margins: dict) -> dict | None:
    pairs = [(t, proj[t][a], proj[t][b]) for t in tasks if a in proj[t] and b in proj[t]]
    if len(pairs) < 2:
        return None
    dp = [x["pass"] - y["pass"] for _, x, y in pairs]
    rt = [x["tokens"] / y["tokens"] for _, x, y in pairs if y["tokens"]]
    ci90 = boot(dp, st.mean, 0.90, SEED)
    rci = boot(rt, st.median, 0.95, SEED + 1)
    return {"projects": len(pairs), "wins": sum(x > 1e-9 for x in dp), "losses": sum(x < -1e-9 for x in dp),
            "mean_pass_diff": round(st.mean(dp), 4), "pass_diff_ci90": ci90,
            "non_inferior": ci90[0] > -margins["delta_pass"], "superior_ci": ci90[0] > 0,
            "sign_flip_p_one_sided": round(sign_flip(dp), 4),
            "median_token_ratio": round(st.median(rt), 4), "token_ratio_ci95": rci,
            "meaningful_saving": st.median(rt) <= 1 - margins["meaningful_saving"] and rci[1] < 1.0,
            "per_project": [{"task": t, f"{a}_pass": round(x["pass"], 4), f"{b}_pass": round(y["pass"], 4),
                             f"{a}_tokens": round(x["tokens"]), f"{b}_tokens": round(y["tokens"])} for t, x, y in pairs]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=ROOT / "results" / "experiment_3")
    a = ap.parse_args()
    plan = yaml.safe_load((ROOT / "prereg" / "plan.yaml").read_text())["experiment_3"]
    m = plan["margins"]
    proj = load(a.results)
    dev = set(plan["development_tasks"])
    ev = [t for t in proj if t not in dev]
    team = [t for t in ev if proj[t]["_k_star"] > 1]
    single = [t for t in ev if proj[t]["_k_star"] == 1]
    for t in ev:                                     # the criterion's policy P
        proj[t]["P"] = proj[t]["G7"] if t in team and "G7" in proj[t] else proj[t].get("G2")
    out = {"tasks": {"team": team, "single": single, "development": sorted(dev & set(proj))},
           "floor_projects": [t for t in ev if all(v["pass"] == 0 for k, v in proj[t].items() if not k.startswith("_"))]}
    q = {}
    q["Q1_G7_vs_G4a"] = compare(proj, team, "G7", "G4a", m)
    q["Q1_G7_vs_G4"] = compare(proj, team, "G7", "G4", m)
    q["Q2_team_G7_vs_G2"] = compare(proj, team, "G7", "G2", m)
    q["Q2_all_P_vs_G2"] = compare(proj, ev, "P", "G2", m)
    q["Q2_all_P_vs_G8"] = compare(proj, ev, "P", "G8", m)
    q["Q2_team_G7_vs_G8"] = compare(proj, team, "G7", "G8", m)
    q["Q2_single_G2_vs_G8"] = compare(proj, single, "G2", "G8", m)
    q["Q3_Hm_vs_G7"] = compare(proj, team, "Hm", "G7", m)
    q["Q3_Hp_vs_G7"] = compare(proj, team, "Hp", "G7", m)
    q["Q4_G2_vs_Hp"] = compare(proj, single, "G2", "Hp", m)
    q["Q4_G2_vs_G4a"] = compare(proj, single, "G2", "G4a", m)
    q["Q4_G2_vs_GC"] = compare(proj, single, "G2", "GC", m)
    # Holm over the registered superiority family
    fam = {k: q[k]["sign_flip_p_one_sided"] for k in ["Q1_G7_vs_G4a", "Q2_all_P_vs_G2", "Q2_all_P_vs_G8", "Q4_G2_vs_Hp"] if q.get(k)}
    order = sorted(fam, key=fam.get)
    holm, prev = {}, 0.0
    for i, k in enumerate(order):
        prev = max(prev, min(1.0, (len(order) - i) * fam[k]))
        holm[k] = round(prev, 4)
    out["questions"], out["holm"] = q, holm
    if out["floor_projects"]:
        keep = [t for t in team if t not in out["floor_projects"]]
        out["sensitivity_without_floor"] = {"Q1_G7_vs_G4a": compare(proj, keep, "G7", "G4a", m)}
    out["development"] = {t: {c: v for c, v in proj[t].items() if not c.startswith("_")} for t in sorted(dev & set(proj))}
    (a.results / "summary.json").write_text(json.dumps(out, indent=1))
    lines = ["# Experiment 3 (registered analysis)", "",
             f"Team stratum: {len(team)} projects; single stratum: {len(single)}; floor projects: {len(out['floor_projects'])}", "",
             "| Comparison | n | W/L | mean pass diff [90% CI] | non-inferior (0.10) | median token ratio [95% CI] | saving >= 15% | p (sign-flip) |",
             "|---|---|---|---|---|---|---|---|"]
    for k, v in q.items():
        if v:
            lines.append(f"| {k} | {v['projects']} | {v['wins']}/{v['losses']} | {v['mean_pass_diff']} {v['pass_diff_ci90']} | "
                         f"{v['non_inferior']} | {v['median_token_ratio']} {v['token_ratio_ci95']} | {v['meaningful_saving']} | "
                         f"{v['sign_flip_p_one_sided']} |")
    lines += ["", f"Holm-adjusted (registered family): {holm}"]
    (a.results / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
