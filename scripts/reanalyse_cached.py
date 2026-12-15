"""Task 2 of the Dec-2026 revision: re-analyse the cached RealBench runs.

No model is called. Reads the saved run folders (summary.json, run.json,
score.json, team.json) of Experiment 2 (DeepSeek) and Experiment 2b
(Nemotron) and writes, under results/reanalysis/:

  ledger.csv            one row per project x model x condition x run
  paired.csv            project-level paired effects of G7 against each control
  paired_summary.json   medians, means, exact sign-flip p, bootstrap intervals
  failures.csv          failure class per run that passed no test
  fragmentation.csv     classes split across agents, per condition
  fig_pareto.png        pass rate against tokens, per project (both models)

  python scripts/reanalyse_cached.py --exp2 <runs/experiment_2> --exp2b <runs/experiment_2b>
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import random
import re
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "reanalysis"
CAP = 8000                     # registered output cap per call in Experiments 2 and 2b
CONTROLS = ["G4", "G2", "GC", "G6"]
SEED = 20261215
B = 10000                      # bootstrap resamples


def final_scores(res_dir: Path) -> dict:
    """Final per-run scores as reported (after any registered re-scoring)."""
    out = {}
    for f in res_dir.glob("level*.json"):
        for r in json.loads(f.read_text())["rows"]:
            out[(r["project"], r["condition"], r["run_id"])] = r
    return out


def load_runs(root: Path, model: str, res_dir: Path) -> list[dict]:
    final = final_scores(res_dir)
    rows = []
    for summ in sorted(root.glob("*/*/run*/summary.json")):
        run = summ.parent
        s = json.loads(summ.read_text())
        fin = final.get((s["project"], s["condition"], s["run_id"]))
        rescored = bool(fin and (fin["passed"] != s["passed"] or fin.get("files_written") != s.get("files_written")))
        if fin:
            s = {**s, **{k: fin[k] for k in ("passed", "pass_rate", "tokens", "files_written") if k in fin}}
        r = json.loads((run / "run.json").read_text()) if (run / "run.json").exists() else {}
        sc = json.loads((run / "score.json").read_text()) if (run / "score.json").exists() else {}
        team = json.loads((run / "team.json").read_text()) if (run / "team.json").exists() else {}
        by_tag = (r.get("usage") or {}).get("by_tag") or {}
        outs = [v.get("output_tokens", 0) for k, v in by_tag.items() if k.startswith("agent")]
        max_out = max(outs) if outs else s.get("output_tokens", 0)
        cap_hits = sum(1 for o in outs if o >= CAP - 5) if outs else int(s.get("output_tokens", 0) >= CAP - 5)
        classes = [c for a in team.get("agents", []) for c in a.get("classes", [])]
        split = sum(1 for c, n in Counter(classes).items() if n > 1)
        n_classes = len(set(classes))
        exp_files = s.get("source_files_expected") or []
        missing = sorted(set(exp_files) - set(s.get("files_written") or []))
        rows.append(dict(
            model=model, project=s["project"], condition=s["condition"], run=s["run_id"], k=s["k"],
            k_star=s["k_star"], duties=s["duties"], passed=s["passed"], reference_passed=s["reference_passed"],
            pass_rate=s["pass_rate"], tokens=s["tokens"], input_tokens=s["input_tokens"],
            output_tokens=s["output_tokens"], calls=(r.get("usage") or {}).get("calls"),
            max_agent_output=max_out, cap_hits=cap_hits, agents=len(outs) or s["k"],
            stopped_by_budget=s.get("stopped_by_budget"), messages=s.get("messages"),
            message_tokens=s.get("message_tokens"), traceability=s.get("traceability"),
            files_expected=len(exp_files), files_missing=len(missing), missing=";".join(missing),
            classes=n_classes, classes_split=split,
            tests_failed=sc.get("failed"), tests_errors=sc.get("errors"), tests_total=sc.get("total"),
            rescored=rescored, log_tail="" if rescored else sc.get("log_tail", ""),
        ))
    return rows


PATTERNS = [
    ("syntax or merge error", r"SyntaxError|IndentationError|unexpected indent|invalid syntax"),
    ("circular import", r"circular import|partially initialized module"),
    ("missing module or name", r"ModuleNotFoundError|ImportError|cannot import name|NameError"),
    ("interface mismatch", r"AttributeError|TypeError|has no attribute|unexpected keyword|missing \d+ required"),
    ("environment", r"command not found|No space left|Timeout|timed out|Killed"),
]


def failure_class(row: dict) -> str:
    """Primary reason a run passed no test, from the saved test log and the token record."""
    log = row["log_tail"] or ""
    if row.get("rescored") and not log:
        return "re-scored after parser fix; log not kept"
    if row["cap_hits"] and row["files_missing"]:
        return "output cap (reply cut off, files missing)"
    for name, pat in PATTERNS:
        if re.search(pat, log):
            return name
    if row["files_missing"]:
        return "files missing"
    if re.search(r"AssertionError|assert ", log):
        return "wrong behaviour (assertions fail)"
    return "other or unclear"


def project_means(rows: list[dict]) -> dict:
    agg = defaultdict(list)
    for r in rows:
        agg[(r["model"], r["project"], r["condition"])].append(r)
    out = {}
    for key, rs in agg.items():
        out[key] = dict(pass_rate=st.mean(r["pass_rate"] for r in rs), tokens=st.mean(r["tokens"] for r in rs),
                        runs=len(rs), distinct_outcomes=len({(r["passed"], r["tokens"]) for r in rs}))
    return out


def sign_flip_p(diffs: list[float]) -> float:
    """Exact one-sided sign-flip (randomization) p for mean difference > 0; zeros kept (they add no change)."""
    obs = sum(diffs)
    n = len(diffs)
    hits = 0
    for signs in itertools.product([1, -1], repeat=n):
        if sum(s * d for s, d in zip(signs, diffs)) >= obs - 1e-12:
            hits += 1
    return hits / 2 ** n


def boot_ci(vals: list[float], fn, level=0.95, rng=None) -> tuple[float, float]:
    rng = rng or random.Random(SEED)
    n = len(vals)
    stats = sorted(fn([vals[rng.randrange(n)] for _ in range(n)]) for _ in range(B))
    lo = stats[int((1 - level) / 2 * B)]
    hi = stats[int((1 + level) / 2 * B) - 1]
    return lo, hi


def paired(pm: dict, model: str) -> tuple[list[dict], dict]:
    projects = sorted({p for (m, p, c) in pm if m == model})
    rows, summ = [], {}
    for ctrl in CONTROLS:
        d_pass, ratio, pairs = [], [], []
        for p in projects:
            a, b = pm.get((model, p, "G7")), pm.get((model, p, ctrl))
            if not a or not b:
                continue
            dp = a["pass_rate"] - b["pass_rate"]
            rt = a["tokens"] / b["tokens"] if b["tokens"] else float("nan")
            d_pass.append(dp)
            ratio.append(rt)
            pairs.append(p)
            rows.append(dict(model=model, control=ctrl, project=p, g7_pass=round(a["pass_rate"], 4),
                             ctrl_pass=round(b["pass_rate"], 4), diff_pass=round(dp, 4),
                             g7_tokens=round(a["tokens"]), ctrl_tokens=round(b["tokens"]), token_ratio=round(rt, 4)))
        if not d_pass:
            continue
        rng = random.Random(SEED)
        wins = sum(x > 1e-9 for x in d_pass)
        losses = sum(x < -1e-9 for x in d_pass)
        g7_tok = [pm[(model, p, "G7")]["tokens"] for p in pairs]
        c_tok = [pm[(model, p, ctrl)]["tokens"] for p in pairs]
        summ[ctrl] = dict(
            n_projects=len(d_pass), wins=wins, losses=losses, ties=len(d_pass) - wins - losses,
            mean_diff_pass=round(st.mean(d_pass), 4),
            mean_diff_pass_ci95=[round(x, 4) for x in boot_ci(d_pass, st.mean, rng=rng)],
            mean_diff_pass_ci90=[round(x, 4) for x in boot_ci(d_pass, st.mean, 0.90, rng=random.Random(SEED + 1))],
            exact_sign_flip_p_one_sided=round(sign_flip_p(d_pass), 4),
            median_of_ratios=round(st.median(ratio), 4),
            median_of_ratios_ci95=[round(x, 4) for x in boot_ci(ratio, st.median, rng=random.Random(SEED + 2))],
            ratio_of_medians=round(st.median(g7_tok) / st.median(c_tok), 4),
            ratio_of_totals=round(sum(g7_tok) / sum(c_tok), 4),
            projects_g7_cheaper=sum(r < 1 for r in ratio),
        )
    return rows, summ


def pareto_fig(pm: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"G2": "#7f7f7f", "G4": "#e08214", "GC": "#b2182b", "G6": "#8073ac", "G7": "#1b7837"}
    labels = {"G2": "Single agent", "G4": "Random team (same sizes)", "GC": "One agent per class",
              "G6": "Infomap", "G7": "Criterion (ours)"}
    models = sorted({m for (m, p, c) in pm})
    fig, axes = plt.subplots(1, len(models), figsize=(7.2, 3.2), sharey=True)
    for ax, model in zip(axes if len(models) > 1 else [axes], models):
        for c in ["G2", "G4", "GC", "G6", "G7"]:
            xs = [v["tokens"] / 1000 for (m, p, cc), v in pm.items() if m == model and cc == c]
            ys = [v["pass_rate"] for (m, p, cc), v in pm.items() if m == model and cc == c]
            ax.scatter(xs, ys, s=22 if c != "G7" else 34, c=colors[c], label=labels[c], alpha=0.85,
                       marker="o" if c != "G7" else "D", edgecolors="white", linewidths=0.4)
        ax.set_xscale("log")
        ax.set_xlabel("Tokens per run (thousands, log scale)", fontsize=8)
        ax.set_title("DeepSeek v4.1 Flash (Exp. 2)" if "deepseek" in model else "Nemotron 3 Ultra (Exp. 2b)", fontsize=8.5)
        ax.tick_params(labelsize=7)
        ax.grid(alpha=0.25, linewidth=0.5)
    (axes[0] if len(models) > 1 else axes).set_ylabel("Share of reference tests passed", fontsize=8)
    h, l = (axes[0] if len(models) > 1 else axes).get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, fontsize=6.8, frameon=False)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(path, dpi=220)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp2", type=Path, required=True)
    ap.add_argument("--exp2b", type=Path, required=True)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = (load_runs(a.exp2, "deepseek-v4.1-flash", ROOT / "results/experiment_2")
            + load_runs(a.exp2b, "nemotron-3-ultra", ROOT / "results/experiment_2b"))
    for r in rows:
        r["failure_class"] = failure_class(r) if r["passed"] == 0 else ""
    cols = [k for k in rows[0] if k != "log_tail"]
    with open(OUT / "ledger.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    pm = project_means(rows)
    all_rows, summary = [], {}
    for model in sorted({r["model"] for r in rows}):
        pr, sm = paired(pm, model)
        all_rows += pr
        summary[model] = sm
    with open(OUT / "paired.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0]))
        w.writeheader()
        w.writerows(all_rows)
    # failure taxonomy
    fails = [r for r in rows if r["passed"] == 0]
    tax = defaultdict(Counter)
    for r in fails:
        tax[(r["model"], r["condition"])][r["failure_class"]] += 1
    with open(OUT / "failures.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "condition", "failure_class", "runs"])
        for (m, c), cnt in sorted(tax.items()):
            for k, v in cnt.most_common():
                w.writerow([m, c, k, v])
    # fragmentation (classes split across agents)
    frag = defaultdict(list)
    for r in rows:
        if r["run"] == 0:
            frag[(r["model"], r["condition"])].append((r["classes_split"], r["classes"]))
    with open(OUT / "fragmentation.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "condition", "projects", "projects_with_split_class", "classes_split_total", "classes_total"])
        for (m, c), v in sorted(frag.items()):
            w.writerow([m, c, len(v), sum(1 for s, n in v if s), sum(s for s, n in v), sum(n for s, n in v)])
    # descriptive extras
    extra = {}
    for model in sorted({r["model"] for r in rows}):
        rs = [r for r in rows if r["model"] == model]
        extra[model] = dict(
            runs=len(rs),
            projects=len({r["project"] for r in rs}),
            runs_with_cap_hit={c: sum(1 for r in rs if r["condition"] == c and r["cap_hits"]) for c in ["G2", "G4", "GC", "G6", "G7"]},
            runs_per_condition={c: sum(1 for r in rs if r["condition"] == c) for c in ["G2", "G4", "GC", "G6", "G7"]},
            zero_pass_runs={c: sum(1 for r in rs if r["condition"] == c and r["passed"] == 0) for c in ["G2", "G4", "GC", "G6", "G7"]},
            projects_zero_in_all_conditions=sorted({p for p in {r["project"] for r in rs}
                                                     if all(r["passed"] == 0 for r in rs if r["project"] == p)}),
            identical_repeats=sum(1 for (m, p, c), v in pm.items() if m == model and v["runs"] > 1 and v["distinct_outcomes"] == 1),
            mean_pass={c: round(st.mean(v["pass_rate"] for (m, p, cc), v in pm.items() if m == model and cc == c), 4)
                       for c in ["G2", "G4", "GC", "G6", "G7"]},
            median_tokens={c: round(st.median(v["tokens"] for (m, p, cc), v in pm.items() if m == model and cc == c))
                           for c in ["G2", "G4", "GC", "G6", "G7"]},
        )
    (OUT / "paired_summary.json").write_text(json.dumps({"paired": summary, "descriptive": extra,
                                                         "notes": {"cap": CAP, "bootstrap": B, "seed": SEED}}, indent=1))
    pareto_fig(pm, OUT / "fig_pareto.png")
    print(json.dumps({"paired": summary, "descriptive": extra}, indent=1))


if __name__ == "__main__":
    main()
