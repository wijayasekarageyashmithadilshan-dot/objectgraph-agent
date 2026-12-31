"""Experiment 6 (plan v1.20): one agent (G2) against the criterion's two-agent cut (H2) on the 3 Experiment 3 team
projects with k* > 2, and the completed team stratum of Table X (descriptive; Table X stays post hoc).

Per project: mean pass rate and tokens of G2 and H2 over the runs, and G2 - H2. Then all 6 team projects:
G2 - (best two-agent split), where the split is G7 for the 3 projects with k* = 2 (Experiment 3) and H2 for these 3
(Experiment 6), with a project-level bootstrap 90% interval (10,000 resamples, seed 20261215), the share of projects
where one agent passed more tests, and the "split needed" label (split above one agent by more than 0.10).

  python scripts/analyse_exp6.py --results results/experiment_6 --exp3 results/experiment_3
"""
from __future__ import annotations

import argparse
import json
import random
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from analyse_exp3 import load as load_runs      # noqa: E402  (same per-project means as every other analysis)

B, SEED, MARGIN = 10_000, 20261215, 0.10


def boot90(vals):
    rng = random.Random(SEED)
    n = len(vals)
    s = sorted(st.mean(vals[rng.randrange(n)] for _ in range(n)) for _ in range(B))
    return [round(s[int(0.05 * B)], 4), round(s[int(0.95 * B) - 1], 4)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(ROOT / "results" / "experiment_6"))
    ap.add_argument("--exp3", default=str(ROOT / "results" / "experiment_3"))
    a = ap.parse_args()
    res = Path(a.results)
    e6, e3 = load_runs(res), load_runs(Path(a.exp3))
    sel = json.loads((res / "exp6_selected.json").read_text())
    tasks6 = [k["task"] for k in sel["kept"]["team"]]
    sel3 = json.loads((Path(a.exp3) / "exp3_selected.json").read_text())
    tasks3 = [k["task"] for k in sel3["kept"]["team"] if k["k_star"] == 2]

    per = []
    for t in tasks6:
        if t in e6 and "G2" in e6[t] and "H2" in e6[t]:
            g, h = e6[t]["G2"], e6[t]["H2"]
            per.append({"task": t, "source": "Experiment 6", "k_star": e6[t]["_k_star"], "split": "H2",
                        "G2_pass": round(g["pass"], 4), "split_pass": round(h["pass"], 4),
                        "G2_minus_split": round(g["pass"] - h["pass"], 4),
                        "G2_tokens": round(g["tokens"]), "split_tokens": round(h["tokens"]),
                        "runs": [g["runs"], h["runs"]]})
    missing6 = [t for t in tasks6 if t not in {p["task"] for p in per}]
    for t in tasks3:
        g, s = e3[t]["G2"], e3[t]["G7"]
        per.append({"task": t, "source": "Experiment 3", "k_star": e3[t]["_k_star"], "split": "G7",
                    "G2_pass": round(g["pass"], 4), "split_pass": round(s["pass"], 4),
                    "G2_minus_split": round(g["pass"] - s["pass"], 4),
                    "G2_tokens": round(g["tokens"]), "split_tokens": round(s["tokens"]), "runs": [g["runs"], s["runs"]]})
    d6 = [p["G2_minus_split"] for p in per if p["source"] == "Experiment 6"]
    dall = [p["G2_minus_split"] for p in per]
    out = {
        "plan": "v1.20", "descriptive": True, "table_x_label": "post hoc",
        "experiment_6": {"projects": len(d6), "missing": missing6,
                         "mean_G2_minus_H2": round(st.mean(d6), 4) if d6 else None,
                         "one_agent_more_tests": sum(x > 0 for x in d6), "ties": sum(x == 0 for x in d6)},
        "team_stratum_all": {"projects": len(dall),
                             "mean_G2_minus_split": round(st.mean(dall), 4) if dall else None,
                             "ci90": boot90(dall) if len(dall) >= 2 else None,
                             "one_agent_more_tests": sum(x > 0 for x in dall), "ties": sum(x == 0 for x in dall),
                             "split_needed": [p["task"] for p in per if -p["G2_minus_split"] > MARGIN]},
        "per_project": per,
    }
    (res / "summary.json").write_text(json.dumps(out, indent=2))
    print(f"Experiment 6 (plan v1.20, descriptive): {len(d6)} of {len(tasks6)} projects"
          + (f", missing {missing6}" if missing6 else ""))
    for p in per:
        print(f"  {p['task']:42s} {p['source']:13s} k*={p['k_star']:<2d} G2 {p['G2_pass']:.3f}  "
              f"{p['split']} {p['split_pass']:.3f}  G2-split {p['G2_minus_split']:+.3f}  "
              f"tokens {p['G2_tokens']} vs {p['split_tokens']}")
    t = out["team_stratum_all"]
    print(f"All {t['projects']} team projects: G2 - best two-agent split = {t['mean_G2_minus_split']} "
          f"(90% CI {t['ci90']}); one agent passed more tests on {t['one_agent_more_tests']}, ties {t['ties']}; "
          f"split needed (> {MARGIN}): {t['split_needed'] or 'none'}")


if __name__ == "__main__":
    main()
