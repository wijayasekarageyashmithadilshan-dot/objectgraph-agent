"""Experiment 3 (plan v1.13): fix the candidate task list BEFORE any model call.

Rule (pre-registered): every RealBench project that ships tests and was NOT used
in Experiments 2/2b (those nine become the development set) is a candidate.
Candidates are split into the k*=1 stratum and the k*>1 stratum (criterion,
lambda = 0) and ordered within each stratum by a seeded shuffle (seed 20261215),
level by level from 1 to 4 interleaved, so that difficulty is spread. The
workflow then runs each candidate's reference code against its own tests, in
order, and keeps the first EVAL_PER_STRATUM candidates whose reference passes at
least one test while empty code passes none. Nothing about any model output is
used. Writes prereg/exp3_candidates.json: project names, k* and duty counts only
(no code, designs or teams, which RealBench's missing licence keeps out of the repo).

  python scripts/select_exp3_tasks.py --realbench <root with level1..level4>
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from objectgraph.criterion import select_k                       # noqa: E402
from objectgraph.graph import build_duty_graph                   # noqa: E402
from objectgraph.realbench import load_realbench                 # noqa: E402
from objectgraph.realbench_score import test_files               # noqa: E402
from run_realbench_structural import find_projects               # noqa: E402

SEED = 20261215
DEV = {"salvozappa_gattino", "draeician_crules", "aliyun_alibabacloud-dms-mcp-server", "pab1it0_adx-mcp-server",
       "rileydakota_crx-analyzer", "antoine311200_torchcolor", "FreddyRodgers_emojichef", "Reconnaissance", "Camera"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--realbench", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "prereg" / "exp3_candidates.json")
    a = ap.parse_args()
    strata = {"single": {}, "team": {}}
    excluded = {"development_set": 0, "no_tests": 0, "empty_design": 0, "team_too_large": 0}
    seen = set()
    for level, cat, proj, uml in find_projects(a.realbench):
        if proj in seen:
            continue
        seen.add(proj)
        if proj in DEV:
            excluded["development_set"] += 1
            continue
        pdir = uml.parent.parent
        has_code = any((pdir / "proj_with_test").rglob("*.py"))
        if has_code and not test_files(pdir):        # designs-only copies are checked by the workflow
            excluded["no_tests"] += 1
            continue
        diagram, _ = load_realbench(uml, uml.parent / "dag.json", True)
        g = build_duty_graph(diagram) if diagram.classes else None
        if g is None or g.n == 0:
            excluded["empty_design"] += 1
            continue
        k, _, _ = select_k(g.W, 0.0)
        if k > 1 and (k > 8 or g.n > 120):              # feasibility limit fixed in plan v1.13
            excluded["team_too_large"] += 1
            continue
        strata["single" if k == 1 else "team"].setdefault(level, []).append(
            {"task": f"{level}/{proj}", "k_star": int(k), "duties": g.n})
    rng = random.Random(SEED)
    ordered = {}
    for s, by_level in strata.items():
        for lv in by_level.values():
            lv.sort(key=lambda x: x["task"])
            rng.shuffle(lv)
        seq, levels = [], sorted(by_level)
        while any(by_level[l] for l in levels):            # interleave levels 1..4
            for l in levels:
                if by_level[l]:
                    seq.append(by_level[l].pop(0))
        ordered[s] = seq
    out = {"seed": SEED, "rule": __doc__.split("Rule (pre-registered): ")[1].split("Writes")[0].strip(),
           "excluded": excluded, "candidates": ordered,
           "counts": {s: len(v) for s, v in ordered.items()}}
    a.out.write_text(json.dumps(out, indent=1))
    print(json.dumps({"excluded": excluded, "counts": out["counts"]}, indent=1))


if __name__ == "__main__":
    main()
