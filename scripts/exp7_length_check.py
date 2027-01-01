"""Exploratory, not registered (found after Experiment 7's results): how often a one-agent reply reached the
16,000-token answer limit and wrote no file, in Experiment 7 (DeepSeek V4.1 Flash) and Experiment 3 (gpt-6-luna).

  python scripts/exp7_length_check.py      # writes results/experiment_7/exploratory_length_cap.json
"""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAP = 16000


def count(d: Path) -> dict:
    s = defaultdict(lambda: {"runs": 0, "one_reply_at_cap": 0, "wrote_no_file": 0, "passed_none": 0})
    for f in sorted(d.glob("level*.json")):
        for r in json.loads(f.read_text())["rows"]:
            c = s[r["condition"]]
            c["runs"] += 1
            c["one_reply_at_cap"] += int(r["k"] == 1 and r.get("output_tokens", 0) >= CAP)
            c["wrote_no_file"] += int(not r.get("files_written"))
            c["passed_none"] += int(r["pass_rate"] == 0)
    return {k: v for k, v in sorted(s.items()) if k in ("G2", "Hp", "G7", "H2")}


out = {"note": "exploratory, not registered; answer limit 16,000 output tokens per call in both experiments",
       "experiment_7_deepseek": count(ROOT / "results/experiment_7"),
       "experiment_3_gpt6luna": count(ROOT / "results/experiment_3")}
(ROOT / "results/experiment_7/exploratory_length_cap.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=1))
