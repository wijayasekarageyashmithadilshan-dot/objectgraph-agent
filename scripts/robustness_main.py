"""Robustness of the main finding (post hoc, descriptive): on the 14 single-stratum projects of Experiment 3, one agent
(G2) against the best two-agent split (Hp, the criterion's hierarchy cut at k* + 1 = 2). The registered test is
the exact sign-flip test with Holm correction (analyse_exp3.py); the checks here only ask whether the estimate is
fragile. Bootstrap: 10,000 resamples, seed 20261215, 90% intervals, as everywhere in the paper.

Writes results/synthesis/robustness_main.json.
"""
from __future__ import annotations

import itertools
import json
import random
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from analyse_exp3 import load   # noqa: E402

B, SEED = 10_000, 20261215


def boot(v, lvl=0.90):
    rng = random.Random(SEED)
    n = len(v)
    s = sorted(st.mean(v[rng.randrange(n)] for _ in range(n)) for _ in range(B))
    return [round(s[int((1 - lvl) / 2 * B)], 3), round(s[int((1 + lvl) / 2 * B) - 1], 3)]


def sign_flip(v):
    obs = sum(v)
    return sum(sum(s * x for s, x in zip(sg, v)) >= obs - 1e-12
               for sg in itertools.product([1, -1], repeat=len(v))) / 2 ** len(v)


def main() -> None:
    res = ROOT / "results" / "experiment_3"
    e3 = load(res)
    sel = json.loads((res / "exp3_selected.json").read_text())
    single = [k["task"] for k in sel["kept"]["single"]]
    refp = {k["task"]: k["reference_passed"] for k in sel["kept"]["single"]}
    d = {t: e3[t]["G2"]["pass"] - e3[t]["Hp"]["pass"] for t in single}
    v = [d[t] for t in single]
    runs = {}
    for f in res.glob("level*.json"):
        D = json.loads(f.read_text())
        if D["task"] in d:
            runs[D["task"]] = {c: [r["pass_rate"] for r in sorted(D["rows"], key=lambda r: r["run_id"])
                                   if r["condition"] == c] for c in ("G2", "Hp")}
    rng, two = random.Random(SEED), []
    for _ in range(B):
        vals = []
        for t in (single[rng.randrange(len(single))] for _ in single):
            g = [rng.choice(runs[t]["G2"]) for _ in runs[t]["G2"]]
            h = [rng.choice(runs[t]["Hp"]) for _ in runs[t]["Hp"]]
            vals.append(st.mean(g) - st.mean(h))
        two.append(st.mean(vals))
    two.sort()
    loo = {t: [d[u] for u in single if u != t] for t in single}
    # run-by-run stability (exploratory): one agent's k-th run against the split's k-th run, project by project
    by_run = [[runs[t]["G2"][k] - runs[t]["Hp"][k] for t in single] for k in range(3)]
    big = [d[t] for t in single if refp[t] >= 5]
    zero = lambda c: sum(sum(r == 0 for r in runs[t][c]) for t in single) / sum(len(runs[t][c]) for t in single)
    out = {
        "comparison": "G2 - Hp, Experiment 3 single stratum (one agent minus the best two-agent split)",
        "projects": len(v),
        "rows": [
            {"check": "Registered: project-level bootstrap", "estimate": round(st.mean(v), 3), "interval90": boot(v),
             "note": f"{sum(x > 0 for x in v)} of {len(v)} projects favour one agent, {sum(x == 0 for x in v)} ties; "
                     f"exact sign-flip p (one-sided) = {round(sign_flip(v), 4)}, Holm-adjusted 0.024"},
            {"check": "Two-level bootstrap (projects, then runs within projects)", "estimate": round(st.mean(v), 3),
             "interval90": [round(two[int(0.05 * B)], 3), round(two[int(0.95 * B) - 1], 3)], "note": ""},
            {"check": "Leave one project out (14 analyses)",
             "estimate": [round(min(st.mean(x) for x in loo.values()), 3), round(max(st.mean(x) for x in loo.values()), 3)],
             "interval90": None, "note": f"lowest lower bound of the 14 intervals = {min(boot(x)[0] for x in loo.values())}"},
            {"check": "Each run alone (run 1, run 2, run 3)",
             "estimate": [round(st.mean(x), 3) for x in by_run], "interval90": None,
             "note": "90% intervals " + ", ".join(str(boot(x)) for x in by_run) + "; exploratory"},
            {"check": "Projects whose reference passes at least 5 tests", "estimate": round(st.mean(big), 3),
             "interval90": boot(big), "note": f"{len(big)} projects"},
            {"check": "Median project difference", "estimate": round(st.median(v), 3), "interval90": None,
             "note": "several ties at 0 pull the median down"},
            {"check": "Runs passing no test", "estimate": [round(zero("G2"), 2), round(zero("Hp"), 2)], "interval90": None,
             "note": "share of runs, one agent vs two-agent split"},
            {"check": "Tokens, two-agent split / one agent", "estimate": round(st.median(
                e3[t]["Hp"]["tokens"] / e3[t]["G2"]["tokens"] for t in single), 2), "interval90": None,
             "note": "median ratio over projects"},
        ],
    }
    p = ROOT / "results" / "synthesis" / "robustness_main.json"
    p.write_text(json.dumps(out, indent=2))
    for r in out["rows"]:
        print(f"{r['check']:58s} {r['estimate']!s:16s} {r['interval90']!s:18s} {r['note']}")


if __name__ == "__main__":
    main()
