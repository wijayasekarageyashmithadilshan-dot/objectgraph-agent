"""Registered analysis of Experiment 5 (plan v1.16): MetaGPT baseline. Written before any Experiment 5 call.

  python scripts/analyse_exp5.py --results results/experiment_5

Unit of analysis: the project (mean over its runs). Q1: MetaGPT (MG) - one agent re-run now (G2_now).
Q2: MG - the criterion's policy from the registered Experiment 3 results (G2 when k* = 1, G7 otherwise).
Q3: median token ratio MG / G2_now. Intervals: paired project bootstrap, 10,000 resamples, seed 20261215
(90% for pass rates, 95% for token ratios). Exact one-sided sign-flip tests for MG > G2_now and MG > policy,
Holm-corrected across the two; p > 0.05 is never read as parity. Writes summary.json and summary.md.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics as st
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from analyse_exp3 import load as load_exp3           # noqa: E402

B, SEED, DELTA = 10000, 20261215, 0.10


def boot(vals, fn, level, seed):
    rng = random.Random(seed)
    n = len(vals)
    s = sorted(fn([vals[rng.randrange(n)] for _ in range(n)]) for _ in range(B))
    return [round(s[int((1 - level) / 2 * B)], 4), round(s[int((1 + level) / 2 * B) - 1], 4)]


def sign_flip(d):
    """Exact one-sided sign-flip p-value (zeros dropped; they cannot change a signed sum)."""
    x = np.array([v for v in d if abs(v) > 1e-12])
    obs = float(np.sum(d))
    if len(x) == 0:
        return 1.0
    sums = np.zeros(1)
    for v in x:
        sums = np.concatenate([sums + v, sums - v])
    return float(np.mean(sums >= obs - 1e-12))


def mean_rows(rows):
    return {"pass": st.mean(r["pass_rate"] for r in rows), "tokens": st.mean(r["tokens"] for r in rows),
            "runs": len(rows), "zero_runs": sum(r["passed"] == 0 for r in rows),
            "budget_stops": sum(bool(r.get("stopped_by_budget")) for r in rows),
            "timeouts": sum(bool(r.get("timed_out")) for r in rows)}


def compare(pairs, label):
    dp = [a["pass"] - b["pass"] for _, a, b in pairs]
    rt = [a["tokens"] / b["tokens"] for _, a, b in pairs if b["tokens"]]
    ci = boot(dp, st.mean, 0.90, SEED)
    out = {"comparison": label, "projects": len(pairs), "wins": sum(x > 1e-9 for x in dp),
           "losses": sum(x < -1e-9 for x in dp), "ties": sum(abs(x) <= 1e-9 for x in dp),
           "mean_pass_diff": round(st.mean(dp), 4), "pass_diff_ci90": ci,
           "first_better": ci[0] > 0, "second_non_inferior": ci[1] < DELTA,
           "sign_flip_p_one_sided": round(sign_flip(dp), 4)}
    if rt:
        out.update(median_token_ratio=round(st.median(rt), 4), token_ratio_ci95=boot(rt, st.median, 0.95, SEED + 1))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(ROOT / "results" / "experiment_5"))
    ap.add_argument("--exp3", default=str(ROOT / "results" / "experiment_3"))
    a = ap.parse_args()
    res, e3 = Path(a.results), load_exp3(Path(a.exp3))
    sel = json.loads((Path(a.exp3) / "exp3_selected.json").read_text())
    stratum = {k["task"]: s for s, ks in sel["kept"].items() for k in ks}
    now = {}
    for f in sorted(res.glob("level*.json")):
        d = json.loads(f.read_text())
        rows = [r for r in d["rows"] if r["condition"] == "G2"]
        if rows:
            now[d["task"]] = mean_rows(rows)
    mg = {}
    for f in sorted((res / "metagpt").glob("level*.json")):
        d = json.loads(f.read_text())
        if d["rows"] and not d.get("dry_run"):
            mg[d["task"]] = mean_rows(d["rows"])
    tasks = [t for t in stratum if t in mg and t in now and t in e3]
    missing = sorted(set(stratum) - set(tasks))
    policy = {t: e3[t]["G2"] if stratum[t] == "single" else e3[t]["G7"] for t in tasks}

    q1 = compare([(t, mg[t], now[t]) for t in tasks], "MG - G2_now")
    q2 = compare([(t, mg[t], policy[t]) for t in tasks], "MG - policy (Experiment 3)")
    ps = sorted([("Q1", q1["sign_flip_p_one_sided"]), ("Q2", q2["sign_flip_p_one_sided"])], key=lambda x: x[1])
    holm, run_max = {}, 0.0
    for i, (q, p) in enumerate(ps):
        run_max = max(run_max, min(1.0, p * (len(ps) - i)))
        holm[q] = round(run_max, 4)
    q1["holm_p"], q2["holm_p"] = holm["Q1"], holm["Q2"]
    team = [t for t in tasks if stratum[t] == "team"]
    single = [t for t in tasks if stratum[t] == "single"]
    nonfloor = [t for t in tasks if max(mg[t]["pass"], now[t]["pass"], policy[t]["pass"]) > 0]
    out = {
        "projects": len(tasks), "missing_projects": missing,
        "Q1_MG_vs_G2_now": q1, "Q2_MG_vs_policy": q2,
        "Q3_token_ratio_MG_over_G2_now": {k: q1.get(k) for k in ("median_token_ratio", "token_ratio_ci95")},
        "reported_without_test": {
            "MG_vs_G7_team": compare([(t, mg[t], e3[t]["G7"]) for t in team], "MG - G7 (team stratum)") if len(team) > 1 else None,
            "MG_vs_G2_single": compare([(t, mg[t], now[t]) for t in single], "MG - G2_now (single stratum)") if len(single) > 1 else None,
            "MG_vs_G2_team": compare([(t, mg[t], now[t]) for t in team], "MG - G2_now (team stratum)") if len(team) > 1 else None,
            "drift_G2_now_vs_G2_exp3": compare([(t, now[t], e3[t]["G2"]) for t in tasks], "G2_now - G2 (Experiment 3)"),
            "without_floor_projects": compare([(t, mg[t], now[t]) for t in nonfloor], "MG - G2_now, floor projects removed") if len(nonfloor) > 1 else None,
            "mean_pass": {"MG": round(st.mean(mg[t]["pass"] for t in tasks), 4),
                          "G2_now": round(st.mean(now[t]["pass"] for t in tasks), 4),
                          "policy": round(st.mean(policy[t]["pass"] for t in tasks), 4)},
            "runs_passing_no_test": {"MG": sum(mg[t]["zero_runs"] for t in tasks), "MG_runs": sum(mg[t]["runs"] for t in tasks),
                                     "G2_now": sum(now[t]["zero_runs"] for t in tasks), "G2_now_runs": sum(now[t]["runs"] for t in tasks)},
            "MG_budget_stops": sum(mg[t]["budget_stops"] for t in tasks), "MG_timeouts": sum(mg[t]["timeouts"] for t in tasks),
        },
        "per_project": {t: {"stratum": stratum[t], "MG": mg[t], "G2_now": now[t], "policy_exp3": policy[t]} for t in tasks},
    }
    (res / "summary.json").write_text(json.dumps(out, indent=2))
    lines = ["# Experiment 5 (plan v1.16): MetaGPT baseline", "", f"Projects analysed: {len(tasks)}"
             + (f" (missing: {', '.join(missing)})" if missing else ""), ""]
    for q in (q1, q2):
        lines.append(f"- {q['comparison']}: mean {q['mean_pass_diff']:+.3f} {q['pass_diff_ci90']} (90%), "
                     f"{q['wins']} wins / {q['ties']} ties / {q['losses']} losses, Holm p = {q['holm_p']}, "
                     f"token ratio {q.get('median_token_ratio')} {q.get('token_ratio_ci95')}. "
                     f"MetaGPT better: {q['first_better']}; other side non-inferior: {q['second_non_inferior']}.")
    lines.append(f"- Mean pass rates: {out['reported_without_test']['mean_pass']}")
    (res / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
