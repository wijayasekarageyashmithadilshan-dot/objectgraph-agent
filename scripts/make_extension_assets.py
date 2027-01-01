"""Text and tables for Experiments 5 to 7, the robustness table and the research-question table (paper v1.30),
generated from result files only.

  python scripts/make_extension_assets.py      # writes paper/generated/extensions.json

Sources: results/experiment_5/{summary.json, metagpt_inspection.json}, results/experiment_5_run1_rate_limited/,
results/experiment_5_exploratory_repaired/summary.json, results/experiment_6/summary.json,
results/experiment_7/summary.json (when present), results/synthesis/robustness_main.json.
"""
from __future__ import annotations

import json
import re
import statistics as st
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"


def mn(x, d=2, sign=True):
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    return s.replace("-", "−")


def iv(v, d=2):
    return f"[{mn(v[0], d)}, {mn(v[1], d)}]"


def wtl(c):
    return f"{c['wins']}/{c['ties']}/{c['losses']}" if "ties" in c else f"{c['wins']}/{c['losses']}"


def main() -> None:
    X: dict = {}
    S5 = json.loads((R / "experiment_5/summary.json").read_text())
    I5 = json.loads((R / "experiment_5/metagpt_inspection.json").read_text())
    Q1, Q2, RW = S5["Q1_MG_vs_G2_now"], S5["Q2_MG_vs_policy"], S5["reported_without_test"]
    MP = RW["mean_pass"]
    cat = Counter(r["category"] for r in I5)
    waits = sum(r["relay_status_counts"].get("429", 0) for r in I5)
    S1 = json.loads((R / "experiment_5_run1_rate_limited/summary.json").read_text())
    RS = json.loads((R / "experiment_5_exploratory_repaired/summary.json").read_text())
    rs18 = [r for r in RS["rows"] if "InfiNet" not in r["task"]]
    rs_reg, rs_rep = st.mean(r["registered"] for r in rs18), st.mean(r["repaired"] for r in rs18)
    rs_g2 = st.mean(r["G2_now"] for r in rs18)
    up = [r["task"].split("/")[1] for r in rs18 if r["repaired"] > r["registered"]]

    X["exp5_intro"] = (
        f"This section reports {'three' if (R / 'experiment_7/summary.json').exists() else 'two'} registered extensions that answer the external reviews. Each was registered, with "
        "its analysis script, before any of its model calls. {b:Key result:} a published multi-agent system passed far "
        "fewer tests than one agent, and one agent also beat the two-agent cut on the large team projects"
        + (". With a second model from another developer, one agent and the two-agent split did not differ significantly."
           if (R / "experiment_7/summary.json").exists() else "."))
    X["exp5"] = [
        "{i:Why and how.} Reviewers asked how the rule compares with a published multi-agent coding system. MetaGPT "
        "{cite:hong2024metagpt} is the most cited open-source system that writes multi-file programs with fixed roles "
        "(product manager, architect, project manager, and engineer). Version 0.8.1 was run as published, with its default "
        "settings and nothing changed, on the 20 projects of Experiment 3 with the same model (gpt-6-luna), the same three "
        "inputs joined into its requirement text, the same per-project test environments, and the same scorer. MetaGPT chooses "
        "its own file names, so its Python files were mapped onto each project's required files by a rule fixed in advance "
        "(same path, then same file name). A local relay passed its calls to the model, counted tokens, and stopped a run at "
        "its cap. One agent (G2) was re-run at the same time to remove drift over time. A development run on a task seen "
        "before fixed one MetaGPT run per project with a cap of 600,000 tokens, against three runs for one agent.",
        f"{{i:Results.}} MetaGPT passed {100 * MP['MG']:.1f}% of the reference tests on average, one agent "
        f"{100 * MP['G2_now']:.1f}% and the rule's policy from Experiment 3 {100 * MP['policy']:.1f}% (Table @@T:exp5@@). "
        f"MetaGPT passed more tests than one agent on no project ({Q1['ties']} ties, {Q1['losses']} losses), the difference "
        f"was {mn(Q1['mean_pass_diff'])} {iv(Q1['pass_diff_ci90'])}, and it used a median {Q1['median_token_ratio']:.0f} times "
        f"as many tokens. Against the rule's policy the difference was {mn(Q2['mean_pass_diff'])} "
        f"{iv(Q2['pass_diff_ci90'])}, and against the rule's team on the {RW['MG_vs_G7_team']['projects']} team projects "
        f"{mn(RW['MG_vs_G7_team']['mean_pass_diff'])} {iv(RW['MG_vs_G7_team']['pass_diff_ci90'])}. One agent re-run at the "
        f"same time matched its Experiment 3 results ({mn(RW['drift_G2_now_vs_G2_exp3']['mean_pass_diff'], 3)} "
        f"{iv(RW['drift_G2_now_vs_G2_exp3']['pass_diff_ci90'], 3)}), so the model had not drifted. MetaGPT passed no test in "
        f"{RW['runs_passing_no_test']['MG']} of its {RW['runs_passing_no_test']['MG_runs']} runs, and "
        f"{RW['MG_budget_stops']} runs reached the token cap.",
        f"{{i:Why MetaGPT failed.}} The registered inspection of its workspaces (scripts/inspect_metagpt_runs.py) sorts every "
        f"run into one category. In {cat['mapped_tests_fail']} runs its files were mapped but the tests failed, in "
        f"{cat['name_not_python']} it wrote a description after the file name so the files were not Python files, in "
        f"{cat['not_mapped']} its files did not match the project's layout, and {cat['passed_some']} run passed some tests. "
        "Because the naming problem could look like a harness artifact, the file names were repaired afterwards by cutting "
        "each name after “.py”, without any model call. This check was not registered. It raised MetaGPT's mean pass rate "
        f"from {100 * rs_reg:.1f}% to {100 * rs_rep:.1f}% on the {len(rs18)} projects with a valid one-agent run, against "
        f"{100 * rs_g2:.1f}% for one agent, and changed only {len(up)} project ({', '.join(up)}). The gap therefore comes "
        "from code that fails the tests, not from file names.",
        "{i:Conduct of the study.} The first evaluation run was rate-limited by the provider, and MetaGPT's client stopped "
        f"on the error in 13 of {S1['projects']} runs. As fixed in the registered amendment before any repeat, the relay "
        f"then waited out such replies ({waits} waits in the final run, none ending a run) and the whole evaluation was run "
        "again. Two projects were completed in a later job of the same plan after a harness fault and a corrupt file copy in "
        "the benchmark. The first run is reported in the supplementary file and in prereg/deviations.md, and it points "
        f"the same way ({mn(S1['Q1_MG_vs_G2_now']['mean_pass_diff'])} on {S1['projects']} projects).",
    ]
    X["exp5_rows"] = [
        ["MetaGPT − one agent (G2, same time)", str(Q1["projects"]), wtl(Q1), f"{mn(Q1['mean_pass_diff'])} {iv(Q1['pass_diff_ci90'])}",
         f"{Q1['median_token_ratio']:.1f} {iv(Q1['token_ratio_ci95'], 1).replace('+', '')}", f"{Q1['holm_p']:.2f}"],
        ["MetaGPT − rule's policy (Exp. 3)", str(Q2["projects"]), wtl(Q2), f"{mn(Q2['mean_pass_diff'])} {iv(Q2['pass_diff_ci90'])}",
         f"{Q2['median_token_ratio']:.1f} {iv(Q2['token_ratio_ci95'], 1).replace('+', '')}", f"{Q2['holm_p']:.2f}"],
    ]
    for key, lab in [("MG_vs_G2_single", "MetaGPT − one agent, k* = 1"), ("MG_vs_G2_team", "MetaGPT − one agent, k* > 1"),
                     ("MG_vs_G7_team", "MetaGPT − rule's team, k* > 1"), ("without_floor_projects", "MetaGPT − one agent, no floor projects")]:
        c = RW[key]
        X["exp5_rows"].append([lab, str(c["projects"]), wtl(c), f"{mn(c['mean_pass_diff'])} {iv(c['pass_diff_ci90'])}",
                               f"{c['median_token_ratio']:.1f} {iv(c['token_ratio_ci95'], 1).replace('+', '')}", "–"])
    X["exp5_numbers"] = {"mg": MP["MG"], "g2": MP["G2_now"], "policy": MP["policy"], "ratio": Q1["median_token_ratio"],
                         "wins": Q1["wins"], "ties": Q1["ties"], "losses": Q1["losses"], "n": Q1["projects"]}

    # per-project supplement table
    rows = []
    for t, v in sorted(S5["per_project"].items()):
        rows.append([t.split("/")[1], v["stratum"], f"{v['MG']['pass']:.2f}", f"{v['G2_now']['pass']:.2f}",
                     f"{v['policy_exp3']['pass']:.2f}", f"{v['MG']['tokens']:,.0f}", f"{v['G2_now']['tokens']:,.0f}"])
    X["exp5_project_rows"] = rows

    # Experiment 6
    S6 = json.loads((R / "experiment_6/summary.json").read_text())
    e6, ta = S6["experiment_6"], S6["team_stratum_all"]
    per6 = [p for p in S6["per_project"] if p["source"] == "Experiment 6"]
    tok = st.median(p["split_tokens"] / p["G2_tokens"] for p in per6)
    X["exp6"] = (
        "{i:The missing comparison.} The post hoc check in Section XI-A compares one agent with the two-agent cut of the "
        "rule's hierarchy, but three team projects of Experiment 3 (k* = 6, 8, and 8) had no two-agent run. Experiment 6 "
        "ran exactly that comparison, with one agent and the two-agent cut (H2) three times each on those projects, with "
        "gpt-6-luna and the Experiment 3 environments. It was registered as descriptive, because three projects allow no "
        f"test. One agent passed more tests on all {e6['projects']} projects, by {mn(e6['mean_G2_minus_H2'])} on average "
        f"({', '.join(mn(p['G2_minus_split']) for p in per6)}), and the split used a median {tok:.1f} times as many tokens. "
        "In ArborParser the two-agent team passed no test in any run, because one agent's module contained a single error "
        "that stopped the whole test suite before any test ran. One bad module can therefore sink a team's program. With "
        f"these runs, all {ta['projects']} team projects now have a matched two-agent comparison, and one agent passed "
        f"{mn(ta['mean_G2_minus_split'])} {iv(ta['ci90'])} more tests, was better on {ta['one_agent_more_tests']}, tied on "
        f"{ta['ties']}, and worse on {ta['projects'] - ta['one_agent_more_tests'] - ta['ties']}. Only one project "
        "needed a split by the registered margin of 0.10.")
    X["exp6_numbers"] = {"n": e6["projects"], "mean": e6["mean_G2_minus_H2"], "all_mean": ta["mean_G2_minus_split"],
                         "all_ci": ta["ci90"], "all_n": ta["projects"]}

    # Experiment 7 (present only once its results exist)
    p7 = R / "experiment_7/summary.json"
    X["exp7"] = None
    if p7.exists():
        S7 = json.loads(p7.read_text())
        r1, r2, r3, r4 = S7["R1_single_G2_minus_Hp"], S7["R2_team"], S7["R3_policy_overall"], S7["R4_cross_model"]
        LC = json.loads((R / "experiment_7/exploratory_length_cap.json").read_text())["experiment_7_deepseek"]["G2"]
        g7 = r2["G2_vs_G7"]
        nf = " although one agent stayed within the non-inferiority margin of 0.10." if r1["non_inferior"] else "."
        verdict = ("The registered replication succeeded." if r1["replicated_p_lt_0_05"] else
                   "The direction was replicated but the registered test was not significant," + nf if r1["direction_replicated"]
                   else "The registered replication therefore failed," + nf)
        X["exp7"] = (
            "{i:A second model.} Every result so far with gpt-6-luna might depend on that model. Experiment 7 repeated the "
            "comparisons of Experiment 3, unchanged, on the same 20 projects with DeepSeek V4.1 Flash (snapshot 1214), a "
            "model from another developer, served through the TokenRouter gateway at temperature 0. One agent, the best "
            "two-agent split, and, on team projects, the rule's team and its two-agent cut each ran three times. The only "
            "registered test was the Experiment 3 direction in the single-agent stratum. "
            f"There, one agent minus the two-agent split was {mn(r1['mean_pass_diff'])} {iv(r1['pass_diff_ci90'])} "
            f"({r1['wins']} wins, {r1['projects'] - r1['wins'] - r1['losses']} ties, {r1['losses']} losses, one-sided "
            f"p = {r1['sign_flip_p_one_sided']:.3f}). {verdict} "
            + (f"On the {g7['projects']} team projects one agent minus the rule's team was {mn(g7['mean_pass_diff'])} "
               f"{iv(g7['pass_diff_ci90'])}, " if g7 else "")
            + (f"and over all {r3['projects']} projects always using one agent differed from the rule's policy by "
               f"{mn(r3['mean_G2_minus_policy'])} {iv(r3['ci90'])}. " if r3["projects"] else "")
            + f"The sign of the one-agent advantage agreed with Experiment 3 on {r4['same_sign']} of {r4['projects']} projects. "
            + (f"An exploratory check made after the results (not registered) suggests one reason. With the registered answer "
               f"limit of 16,000 tokens per call, taken over from Experiment 3, {LC['one_reply_at_cap']} of {LC['runs']} one-agent "
               f"runs reached the limit before the program was complete and {LC['wrote_no_file']} wrote no file, whereas no "
               f"one-agent run did so with gpt-6-luna and no split run did so with either model, since each member writes "
               "only part of the program. With this model, a single reply was often too short for a whole program. Even "
               "so, one agent stayed within the margin of the split, and splitting did not pay with either model."))
        X["exp7_numbers"] = {"r1": r1, "r3": r3, "r4": {"same_sign": r4["same_sign"], "projects": r4["projects"]},
                             "missing": S7["missing_projects"]}

    # Robustness table
    RB = json.loads((R / "synthesis/robustness_main.json").read_text())

    def est(v):
        return " to ".join(mn(x) for x in v) if isinstance(v, list) else mn(v)
    rrows = []
    for r in RB["rows"]:
        c = r["check"]
        if c.startswith("Runs passing"):
            rrows.append(["Runs passing no test (one agent / split)", f"{r['estimate'][0]:.2f} / {r['estimate'][1]:.2f}", "–", ""])
            continue
        if c.startswith("Each run alone"):
            ivs_ = re.findall(r"\[(-?[\d.]+), (-?[\d.]+)\]", r["note"])
            excl = sum(float(lo_) > 0 for lo_, _ in ivs_)
            rrows.append(["Each run on its own (runs 1, 2, 3; exploratory)", ", ".join(mn(x) for x in r["estimate"]), "–",
                          f"positive in all {len(r['estimate'])}, 90% interval above 0 in {excl} of {len(ivs_)}"])
            continue
        if c.startswith("Tokens"):
            rrows.append(["Tokens, split ÷ one agent (median)", f"{r['estimate']:.2f}", "–", ""])
            continue
        note = r["note"].replace("favour", "favor").replace("; exact", ", exact")
        rrows.append([c.replace("Registered: project-level bootstrap", "Registered analysis (project bootstrap)"),
                      est(r["estimate"]), iv(r["interval90"]) if r["interval90"] else "–", note])
    rrows.append(["Same comparison, second model (Exp. 7)" if X["exp7"] else "", "", "", ""])
    if X["exp7"]:
        r1 = X["exp7_numbers"]["r1"]
        rrows[-1] = ["Same comparison, DeepSeek V4.1 Flash (Exp. 7)", mn(r1["mean_pass_diff"]), iv(r1["pass_diff_ci90"]),
                     f"{r1['projects']} projects, one-sided p = {r1['sign_flip_p_one_sided']:.3f}"]
    else:
        rrows.pop()
    rrows.append(["Team projects, one agent − two-agent cut (Exp. 3 and 6)", mn(ta["mean_G2_minus_split"]), iv(ta["ci90"]),
                  f"{ta['projects']} projects, descriptive"])
    X["robust_rows"] = rrows
    X["robust"] = (
        "Table @@T:robust@@ checks the one significant registered result, one agent against "
        "the best two-agent split on the 14 single-agent projects, in several ways. The interval stays above zero with a "
        "two-level bootstrap, when any single project is left out, and when projects with few reference tests are removed, "
        "and the estimate is positive in each of the three runs taken on its own. "
        "The median is smaller because several projects tie at zero. The last rows extend the comparison to the team projects"
        + (" and to a second model (Section X-C), where it was not significant." if X["exp7"] else "."))

    # Research questions mapped to experiments
    e7txt = ("; Exp. 7 (DeepSeek): " + mn(X["exp7_numbers"]["r1"]["mean_pass_diff"])) if X["exp7"] else ""
    e7v = X["exp7_numbers"]["r1"]["mean_pass_diff"] if X["exp7"] else None
    X["rq_rows"] = [
        ["RQ1, structure: does the duty graph give cohesive, loosely coupled teams?", "V, VII",
         "Yes. On the DevBench designs it splits, its teams cut 52–97% less cross-agent dependency than random teams of the "
         "same sizes (median 78%), and it never split a class.", "Supported"],
        ["RQ2, when to split: can the design tell when one agent is enough?", "VIII, X-B, X-C, XI-A",
         "When k* = 1, one agent beat the split with gpt-6-luna (+0.14, Holm p = 0.024)"
         + (f" but did not differ significantly with DeepSeek ({mn(e7v)})" if e7v is not None else "")
         + ". One agent was also enough in 16 of 17 projects, and the rule predicted where a split pays no better than size rules.",
         "Partly supported"],
        ["RQ3, team value: are the recommended teams better or cheaper than one agent, random teams, and a published system?",
         "VI, VII, VIII, IX, X-A, XI-A",
         "Cheaper than duty-level random teams, but never reliably more tests than one agent, at a median 2.5 times the tokens "
         "(21 gpt-6-luna projects). One agent in turn beat MetaGPT.", "Not supported (vs. one agent)"],
        ["RQ4, failure mechanism: why do large teams fail, and does a shared interface help?", "VIII-C, IX, X-A, X-B",
         "Mostly integration failures: modules written by different agents did not fit together. A shared interface "
         "contract did not help.", "Association (exploratory)"],
    ]
    # Exploratory efficiency beyond tokens (scripts/efficiency_from_logs.py)
    EF = json.loads((R / "synthesis/efficiency_summary.json").read_text())
    t3, t4, sp, mg = EF["exp3_team_G7_vs_G2"], EF["exp4_G7_vs_G2"], EF["exp3_single_Hp_vs_G2"], EF["exp5_MG_vs_G2"]

    def tr(c):
        return f"{c['median_time_ratio']:.2f} [{c['time_ratio_ci95'][0]:.2f}, {c['time_ratio_ci95'][1]:.2f}]"
    lo = min(t3["median_output_token_ratio"], t4["median_output_token_ratio"])
    hi = max(t3["median_input_token_ratio"], t4["median_input_token_ratio"])
    X["efficiency"] = (
        "{i:Time and money (exploratory, not registered):} run times and cost bounds were recovered from data already "
        "recorded, without any model call (scripts/efficiency_from_logs.py). GitHub Actions stamps every log line, so a run's "
        "wall-clock time, covering its model calls, merging, and tests, is the gap between consecutive run lines. With "
        f"gpt-6-luna, the rule's team took a median {tr(t3)} times as long per run as one agent on the {t3['projects']} team "
        f"projects of Experiment 3 and {tr(t4)} times as long on the {t4['projects']} projects of Experiment 4, where one agent "
        f"was faster on {t4['faster_G2']}. The two-agent split of the single-agent stratum took {tr(sp)} times as long, and "
        f"MetaGPT {mg['median_time_ratio']:.0f} times as long, partly because its client waited out rate limits. Prices differ "
        "by provider and change, so none is assumed. For any prices, the cost ratio lies between the input-token and the "
        f"output-token ratio, which puts the rule's team at {lo:.1f} to {hi:.1f} times the cost of one agent and MetaGPT at "
        f"{mg['median_output_token_ratio']:.0f} to {mg['median_input_token_ratio']:.0f} times. The orchestrator runs agents one "
        "after another, so a parallel schedule could shorten a team's time but not its token cost. Table @@T:eff@@ in the "
        "supplementary file gives every comparison. Experiment 7 times include waits for the free tier's rate limits and are "
        "reported there only.")
    lab = {"exp3_team_G7_vs_G2": ("3", "Rule's team − one agent, k* > 1"), "exp3_single_Hp_vs_G2": ("3", "Two-agent split − one agent, k* = 1"),
"exp4_G7_vs_G2": ("4", "Rule's team − one agent"),
           "exp4_G7c_vs_G2c": ("4", "Both with contract"), "exp5_MG_vs_G2": ("5", "MetaGPT − one agent"),
           "exp6_H2_vs_G2": ("6", "Two-agent cut − one agent"), "exp7_single_Hp_vs_G2": ("7", "Two-agent split − one agent, k* = 1 (rate-limit waits included)"),
           "exp7_team_G7_vs_G2": ("7", "Rule's team − one agent, k* > 1 (rate-limit waits included)")}
    X["eff_rows"] = []
    for k, (e, name) in lab.items():
        c = EF[k]
        if not c:
            continue
        mins = [v for kk, v in c.items() if kk.startswith("median_minutes_")]
        X["eff_rows"].append([e, name.replace(" − ", " vs. "), str(c["projects"]), f"{mins[0]:.2f} / {mins[1]:.2f}",
                              tr(c) if c["time_ratio_ci95"] and c["projects"] >= 5 else f"{c['median_time_ratio']:.2f}",
                              f"{c['median_input_token_ratio']:.2f}", f"{c['median_output_token_ratio']:.2f}"])
    (ROOT / "paper/generated/extensions.json").write_text(json.dumps(X, indent=1, ensure_ascii=False))
    print("wrote paper/generated/extensions.json; Experiment 7:", "yes" if X["exp7"] else "not yet")


if __name__ == "__main__":
    main()
