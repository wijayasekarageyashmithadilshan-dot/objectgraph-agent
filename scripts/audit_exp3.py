"""Pre-run integrity audit for Experiment 3 (plan v1.13). No model is called.

Checks: (1) development and evaluation projects are disjoint and the earlier
experiments' projects are excluded; (2) agent inputs contain no test code and no
reference source; (3) every random choice has a fixed seed; (4) the analysis and
its margins are committed and no Experiment 3 result exists yet; (5) the
eligibility rule reads no model output.

  python scripts/audit_exp3.py --data <RealBench root with full projects>   # writes results/audit_exp3.json
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from objectgraph.realbench_task import load_task                 # noqa: E402
from objectgraph.realbench_score import test_files, source_files  # noqa: E402


# implementation lines only: a bare signature such as "name(a, b)" or "def name(a, b):" is part of the design
CODE = re.compile(r"^(return |import |from \S+ import |if |elif |for |while |with |raise |try:|except)|\S\s=\s\S")


def git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    a = ap.parse_args()
    plan = yaml.safe_load((ROOT / "prereg/plan.yaml").read_text())
    e3 = plan["experiment_3"]
    cand = json.loads((ROOT / e3["candidates_file"]).read_text())["candidates"]
    names = [c["task"] for s in cand.values() for c in s]
    # projects with any model output in earlier experiments (Experiment 2 listed eight more, but they were
    # excluded by the reference check before any call, so no model output exists for them)
    used_before = {json.loads(f.read_text())["task"] for d in ("experiment_2", "experiment_2b")
                   for f in (ROOT / "results" / d).glob("level*.json")}
    listed_not_run = sorted(set(plan["experiment_2"]["tasks"]) - used_before)
    dev = set(e3["development_tasks"])
    checks = {}
    checks["1_dev_eval_disjoint"] = {"ok": not (dev & set(names)), "dev": sorted(dev), "overlap": sorted(dev & set(names))}
    checks["1_no_candidate_has_earlier_model_output"] = {
        "ok": not (used_before & set(names)), "overlap": sorted(used_before & set(names)),
        "listed_in_experiment_2_but_never_run": sorted(set(listed_not_run) & set(names))}
    checks["1_no_duplicate_candidates"] = {"ok": len(names) == len(set(names))}

    # (2) leakage: render the agent inputs for every locally available project and look for test or source content
    leaks, inspected, docstring_overlap = [], 0, set()
    for d in sorted(a.data.glob("level*/*/*")):
        if not (d / "proj_with_test").exists() or not (d / "uml_output").exists():
            continue
        try:
            task = load_task(d)
        except Exception as e:                      # noqa: BLE001
            leaks.append({"project": d.name, "error": str(e)})
            continue
        inspected += 1
        text = "\n".join([task["prd"], task["arch"], task["design"]["text"]])
        if re.search(r"^\s*def test_|import pytest|assert ", text, re.M):
            leaks.append({"project": d.name, "found": "test code pattern"})
        for tf in test_files(d)[:50]:
            if Path(tf).name in text and Path(tf).name.startswith("test"):
                leaks.append({"project": d.name, "found": f"test file named: {Path(tf).name}"})
        for sf in source_files(d)[:200]:
            body = (d / "proj_with_test" / sf).read_text(errors="ignore") if (d / "proj_with_test" / sf).exists() else ""
            stripped = [l.strip() for l in body.splitlines() if len(l.strip()) > 40]
            code = [l for l in stripped if CODE.search(l) and not l.startswith(("#", '"""', "'''"))]
            prose = [l for l in stripped if l not in code]
            hit = next((l for l in code if l in text), None)
            if hit:
                leaks.append({"project": d.name, "found": f"source code line from {sf}: {hit[:60]}"})
                break
            if any(l in text for l in prose):
                docstring_overlap.add(d.name)
    checks["2_agent_inputs_without_tests_or_reference_code"] = {
        "ok": not leaks, "projects_inspected": inspected, "findings": leaks,
        "note": "RealBench's own design text carries method descriptions taken from the reference docstrings "
                f"({len(docstring_overlap)} of {inspected} projects). This is part of the benchmark's supplied design, "
                "identical for every condition, and is reported as a limitation, not removed.",
        "projects_with_docstring_text_in_design": sorted(docstring_overlap)}

    # (3) seeds
    src = "\n".join((ROOT / p).read_text() for p in ["objectgraph/conditions.py", "objectgraph/pipeline.py",
                                                     "scripts/select_exp3_tasks.py", "scripts/analyse_exp3.py"])
    unseeded = re.findall(r"np\.random\.(?!default_rng)\w+\(|random\.(?:random|choice|shuffle)\(", src)
    checks["3_fixed_seeds"] = {"ok": not unseeded, "seeds": {"conditions": 20261121, "random teams per run": "20261121 + run",
                                                             "selection": 20261215, "bootstrap": 20261215},
                               "temperature": 0.0, "unseeded_calls": unseeded}

    # (4) analysis frozen before data
    res = ROOT / "results/experiment_3"
    model_results = list(res.glob("level*.json")) if res.exists() else []
    checks["4_analysis_committed_before_results"] = {
        "ok": not model_results and not git("status", "--porcelain", "scripts/analyse_exp3.py", "prereg/plan.yaml"),
        "analysis_commit": git("log", "-1", "--format=%h %ci", "--", "scripts/analyse_exp3.py"),
        "plan_commit": git("log", "-1", "--format=%h %ci", "--", "prereg/plan.yaml"),
        "experiment_3_result_files": len(model_results),
        "margins": e3["margins"]}

    # (5) eligibility rule uses no model output
    sel = (ROOT / "scripts/select_exp3_eval.py").read_text()
    checks["5_eligibility_reads_no_model_output"] = {"ok": not re.search(r"cache|summary\.json|llm|LLM\(", sel)}
    out = {"all_ok": all(c["ok"] for c in checks.values()), "checks": checks}
    (ROOT / "results/audit_exp3.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
