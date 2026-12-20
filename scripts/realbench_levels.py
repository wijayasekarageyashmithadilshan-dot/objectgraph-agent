"""Descriptive comparison with the RealBench paper (not registered): this study's mean test pass rate per
RealBench difficulty level, for one agent (G2) and for the rule's policy (one agent when k* = 1, its team when
k* > 1), over the 35 gpt-6-luna projects of Experiments 3 and 4. Writes results/synthesis/realbench_levels.json.
Pass rate here = tests passed / tests the reference code passes in the same sandbox."""
import json
import statistics as st
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyse_exp3 as A  # noqa: E402

plan = yaml.safe_load((ROOT / "prereg/plan.yaml").read_text())
dev = set(plan["experiment_3"]["development_tasks"])
rows = []
for name, P in (("e3", A.load(ROOT / "results/experiment_3")), ("e4", A.load(ROOT / "results/experiment_4"))):
    for t, v in P.items():
        if name == "e3" and t in dev:
            continue
        pol = v["G7"] if v["_k_star"] > 1 else v["G2"]
        rows.append((int(t.split("/")[0].replace("level", "")), v["G2"]["pass"], pol["pass"]))
out = {"note": "gpt-6-luna, Experiments 3 and 4; mean over projects; percent", "per_level": {}}
for L in (1, 2, 3, 4):
    r = [x for x in rows if x[0] == L]
    out["per_level"][L] = {"projects": len(r), "one_agent": round(100 * st.mean(x[1] for x in r), 1),
                           "policy": round(100 * st.mean(x[2] for x in r), 1)}
out["all"] = {"projects": len(rows), "one_agent": round(100 * st.mean(x[1] for x in rows), 1),
              "policy": round(100 * st.mean(x[2] for x in rows), 1)}
(ROOT / "results/synthesis/realbench_levels.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out))
