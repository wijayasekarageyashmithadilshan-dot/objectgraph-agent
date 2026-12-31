"""Exploratory sensitivity analysis for Experiment 5 (not registered; never replaces the registered result).

MetaGPT sometimes saves code under a file name with a description after ".py", for example
"feedln.py — Implement configuration loading ...". The registered mapping counts only files whose names end in .py,
so such files are missing. This script repairs those names (the name is cut right after ".py") and scores the
files with the registered mapping and scorer, unchanged. It answers one question: how much of MetaGPT's score is
lost to file naming alone? No model call is made.

  python scripts/rescore_metagpt_repaired.py --data <projs_filtered_uml> --task level3/xqtr_feedln \
      --runs runs/experiment_5 --python <project env python> --out results/experiment_5/exploratory_repaired
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from objectgraph.realbench_score import run_tests, source_files   # noqa: E402
from run_metagpt import SKIP_DIRS, map_files                       # noqa: E402

REPAIR = re.compile(r"^(?P<keep>.*?\.py)(?=[\s:\-—–(]).*$", re.S)


def repaired_files(ws: Path) -> tuple[dict[str, str], list[list[str]]]:
    """Python files MetaGPT wrote, with names cut after '.py' when text follows it. A '/' inside that text makes
    folders ("feedln.py — config loading/default creation"), so the first path part with text after '.py' ends
    the path and becomes the file name."""
    out, fixed = {}, []
    for p in sorted(ws.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ws).as_posix()
        parts = rel.split("/")
        cut = next((i for i, part in enumerate(parts) if not part.endswith(".py") and REPAIR.match(part)), None)
        if cut is not None:
            key_parts = parts[:cut] + [REPAIR.match(parts[cut])["keep"].strip()]
            fixed.append([rel, "/".join(key_parts)])
        elif parts[-1].endswith(".py"):
            key_parts = parts
        else:
            continue
        if any(part in SKIP_DIRS for part in key_parts[:-1]):
            continue
        key = "/".join(key_parts)
        if key not in out:                      # the first file with a given repaired name wins
            out[key] = p.read_bytes().decode("utf-8", errors="ignore")
    return out, fixed

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--task", required=True)
    ap.add_argument("--runs", default="runs/experiment_5")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--out", default="results/experiment_5/exploratory_repaired")
    a = ap.parse_args()
    t = a.task
    level, name = t.split("/", 1)
    d = next(p for p in (Path(a.data) / level).glob(f"*/{name}") if p.is_dir())
    proj = re.sub(r"[^A-Za-z0-9_]", "_", name).lower()
    req = source_files(d)
    refp = run_tests(d, None, python=a.python)["passed"]
    rows = []
    for rd in sorted((Path(a.runs) / t.replace("/", "__") / "MG").glob("run*")):
        with tempfile.TemporaryDirectory() as tmp:
            ws = rd / "workspace"
            if not ws.exists() and (rd / "workspace.tgz").exists():
                with tarfile.open(rd / "workspace.tgz") as tf:
                    tf.extractall(tmp, filter="data")
                ws = Path(tmp) / "workspace"
            gen, fixed = repaired_files(ws / proj) if (ws / proj).exists() else repaired_files(ws)
            cand, rep = map_files(gen, req, proj)
            sc = run_tests(d, cand, python=a.python)
        reg = json.loads((rd / "score.json").read_text()).get("passed") if (rd / "score.json").exists() else None
        rows.append({"run": rd.name, "renamed_files": fixed, "mapped": {k: rep[k] for k in ("required", "by_path", "by_name")},
                     "missing": rep["missing"], "passed_repaired": sc["passed"], "passed_registered": reg,
                     "reference_passed": refp, "pass_rate_repaired": round(sc["passed"] / refp, 4) if refp else 0.0})
        print(f"{t} {rd.name}: renamed {len(fixed)} | mapped {rep['by_path']}+{rep['by_name']}/{rep['required']} | "
              f"passed {sc['passed']}/{refp} repaired (registered: {reg})", flush=True)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{t.replace('/', '__')}.json").write_text(json.dumps(
        {"task": t, "exploratory": True, "what": "file names cut after '.py'; registered mapping and scorer unchanged",
         "rows": rows}, indent=2))


if __name__ == "__main__":
    main()
