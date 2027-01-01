"""Run ledger for every experiment (v1.27): which projects were registered, used, excluded or used only as a
development gate, and why; which model, provider and registration tag; how many runs were made, failed or
stopped by a cap. Built only from the saved result files and prereg/plan.yaml.

  python scripts/make_ledger.py
Writes results/synthesis/run_ledger.csv (one row per experiment and project) and
results/synthesis/ledger_summary.json (one row per experiment, used for Table S6 of the supplementary file).
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
plan = yaml.safe_load((ROOT / "prereg/plan.yaml").read_text())


def result_files(folder: Path):
    for f in sorted(folder.glob("*__*.json")):
        d = json.loads(f.read_text())
        if "rows" in d:
            d.setdefault("task", d.get("project"))
            yield d


def short(reason: str) -> str:
    r = reason.lower()
    if "no tests" in r:
        return "benchmark ships no tests"
    if "passes no test" in r or "passed 0" in r:
        return "reference code passes no test in its environment"
    return reason.split("\n")[0][:80]


rows, summary = [], []


def add_experiment(name, folder, model_key, registered, excluded, dev=(), note=""):
    m = {**plan["model"], **(plan.get(model_key) or {})} if model_key else plan["model"]
    used = {}
    for d in result_files(R / folder):
        used[d["task"]] = d
    for t in registered:
        if t in used:
            d = used[t]
            c = Counter(r["condition"] for r in d["rows"])
            rows.append({"experiment": name, "project": t, "status": "analysed", "reason": "",
                         "plan_tag": d.get("plan_tag"), "model": d.get("model"), "provider": d.get("provider"),
                         "runs": len(d["rows"]), "conditions": " ".join(f"{k}x{v}" for k, v in sorted(c.items())),
                         "failed_runs": len(d.get("failed_runs", [])),
                         "budget_stops": sum(bool(r.get("stopped_by_budget")) for r in d["rows"])})
        else:
            rows.append({"experiment": name, "project": t, "status": "excluded",
                         "reason": short(excluded.get(t, "not run (see deviations.md)"))})
    for t in dev:
        rows.append({"experiment": name, "project": t, "status": "development gate only", "reason": "never pooled"})
    exp_rows = [r for r in rows if r["experiment"] == name]
    an = [r for r in exp_rows if r["status"] == "analysed"]
    summary.append({
        "experiment": name, "registered": len(registered), "analysed": len(an),
        "excluded": len(registered) - len(an), "development_only": len(dev),
        "exclusion_reasons": dict(Counter(r["reason"] for r in exp_rows if r["status"] == "excluded")),
        "plan_tags": sorted({r["plan_tag"] for r in an if r.get("plan_tag")}),
        "model": m["name"], "provider": m["provider"],
        "settings": ", ".join(x for x in [
            f"reasoning {m['reasoning_effort']}" if m.get("reasoning_effort") else "",
            f"temperature {m['temperature']}" if "temperature" in m else "",
            f"{m['max_tokens_per_call']:,} output tokens per call" if m.get("max_tokens_per_call") else ""] if x),
        "runs": sum(r["runs"] for r in an), "failed_runs": sum(r["failed_runs"] for r in an),
        "budget_stops": sum(r["budget_stops"] for r in an), "note": note})


# Experiment 1 (pilot) and 1b: DevBench Python projects
pilot_tasks = [t["project"] for t in plan["tasks"]]
add_experiment("1 and 1b (pilot)", "pilot", None, pilot_tasks, {
    "python/TextCNN": "reference code passes only 5 of 13 tests in the scorer check",
    "cpp/xlsx2csv": "C++ project registered but never run", "java/idcenter": "Java project registered but never run"},
               note="C++ and Java pilot projects were registered but never run; decision stayed provisional")
# Experiment 2 and 2b
e2 = json.loads((R / "experiment_2/summary.json").read_text())
add_experiment("2", "experiment_2", "exp2_model", plan["experiment_2"]["tasks"], e2["unusable"])
e2b = json.loads((R / "experiment_2b/summary.json").read_text())
ex2b = {**e2b["unusable"], "level3/Camera": "reference code passed 0 of 25 tests in the GitHub scorer check"}
add_experiment("2b", "experiment_2b", "exp2b_model", plan["experiment_2b"]["tasks"], ex2b,
               note="7 runs re-scored from saved replies after a parser fix (rescore_log.json)")
# Experiment 3
s3 = json.loads((R / "experiment_3/exp3_selected.json").read_text())
reg3 = [k["task"] for ks in s3["kept"].values() for k in ks] + [x["task"] for x in s3["excluded"]]
add_experiment("3", "experiment_3", "exp3_model", reg3, {x["task"]: x["reason"] for x in s3["excluded"]},
               dev=sorted(d["task"] for d in result_files(R / "experiment_3_dev")),
               note="candidates screened in order until 14 single and all 6 eligible team projects were found; "
                    f"{sum(len(v) for v in s3['not_checked'].values())} later candidates never checked")
# Experiment 4
s4 = json.loads((R / "experiment_4/exp4_selected.json").read_text())
reg4 = [k["task"] for ks in s4["kept"].values() for k in ks] + [x["task"] for x in s4["excluded"]]
add_experiment("4", "experiment_4", "exp3_model", reg4, {x["task"]: x["reason"] for x in s4["excluded"]},
               note="19 eligible; 4 excluded before any call; 15 analysed (pool A 7, pool B 8); "
                    "one G2 run of level4/eqld_nlsh failed on a provider rate limit after 5 retries and is missing")

# Experiment 5: one agent re-run (G2_now) in results/experiment_5; MetaGPT runs in results/experiment_5/metagpt
reg5 = [k["task"] for ks in s3["kept"].values() for k in ks]
mg = list(result_files(R / "experiment_5/metagpt"))
add_experiment("5", "experiment_5", "exp3_model", reg5, {},
               note=f"rows count the one-agent re-run; MetaGPT 0.8.1 ran {sum(len(d['rows']) for d in mg)} runs "
                    f"({sum(bool(r.get('stopped_by_budget')) for d in mg for r in d['rows'])} reached the 600,000-token cap); "
                    "a first, rate-limited run is kept in results/experiment_5_run1_rate_limited and not pooled")
# Experiment 6: the two-agent cut on the 3 team projects with k* > 2
s6 = json.loads((R / "experiment_6/exp6_selected.json").read_text())
add_experiment("6", "experiment_6", "exp3_model", [k["task"] for k in s6["kept"]["team"]], {}, note="descriptive")
# Experiment 7: second-model replication (present once its results exist)
if any((R / "experiment_7").glob("level*.json")):
    s7 = json.loads((R / "experiment_7/exp7_selected.json").read_text())
    add_experiment("7", "experiment_7", "exp7_model", [k["task"] for ks in s7["kept"].values() for k in ks], {})

out = R / "synthesis"
with open(out / "run_ledger.csv", "w", newline="") as fh:
    cols = ["experiment", "project", "status", "reason", "plan_tag", "model", "provider", "runs", "conditions",
            "failed_runs", "budget_stops"]
    w = csv.DictWriter(fh, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
(out / "ledger_summary.json").write_text(json.dumps(summary, indent=2))
for s in summary:
    print(s["experiment"], s["registered"], s["analysed"], s["excluded"], s["development_only"], s["plan_tags"],
          s["model"], s["runs"], s["failed_runs"], s["budget_stops"], s["exclusion_reasons"])
