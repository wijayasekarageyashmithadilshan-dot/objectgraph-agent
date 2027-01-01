"""Describe what MetaGPT wrote in each Experiment 5 run (no model calls; descriptive, not a registered test).

For every runs/experiment_5/<task>/MG/run*/ folder it reports: the files in MetaGPT's workspace, how many are
Python files by extension, how many have a name that contains ".py" but does not end with it (a file name with
text appended), the registered mapping counts, the last relay status and the tail of MetaGPT's own log.
It also classifies each run into one failure category, used only to describe the results:

  no_files           MetaGPT wrote no file in its project folder
  name_not_python    files exist, but none is a Python file by name (e.g. "app.py: description")
  not_mapped         Python files exist, but none maps onto a required source file
  partly_mapped      some required source files are missing
  mapped_tests_fail  every required source file is mapped and the tests still fail
  passed_some        at least one test passes

Writes results/experiment_5/metagpt_inspection.json and prints a table.
"""
from __future__ import annotations

import argparse
import json
import re

# Only MetaGPT's own log records and exception lines; lines of generated code or project text are left out.
LOG_LINE = re.compile(r"^\s*(\d{4}-\d\d-\d\d[ T].*(ERROR|WARNING|Error|exceeded)|Traceback \(most recent|[\w.]+(Error|Exception)(: |$))")
import tarfile
from collections import Counter
from pathlib import Path


def workspace_files(rd: Path) -> list[tuple[str, int]]:
    ws = rd / "workspace"
    out = []
    if ws.exists():
        for p in sorted(ws.rglob("*")):
            if p.is_file():
                out.append((p.relative_to(ws).as_posix(), p.stat().st_size))
    tgz = rd / "workspace.tgz"
    if not out and tgz.exists():
        with tarfile.open(tgz) as tf:
            for m in tf.getmembers():
                if m.isfile():
                    out.append((m.name.split("/", 1)[1] if "/" in m.name else m.name, m.size))
    return out


def classify(files, mapping, score) -> str:
    names = [f for f, _ in files]
    py = [f for f in names if f.endswith(".py")]
    if score.get("passed", 0) > 0:
        return "passed_some"
    if not names:
        return "no_files"
    if not py:
        return "name_not_python"
    req = mapping.get("required", 0)
    got = mapping.get("by_path", 0) + mapping.get("by_name", 0)
    if got == 0:
        return "not_mapped"
    if got < req:
        return "partly_mapped"
    return "mapped_tests_fail"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="runs/experiment_5")
    ap.add_argument("--out", default="results/experiment_5/metagpt_inspection.json")
    a = ap.parse_args()
    report = []
    for rd in sorted(Path(a.runs).glob("level*/MG/run*")):
        task = rd.parts[-3].replace("__", "/", 1)
        files = workspace_files(rd)
        mapping = json.loads((rd / "mapping.json").read_text()) if (rd / "mapping.json").exists() else {}
        score = json.loads((rd / "score.json").read_text()) if (rd / "score.json").exists() else {}
        statuses = Counter()
        if (rd / "calls.jsonl").exists():
            for line in open(rd / "calls.jsonl", encoding="utf-8"):
                try:
                    statuses[str(json.loads(line).get("status"))] += 1
                except json.JSONDecodeError:
                    pass
        log_tail = ""
        if (rd / "metagpt.log").exists():     # error lines only: the rest of the log repeats project text
            lines = (rd / "metagpt.log").read_text(encoding="utf-8", errors="replace").splitlines()
            log_tail = "\n".join(ln[:300] for ln in lines if LOG_LINE.search(ln))
        names = [f for f, _ in files]
        row = {"task": task, "run": rd.name, "category": classify(files, mapping, score),
               "files": len(names), "python_by_extension": sum(f.endswith(".py") for f in names),
               "py_name_with_text_appended": [f for f in names if ".py" in f and not f.endswith(".py")][:20],
               "file_list": files[:60], "mapping": {k: mapping.get(k) for k in ("required", "by_path", "by_name")},
               "missing": mapping.get("missing", [])[:20], "passed": score.get("passed"),
               "relay_status_counts": dict(statuses), "metagpt_log_tail": log_tail,
               "ended_with_rate_limit_error": "RateLimitError" in log_tail}
        report.append(row)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(report, indent=2))
    cats = Counter(r["category"] for r in report)
    print(f"{len(report)} MetaGPT runs inspected: " + ", ".join(f"{k} {v}" for k, v in sorted(cats.items())))
    for r in report:
        print(f"\n== {r['task']} {r['run']}: {r['category']} | files {r['files']}, .py {r['python_by_extension']}, "
              f"mapped {r['mapping']} | relay {r['relay_status_counts']}")
        for f, size in r["file_list"][:25]:
            print(f"     {size:>8}  {f}")
        if r["py_name_with_text_appended"]:
            print("   names with text after .py:", r["py_name_with_text_appended"][:5])
        print("   MetaGPT log (last lines):")
        print("\n".join("     " + ln[:220] for ln in r["metagpt_log_tail"].splitlines()[-12:]))


if __name__ == "__main__":
    main()
