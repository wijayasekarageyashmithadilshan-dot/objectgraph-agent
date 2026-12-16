"""Why did runs fail? Classifies every Experiment 3 run from its saved test log (no model calls).

Categories (first match wins, from the pytest log tail and summary):
  stopped_by_budget   the 200k per-run cap stopped the run
  missing_files       an expected source file was not written
  integration         the generated modules do not fit together: a source module imports a name another
                      module does not define, a circular import, mixed relative/absolute import styles, or
                      an import of a project module nobody wrote
  test_interface      a test imports a name the generated code does not define
  code_error          a module fails on its own (syntax error, undefined name)
  all_tests_fail      tests ran; none passed
  partial             tests ran; some passed
Writes results/experiment_3/diagnosis.csv and diagnosis.json.
"""
import argparse, csv, json, re, statistics
from collections import Counter, defaultdict
from pathlib import Path


def _frame_before(lines, i):
    for j in range(i - 1, -1, -1):
        m = re.match(r"^([\w./-]+\.py):\d+: in ", lines[j].strip())
        if m:
            return m.group(1)
    return ""

def classify(s, sc):
    log = sc.get("log_tail") or ""
    if s.get("stopped_by_budget"):
        return "stopped_by_budget", ""
    miss = sorted(set(s.get("source_files_expected", [])) - set(s.get("files_written", [])))
    if miss:
        return "missing_files", ";".join(miss)
    if s["passed"] > 0:
        return "partial", ""
    lines = log.splitlines()
    errs = [(i, l) for i, l in enumerate(lines) if re.match(r"^E\s+\w+(Error|Exception)", l.strip())]
    if not errs:
        return "all_tests_fail", ""
    i, l = errs[-1]
    msg = l.strip()[1:].strip()[:120]
    where = _frame_before(lines, i)
    in_tests = where.startswith("tests/") or "/tests/" in where or Path(where).name.startswith("test")
    if ("partially initialized" in l or "relative import" in l
            or re.search(r"No module named '(src\.)?[a-z_]+'", l) and not in_tests):
        return "integration", msg
    if "cannot import name" in l:
        return ("test_interface" if in_tests else "integration"), msg
    if re.search(r"(SyntaxError|IndentationError|NameError)", l):
        return "code_error", msg
    if "No module named" in l:
        return "test_interface" if in_tests else "integration", msg
    return "all_tests_fail", msg

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="runs/experiment_3")
    ap.add_argument("--out", default="results/experiment_3")
    a = ap.parse_args()
    rows = []
    for f in sorted(Path(a.runs).glob("*/*/run*/summary.json")):
        s = json.loads(f.read_text())
        scf = f.parent / "score.json"
        sc = json.loads(scf.read_text()) if scf.exists() else {}
        cat, detail = classify(s, sc)
        rows.append({"project": s["project"], "condition": s["condition"], "run_id": s["run_id"], "k": s["k"],
                     "k_star": s["k_star"], "pass_rate": s["pass_rate"], "tokens": s.get("tokens"),
                     "messages": s.get("messages"), "category": cat, "detail": detail})

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with open(out / "diagnosis.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    def band(k): return "k=1" if k == 1 else "k=2-3" if k <= 3 else "k=4-6" if k <= 6 else "k=7-9"
    by_band = defaultdict(list)
    for r in rows: by_band[band(r["k"])].append(r)
    summary = {"runs": len(rows), "by_category": dict(Counter(r["category"] for r in rows)), "by_team_size": {}}
    for b in sorted(by_band):
        rs = by_band[b]
        summary["by_team_size"][b] = {
            "runs": len(rs), "mean_pass": round(statistics.mean(r["pass_rate"] for r in rs), 3),
            "zero_pass_share": round(sum(r["pass_rate"] == 0 for r in rs) / len(rs), 3),
            "integration_share": round(sum(r["category"] == "integration" for r in rs) / len(rs), 3),
            "categories": dict(Counter(r["category"] for r in rs))}
    (out / "diagnosis.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
