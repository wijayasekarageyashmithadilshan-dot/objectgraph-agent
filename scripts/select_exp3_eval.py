"""Experiment 3 (plan v1.13): apply the registered eligibility rule, in order.

Reads prereg/exp3_candidates.json (fixed before any model call), runs each
candidate's reference code against its own tests in the fixed test environment,
and keeps, per stratum, the first `eval_per_stratum` candidates for which the
reference passes at least one test AND empty code passes none. No model is
called. Writes <out>/exp3_selected.json with the kept tasks, the reference
scores and the reason for every excluded candidate (the full flow diagram).

  python scripts/select_exp3_eval.py --data <projs_filtered_uml> --python <test python> --out results/experiment_3
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from objectgraph.realbench_score import run_tests                # noqa: E402
from run_realbench import task_dir                               # noqa: E402
from project_env import build as build_env                       # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "experiment_3")
    ap.add_argument("--per-project-env", action="store_true",
                    help="plan v1.14: build each project's own environment (freeze saved under <out>/envs)")
    ap.add_argument("--block", default="experiment_3", help="plan block (experiment_3 or experiment_4)")
    a = ap.parse_args()
    plan = yaml.safe_load((ROOT / "prereg" / "plan.yaml").read_text())[a.block]
    per = int(plan["eval_per_stratum"])
    cand = json.loads((ROOT / plan.get("candidates_file", "prereg/exp3_candidates.json")).read_text())["candidates"]
    a.out.mkdir(parents=True, exist_ok=True)
    flow = {"kept": {}, "excluded": [], "not_checked": {}}
    reference = {}
    for stratum, items in cand.items():
        kept = []
        for i, it in enumerate(items):
            if len(kept) >= per:
                flow["not_checked"][stratum] = [x["task"] for x in items[i:]]
                break
            t = it["task"]
            reason = ""
            try:
                d = task_dir(a.data, t)
            except SystemExit:
                flow["excluded"].append({"task": t, "stratum": stratum, "reason": "project folder missing"})
                continue
            if not (d / "proj_with_test").exists():
                reason = "no tests shipped"
            else:
                py = a.python
                if a.per_project_env:
                    (a.out / "envs").mkdir(parents=True, exist_ok=True)
                    tag = t.replace("/", "__")
                    try:
                        py = build_env(d, Path("/tmp/venvs") / tag, freeze_out=a.out / "envs" / f"{tag}.txt")
                        env_rep = json.loads((Path("/tmp/venvs") / tag / "env_report.json").read_text())
                    except Exception as ex:          # one project's setup must not stop the selection
                        reason = f"environment could not be built ({type(ex).__name__}: {str(ex)[:120]})"
                        flow["excluded"].append({"task": t, "stratum": stratum, "reason": reason})
                        print(f"{t}: excluded ({reason})", flush=True)
                        continue
                r = run_tests(d, None, python=py)
                e = run_tests(d, {}, python=py)
                reference[t] = {"passed": r["passed"], "failed": r["failed"], "errors": r["errors"],
                                "total": r["total"], "empty_code_passed": e["passed"],
                                "log_tail": (r.get("log_tail") or "")[-400:]}
                if a.per_project_env:
                    reference[t]["env"] = {k: env_rep.get(k) for k in ("installed", "inferred_from_imports", "failed", "sources")}
                if r["passed"] == 0:
                    reason = ("reference passes no test in its own environment" if a.per_project_env
                              else "reference passes no test in the fixed environment")
                elif e["passed"] > 0:
                    reason = f"empty code already passes {e['passed']} tests"
            if reason:
                flow["excluded"].append({"task": t, "stratum": stratum, "reason": reason})
                print(f"{t}: excluded ({reason})")
                continue
            kept.append({**it, "reference_passed": reference[t]["passed"]})
            print(f"{t}: kept ({stratum}, k*={it['k_star']}, reference passes {reference[t]['passed']})")
        flow["kept"][stratum] = kept
    ref_out = {t: {"usable": True, **v} if any(k["task"] == t for s in flow["kept"].values() for k in s)
               else {"usable": False, **v} for t, v in reference.items()}
    (a.out / "reference.json").write_text(json.dumps(ref_out, indent=2))
    (a.out / plan.get("tasks_file", "exp3_selected.json")).write_text(json.dumps(flow, indent=2))
    tasks = [k["task"] for s in flow["kept"].values() for k in s]
    print(json.dumps({"kept": {s: len(v) for s, v in flow["kept"].items()}, "excluded": len(flow["excluded"])}))
    print("MATRIX=" + json.dumps(tasks))


if __name__ == "__main__":
    main()
