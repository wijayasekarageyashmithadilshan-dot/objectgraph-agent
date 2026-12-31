"""Experiment 5 (plan v1.16): MetaGPT as an open-source baseline on the Experiment 3 projects.

  python scripts/run_metagpt.py --data <folder with level1..level4> --task level1/draeician_crules \
      --runs 1 --run-cap 600000 --python <test interpreter> --mgpt-python /tmp/mgpt/bin/python
  ... --upstream http://127.0.0.1:8799/v1   # free dry run against tests/fake_openai_upstream.py

For every run: a fresh folder, a local relay (scripts/llm_relay.py) that holds the key, applies the
Experiment 3 model settings and the token cap, and logs every call; MetaGPT 0.8.1 with its default
settings (scripts/metagpt_once.py); then the registered mapping of MetaGPT's files onto the project's
file list and the same scorer as every other condition (objectgraph/realbench_score.py).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from objectgraph.realbench_task import load_task                  # noqa: E402
from objectgraph.realbench_score import run_tests, source_files   # noqa: E402
from run_pilot import git_state, plan_frozen_tag                  # noqa: E402

SKIP_DIRS = {".git", "docs", "resources", "storage", "tests", "test", "__pycache__", ".pytest_cache"}


def task_dir(data: Path, task: str) -> Path:
    level, name = task.split("/", 1)
    hits = [p for p in (data / level).glob(f"*/{name}") if p.is_dir()]
    if not hits:
        raise SystemExit(f"task {task} not found under {data}")
    return hits[0]


def requirement(task: dict) -> str:
    """The same three inputs every condition receives, as MetaGPT's single requirement text."""
    return ("Build the following Python project.\n\n"
            "# Product requirements (README)\n" + task["prd"].strip() + "\n\n"
            "# Architecture: file layout\n" + task["arch"].strip() + "\n\n"
            "# Class diagram (classes, methods and functions each file must define)\n" + task["gold_text"].strip() + "\n")


def generated_files(ws: Path) -> dict[str, str]:
    """All Python files MetaGPT wrote for the project, relative to its project folder."""
    out = {}
    if not ws.exists():
        return out
    for p in sorted(ws.rglob("*.py")):
        rel = p.relative_to(ws)
        if any(part in SKIP_DIRS for part in rel.parts[:-1]):
            continue
        out[rel.as_posix()] = p.read_bytes().decode("utf-8", errors="ignore")   # keeps every line ending as written
    return out


def _suffix_len(a: str, b: str) -> int:
    pa, pb = a.split("/"), b.split("/")
    n = 0
    while n < min(len(pa), len(pb)) and pa[-1 - n] == pb[-1 - n]:
        n += 1
    return n


def map_files(gen: dict[str, str], required: list[str], project_name: str) -> tuple[dict[str, str], dict]:
    """Registered mapping (plan v1.16, experiment_5.mapping):
    1. a generated file whose path, after removing a leading `<project_name>/`, equals the required path,
       or one path ends with the other at a folder boundary (longest match wins);
    2. otherwise the generated file with the same file name, preferring the longest common folder suffix
       (ties: alphabetical);
    3. otherwise the file is missing. Each generated file is used at most once."""
    norm = {}
    for g in gen:
        g2 = g[len(project_name) + 1:] if g.startswith(project_name + "/") else g
        norm[g] = g2
    used, cand, how = set(), {}, {}
    for r in required:                                  # pass 1: path match
        best = None
        for g, g2 in norm.items():
            if g in used:
                continue
            if g2 == r or g2.endswith("/" + r) or r.endswith("/" + g2):
                score = _suffix_len(g2, r)
                if best is None or score > best[0] or (score == best[0] and g < best[1]):
                    best = (score, g)
        if best:
            used.add(best[1]); cand[r] = gen[best[1]]; how[r] = ["path", best[1]]
    for r in required:                                  # pass 2: same file name
        if r in cand:
            continue
        base = r.rsplit("/", 1)[-1]
        opts = sorted((-_suffix_len(norm[g], r), g) for g in gen if g not in used and norm[g].rsplit("/", 1)[-1] == base)
        if opts:
            g = opts[0][1]
            used.add(g); cand[r] = gen[g]; how[r] = ["name", g]
    report = {"required": len(required), "by_path": sum(v[0] == "path" for v in how.values()),
              "by_name": sum(v[0] == "name" for v in how.values()),
              "missing": sorted(r for r in required if r not in cand),
              "unused_generated": sorted(g for g in gen if g not in used), "mapping": how}
    return cand, report


def read_state(path: Path, tries: int = 20) -> dict:
    """The relay's state file; retried briefly in case it is being replaced at that moment."""
    for _ in range(tries):
        try:
            return json.loads(path.read_text())
        except (json.JSONDecodeError, FileNotFoundError):
            time.sleep(0.25)
    return json.loads(path.read_text())


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_port(port: int, seconds: float = 20) -> None:
    t = time.time()
    while time.time() - t < seconds:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.2)
    raise RuntimeError("relay did not start")


def kill_group(proc: subprocess.Popen) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    proc.wait()


def one_run(a, m: dict, d: Path, t: str, rid: int, cap: int, req: str) -> dict:
    name = re.sub(r"[^A-Za-z0-9_]", "_", t.split("/", 1)[1]).lower()
    rd = Path(a.out).resolve() / t.replace("/", "__") / "MG" / f"run{rid}"   # absolute: MetaGPT runs with cwd=rd
    if rd.exists():
        subprocess.run(["rm", "-rf", str(rd)], check=True)
    (rd / "home" / ".metagpt").mkdir(parents=True)
    port = free_port()
    (rd / "home" / ".metagpt" / "config2.yaml").write_text(yaml.safe_dump({"llm": {
        "api_type": "openai", "model": m["name"], "base_url": f"http://127.0.0.1:{port}/v1",
        "api_key": "held-by-the-relay", "timeout": 600}}))
    (rd / "idea.txt").write_text(req, encoding="utf-8")
    relay_cmd = [sys.executable, str(ROOT / "scripts" / "llm_relay.py"), "--port", str(port), "--model", m["name"],
                 "--provider", m.get("provider", "azure"),
                 "--reasoning-effort", str(m.get("reasoning_effort") or ""), "--max-completion-tokens",
                 str(m["max_tokens_per_call"]), "--cap", str(cap), "--log", str(rd / "calls.jsonl"),
                 "--state", str(rd / "relay_state.json")] + (["--upstream", a.upstream] if a.upstream else [])
    relay = subprocess.Popen(relay_cmd, start_new_session=True)
    try:
        wait_port(port)
        env = {k: v for k, v in os.environ.items() if not k.startswith("AZURE_")}   # MetaGPT never sees the key
        env.update(HOME=str(rd / "home"), PYTHONUNBUFFERED="1")
        t0 = time.time()
        with open(rd / "metagpt.log", "wb") as log:
            mg = subprocess.Popen([a.mgpt_python, str(ROOT / "scripts" / "metagpt_once.py"), str(rd / "idea.txt"), name],
                                  cwd=rd, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            timed_out, cap_stop = False, False
            while mg.poll() is None:
                time.sleep(2)
                st = read_state(rd / "relay_state.json")
                if st["cap_reached"]:
                    time.sleep(20)                    # let MetaGPT write what it has
                    cap_stop = True
                    kill_group(mg)
                    break
                if time.time() - t0 > a.run_timeout:
                    timed_out = True
                    kill_group(mg)
                    break
            code = mg.returncode
        seconds = round(time.time() - t0, 1)
    finally:
        kill_group(relay)
    st = read_state(rd / "relay_state.json")
    statuses = [json.loads(l).get("status") for l in open(rd / "calls.jsonl", encoding="utf-8")] \
        if (rd / "calls.jsonl").exists() else []
    gen = generated_files(rd / "workspace" / name)
    cand, rep = map_files(gen, source_files(d), name)
    (rd / "mapping.json").write_text(json.dumps(rep, indent=2))
    code_dir = rd / "code"
    for r, c in cand.items():
        (code_dir / r).parent.mkdir(parents=True, exist_ok=True)
        (code_dir / r).write_text(c, encoding="utf-8")
    sc = run_tests(d, cand, python=a.python)
    (rd / "score.json").write_text(json.dumps({k: v for k, v in sc.items() if k != "cases"}, indent=2))
    return {"project": t, "condition": "MG", "description": "MetaGPT 0.8.1, default settings", "run_id": rid,
            "tokens": st["total_tokens"], "input_tokens": st["input_tokens"], "output_tokens": st["output_tokens"],
            "reasoning_tokens": st["reasoning_tokens"], "calls": st["calls"], "refused_calls": st["refused"],
            "provider_errors": st["errors"], "provider_refused": any(s in (401, 403, 404) for s in statuses),
            "cap": cap, "stopped_by_budget": bool(st["cap_reached"] or cap_stop), "timed_out": timed_out,
            "exit_code": code, "seconds": seconds, "files_generated": len(gen), "required_files": rep["required"],
            "mapped_by_path": rep["by_path"], "mapped_by_name": rep["by_name"], "missing_files": len(rep["missing"]),
            "passed": sc["passed"]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--plan", default=str(ROOT / "prereg" / "plan.yaml"))
    ap.add_argument("--block", default="experiment_5")
    ap.add_argument("--task", action="append", required=True)
    ap.add_argument("--runs", type=int, required=True, help="runs per project (decided by the development gate)")
    ap.add_argument("--run-cap", type=int, required=True, help="token cap per run")
    ap.add_argument("--task-ceiling", type=int, default=None, help="token ceiling for this job (default: plan)")
    ap.add_argument("--run-timeout", type=int, default=3600, help="seconds per run")
    ap.add_argument("--python", default=sys.executable, help="interpreter that runs the tests")
    ap.add_argument("--mgpt-python", default="/tmp/mgpt/bin/python")
    ap.add_argument("--upstream", default=None, help="dry run: fake chat-completions server")
    ap.add_argument("--reference", default=None, help="reference.json with the reference pass counts")
    ap.add_argument("--check-mapping", action="store_true",
                    help="no model calls: place the reference code in a MetaGPT-shaped folder, map and score it")
    ap.add_argument("--out", default=str(ROOT / "runs" / "experiment_5"))
    ap.add_argument("--results", default=str(ROOT / "results" / "experiment_5" / "metagpt"))
    a = ap.parse_args()

    if a.check_mapping:
        ok = True
        for t in a.task:
            d = task_dir(Path(a.data), t)
            name = re.sub(r"[^A-Za-z0-9_]", "_", t.split("/", 1)[1]).lower()
            req = source_files(d)
            gen = {f"{name}/{r}": ((d / "proj_with_test" / r) if (d / "proj_with_test" / r).exists() else (d / "proj_clean" / r)).read_bytes().decode("utf-8", errors="ignore") for r in req}
            cand, rep = map_files(gen, req, name)
            refp = run_tests(d, None, python=a.python)["passed"]
            got = run_tests(d, cand, python=a.python)["passed"]
            ok &= got == refp and not rep["missing"]
            print(f"{t}: mapping check {'OK' if got == refp and not rep['missing'] else 'FAILED'} "
                  f"(reference {refp}, mapped reference {got}, missing {len(rep['missing'])})", flush=True)
            if got != refp or rep["missing"]:      # diagnostics only; no model call has been made
                print("  required files:", req)
                print("  mapping report:", json.dumps({k: v for k, v in rep.items() if k != "pairs"})[:1500])
                print("  mapped paths:", sorted(cand)[:40])
                print("  test log tail (mapped reference):")
                print("\n".join("    " + ln for ln in run_tests(d, cand, python=a.python)["log_tail"].splitlines()[-40:]))
        if not ok:
            raise SystemExit("mapping check failed: fix the harness before any model call")
        return
    plan = yaml.safe_load(Path(a.plan).read_text())
    e5 = plan[a.block]
    m = {**plan["model"], **plan[e5["model"]]}
    frozen = plan_frozen_tag(Path(a.plan))
    if not a.upstream and not frozen:
        raise SystemExit("prereg/plan.yaml does not match any prereg-* tag. Create the release first.")
    ceiling = a.task_ceiling or e5["task_token_ceiling"]
    ref = json.loads(Path(a.reference).read_text()) if a.reference else {}
    res = Path(a.results)
    res.mkdir(parents=True, exist_ok=True)
    for t in a.task:
        d = task_dir(Path(a.data), t)
        refp = (ref.get(t) or {}).get("passed") or run_tests(d, None, python=a.python)["passed"]
        req = requirement(load_task(d))
        rows, failed, used = [], [], 0
        for rid in range(a.runs):
            left = ceiling - used
            if left <= 0:
                failed.append({"run_id": rid, "error": "task token ceiling reached; not run"})
                print(f"{t} MG run{rid}: not run (token ceiling {ceiling} reached)")
                continue
            r = one_run(a, m, d, t, rid, min(a.run_cap, left), req)
            used += r["tokens"]
            r["reference_passed"] = refp
            r["pass_rate"] = round(r["passed"] / refp, 4) if refp else 0.0
            rows.append(r)
            print(f"{t} MG run{rid}: pass={r['pass_rate']} ({r['passed']}/{refp}) tokens={r['tokens']} calls={r['calls']} "
                  f"files={r['files_generated']} mapped={r['mapped_by_path']}+{r['mapped_by_name']}/{r['required_files']} "
                  f"budget_stop={r['stopped_by_budget']} timeout={r['timed_out']} {r['seconds']}s", flush=True)
            if r["provider_refused"]:
                print("Stopping: the provider refused a call (key, credit, access or model).")
                break
        (res / f"{t.replace('/', '__')}.json").write_text(json.dumps({
            "task": t, "model": m["name"], "plan_tag": frozen, "git": git_state(), "reference_passed": refp,
            "dry_run": bool(a.upstream), "rows": rows, "failed_runs": failed, "job_tokens": used}, indent=2))
        print(f"{t}: tokens this job = {used}")


if __name__ == "__main__":
    main()
