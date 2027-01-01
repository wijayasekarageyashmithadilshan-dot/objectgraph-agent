"""Exploratory, not registered: run time and price-free cost bounds from data already recorded (no model calls).

Run time. Each agent run prints one line when it has been scored, and GitHub Actions stamps every log line with the
time. A run's wall-clock time is the gap between its line and the previous run line of the same job (for the first
run, the start of the run step). It includes the model calls, merging and running the tests. Runs answered from the
response cache (repeats of an identical team, and completed runs reused in the Experiment 7 repeat) take a few
seconds and are left out (gap < MIN_S). MetaGPT prints its own duration, which is used as given.

Cost. Prices differ by provider and change, so no price is assumed. For any prices, the cost ratio of a team to one
agent lies between its input-token ratio and its output-token ratio, which are reported from the result files.

  python scripts/efficiency_from_logs.py        # logs are read from LOGS (fetched with gh if missing)
  -> results/synthesis/wallclock_runs.csv, results/synthesis/efficiency_summary.json
"""
from __future__ import annotations

import csv
import json
import re
import statistics as st
import subprocess
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REPO = "wijayasekarageyashmithadilshan-dot/objectgraph-agent"
LOGS = Path("/tmp/wc")
MIN_S = 5.0
SEED = 20261215
RUNS = {"3": ["49762499051"], "4": ["49819827300", "49871789328"], "5": ["52941067850", "53032065451"],
        "6": ["53002475590"], "7": ["53113867809", "53146767777"]}
RESULTS = {"3": "experiment_3", "4": "experiment_4", "5": "experiment_5", "6": "experiment_6", "7": "experiment_7"}
TS = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d+)Z (.*)$")
LINE = re.compile(r"^(level\d/\S+) (\S+) run(\d+): (.*)$")
STEP = re.compile(r"##\[group\]Run .*(run_realbench|run_metagpt)\.py")


def fetch(run_id: str) -> Path:
    d = LOGS / run_id
    d.mkdir(parents=True, exist_ok=True)
    if not any(d.glob("*.txt")):
        jobs = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs/{run_id}/jobs?per_page=100"],
                                         capture_output=True, text=True, check=True).stdout)["jobs"]
        for j in jobs:
            if j["name"].startswith("task"):
                out = subprocess.run(["gh", "api", f"repos/{REPO}/actions/jobs/{j['id']}/logs"], capture_output=True, text=True)
                (d / f"{j['id']}.txt").write_text(out.stdout)
    return d


def parse(exp: str) -> list[dict]:
    rows, seen = [], set()
    for rid in RUNS[exp]:
        for f in sorted(fetch(rid).glob("*.txt")):
            prev = None
            for raw in f.read_text(errors="replace").splitlines():
                m = TS.match(raw)
                if not m:
                    continue
                t = datetime.fromisoformat(m.group(1)[:26])
                body = m.group(2)
                if STEP.search(body):
                    prev = t
                    continue
                m2 = LINE.match(body)
                if not m2 or prev is None:
                    continue
                task, cond, run, rest = m2.groups()
                gap = (t - prev).total_seconds()
                prev = t
                if "FAILED" in rest:
                    continue
                if cond == "MG":
                    s = re.search(r" ([\d.]+)s$", rest)
                    gap = float(s.group(1)) if s else gap
                key = (task, cond, int(run))
                if gap < MIN_S or key in seen:
                    continue
                seen.add(key)
                rows.append({"experiment": exp, "run_id": rid, "task": task, "condition": cond, "run": int(run),
                             "seconds": round(gap, 1)})
    return rows


def boot_ratio(a: list[float], b: list[float], n: int = 10000) -> list[float]:
    rng = np.random.default_rng(SEED)
    r = np.log(np.array(a) / np.array(b))
    idx = rng.integers(0, len(r), (n, len(r)))
    med = np.median(r[idx], axis=1)
    return [round(float(np.exp(np.percentile(med, 2.5))), 2), round(float(np.exp(np.percentile(med, 97.5))), 2)]


def tokens(exp: str) -> dict:
    out = {}
    d = R / RESULTS[exp]
    files = list(d.glob("level*.json")) + (list((d / "metagpt").glob("level*.json")) if exp == "5" else [])
    for f in files:
        for r in json.loads(f.read_text())["rows"]:
            c = out.setdefault(r.get("project", r.get("task", "")) or json.loads(f.read_text())["task"], {})
            cc = c.setdefault(r["condition"], {"in": [], "out": []})
            cc["in"].append(r.get("input_tokens") or 0)
            cc["out"].append(r.get("output_tokens") or 0)
    return out


R = ROOT / "results"


def compare(rows, tok, exp, a, b, tasks=None) -> dict | None:
    by = {}
    for r in rows:
        if r["experiment"] == exp:
            by.setdefault(r["task"], {}).setdefault(r["condition"], []).append(r["seconds"])
    ts = [t for t in by if a in by[t] and b in by[t] and (tasks is None or t in tasks)]
    if not ts:
        return None
    ma = [st.median(by[t][a]) for t in ts]
    mb = [st.median(by[t][b]) for t in ts]
    ratios = [x / y for x, y in zip(ma, mb)]
    res = {"projects": len(ts), "median_minutes_" + a: round(st.median(ma) / 60, 2),
           "median_minutes_" + b: round(st.median(mb) / 60, 2),
           "median_time_ratio": round(st.median(ratios), 2), "time_ratio_ci95": boot_ratio(ma, mb) if len(ts) > 2 else None,
           "faster_" + b: sum(x > y for x, y in zip(ma, mb))}
    ti = [t for t in ts if t in tok and a in tok[t] and b in tok[t]]
    if ti:
        ir = [st.mean(tok[t][a]["in"]) / max(1, st.mean(tok[t][b]["in"])) for t in ti]
        orr = [st.mean(tok[t][a]["out"]) / max(1, st.mean(tok[t][b]["out"])) for t in ti]
        res["median_input_token_ratio"] = round(st.median(ir), 2)
        res["median_output_token_ratio"] = round(st.median(orr), 2)
    return res


def main() -> None:
    rows = [r for e in RUNS for r in parse(e)]
    out = R / "synthesis"
    with open(out / "wallclock_runs.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    sel3 = json.loads((R / "experiment_3/exp3_selected.json").read_text())["kept"]
    single, team = {k["task"] for k in sel3["single"]}, {k["task"] for k in sel3["team"]}
    tok = {e: tokens(e) for e in RUNS}
    S = {"note": "exploratory, not registered; wall-clock from GitHub Actions log timestamps (model calls, merging and "
                 "tests; cached runs left out); cost ratio lies between the input- and output-token ratios for any prices",
         "runs_timed": {e: sum(r["experiment"] == e for r in rows) for e in RUNS},
         "exp3_team_G7_vs_G2": compare(rows, tok["3"], "3", "G7", "G2", team),
         "exp3_single_Hp_vs_G2": compare(rows, tok["3"], "3", "Hp", "G2", single),
         "exp3_all_G8_vs_G2": compare(rows, tok["3"], "3", "G8", "G2"),
         "exp4_G7_vs_G2": compare(rows, tok["4"], "4", "G7", "G2"),
         "exp4_G7c_vs_G2c": compare(rows, tok["4"], "4", "G7c", "G2c"),
         "exp5_MG_vs_G2": compare(rows, tok["5"], "5", "MG", "G2"),
         "exp6_H2_vs_G2": compare(rows, tok["6"], "6", "H2", "G2"),
         "exp7_single_Hp_vs_G2": compare(rows, tok["7"], "7", "Hp", "G2", single),
         "exp7_team_G7_vs_G2": compare(rows, tok["7"], "7", "G7", "G2", team)}
    (out / "efficiency_summary.json").write_text(json.dumps(S, indent=1))
    print(json.dumps(S, indent=1))


if __name__ == "__main__":
    main()
