"""Rebuild Experiment 5 result files from a job log when the job's artifact upload failed.

Used once (see prereg/deviations.md, 2026-12-31): the job for level1/joseph-crowley_directory-to-markdown finished
every registered run, but GitHub refused to upload its artifact because MetaGPT had written a file whose name
contains a colon. The run lines that the harness printed (pass, tests, tokens, and for MetaGPT the call, file and
mapping counts) are the same numbers the result files hold, so they are parsed back into the two result files the
analysis reads. Nothing is re-run and nothing is estimated; rows are marked "recovered_from_log".

  python scripts/recover_exp5_from_log.py results/experiment_5/recovered/<task>.joblog.txt
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

G2 = re.compile(r"^(?P<t>\S+) G2 run(?P<r>\d+): k=(?P<k>\d+) pass=(?P<p>[\d.]+) \((?P<n>\d+)/(?P<ref>\d+)\) tokens=(?P<tok>\d+)")
MG = re.compile(r"^(?P<t>\S+) MG run(?P<r>\d+): pass=(?P<p>[\d.]+) \((?P<n>\d+)/(?P<ref>\d+)\) tokens=(?P<tok>\d+) "
                r"calls=(?P<calls>\d+) files=(?P<files>\d+) mapped=(?P<bp>\d+)\+(?P<bn>\d+)/(?P<req>\d+) "
                r"budget_stop=(?P<bs>\w+) timeout=(?P<to>\w+) (?P<sec>[\d.]+)s")


def main() -> None:
    src = Path(sys.argv[1])
    lines = src.read_text().splitlines()
    head = dict(kv.split("=", 1) for kv in lines[0].split())
    g2, mg, task, ref = {}, {}, None, None
    for ln in lines[1:]:
        if m := G2.match(ln):
            task, ref = m["t"], int(m["ref"])
            g2[int(m["r"])] = {"condition": "G2", "run_id": int(m["r"]), "k": int(m["k"]), "passed": int(m["n"]),
                               "reference_passed": ref, "pass_rate": float(m["p"]), "tokens": int(m["tok"]),
                               "recovered_from_log": head}
        elif m := MG.match(ln):
            task, ref = m["t"], int(m["ref"])
            mg[int(m["r"])] = {"run_id": int(m["r"]), "passed": int(m["n"]), "reference_passed": ref,
                               "pass_rate": float(m["p"]), "tokens": int(m["tok"]), "calls": int(m["calls"]),
                               "files_generated": int(m["files"]), "mapped_by_path": int(m["bp"]),
                               "mapped_by_name": int(m["bn"]), "required_files": int(m["req"]),
                               "stopped_by_budget": m["bs"] == "True", "timed_out": m["to"] == "True",
                               "seconds": float(m["sec"]), "recovered_from_log": head}
    if not task or not g2 or not mg:
        raise SystemExit(f"{src}: could not find both the G2 and the MetaGPT run lines")
    base = Path("results/experiment_5/recovered")
    (base / "metagpt").mkdir(parents=True, exist_ok=True)
    name = task.replace("/", "__") + ".json"
    common = {"task": task, "model": "gpt-6-luna", "plan_tag": "prereg-v1.18", "reference_passed": ref,
              "recovered_from_log": head, "source_log": src.name}
    (base / name).write_text(json.dumps({**common, "provider": "azure",
                                         "rows": [g2[k] for k in sorted(g2)], "failed_runs": []}, indent=2))
    (base / "metagpt" / name).write_text(json.dumps({**common, "dry_run": False,
                                                     "rows": [mg[k] for k in sorted(mg)], "failed_runs": []}, indent=2))
    print(f"recovered {task}: {len(g2)} G2 rows, {len(mg)} MetaGPT rows -> {base}")


if __name__ == "__main__":
    main()
