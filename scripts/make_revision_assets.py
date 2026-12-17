"""Text and tables for the December 2026 revision (Q1 draft v1.14), generated from result files.

  python scripts/make_revision_assets.py      # writes paper/generated/revision.json

Sources: results/experiment_2b/*.json, results/reanalysis/{paired_summary.json, failures.csv,
fragmentation.csv, replay_tokens.csv}, results/alternatives/summary.json, prereg/plan.yaml.
"""
from __future__ import annotations

import csv
import json
import statistics
import statistics as st
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SHORT = {"draeician_crules": "crules", "salvozappa_gattino": "gattino", "FreddyRodgers_emojichef": "emojichef",
         "aliyun_alibabacloud-dms-mcp-server": "alibaba-dms-mcp", "antoine311200_torchcolor": "torchcolor",
         "pab1it0_adx-mcp-server": "adx-mcp", "rileydakota_crx-analyzer": "crx-analyzer", "Reconnaissance": "Reconnaissance"}


def f2(x):
    return f"{x:.2f}"


def pm(x):
    return ("+" if x > 0 else "−" if x < 0 else "") + f"{abs(x):.2f}"


def ci(v):
    return f"[{pm(v[0])}, {pm(v[1])}]"


def main() -> None:
    P = json.loads((ROOT / "results/reanalysis/paired_summary.json").read_text())
    ALT = json.loads((ROOT / "results/alternatives/summary.json").read_text())
    plan = yaml.safe_load((ROOT / "prereg/plan.yaml").read_text())["experiment_3"]
    ds, nm = P["paired"]["deepseek-v4.1-flash"], P["paired"]["nemotron-3-ultra"]
    dd, dn = P["descriptive"]["deepseek-v4.1-flash"], P["descriptive"]["nemotron-3-ultra"]

    # Experiment 2b per-task table
    rows2b = []
    for f in sorted((ROOT / "results/experiment_2b").glob("level*.json")):
        d = json.loads(f.read_text())
        by = {r["condition"]: r for r in d["rows"]}
        name = SHORT.get(d["task"].split("/")[1], d["task"].split("/")[1])
        rows2b.append([name] + [f'{by[c]["pass_rate"]:.2f} ({by[c]["k"]})' for c in ["G2", "G4", "GC", "G6", "G7"]]
                      + [f'{by["G7"]["tokens"] / 1000:.0f}k / {by["G4"]["tokens"] / 1000:.0f}k'])
    rows2b.append(["Mean"] + [f2(dn["mean_pass"][c]) for c in ["G2", "G4", "GC", "G6", "G7"]]
                  + [f'{dn["median_tokens"]["G7"] / 1000:.0f}k / {dn["median_tokens"]["G4"] / 1000:.0f}k'])

    paired_rows = []
    names = {"G4": "Random, same sizes (G4)", "G2": "Single agent (G2)", "GC": "One per class (GC)", "G6": "Infomap (G6)"}
    for model, src in [("DeepSeek V4.1 Flash", ds), ("Nemotron 3 Ultra", nm)]:
        for c in ["G4", "G2", "GC", "G6"]:
            x = src[c]
            paired_rows.append([model, names[c], f'{x["wins"]} / {x["ties"]} / {x["losses"]}',
                                f'{pm(x["mean_diff_pass"])} {ci(x["mean_diff_pass_ci95"])}',
                                f'{x["median_of_ratios"]:.2f} [{x["median_of_ratios_ci95"][0]:.2f}, {x["median_of_ratios_ci95"][1]:.2f}]',
                                f'{x["projects_g7_cheaper"]}/{x["n_projects"]}'])

    frag = {(r["model"], r["condition"]): r for r in csv.DictReader(open(ROOT / "results/reanalysis/fragmentation.csv"))}
    fails = list(csv.DictReader(open(ROOT / "results/reanalysis/failures.csv")))
    ds_f = [r for r in fails if r["model"].startswith("deepseek")]
    ds_zero = sum(int(r["runs"]) for r in ds_f)
    ds_missing = sum(int(r["runs"]) for r in ds_f if r["failure_class"] == "missing module or name")
    ds_cap = sum(int(r["runs"]) for r in ds_f if r["failure_class"].startswith("output cap"))
    rep = list(csv.DictReader(open(ROOT / "results/reanalysis/replay_tokens.csv")))
    rep_med = st.median(float(r["replay_G7_over_G4"]) for r in rep)
    mod_med = st.median(float(r["model_G7_over_G4"]) for r in rep)
    out_med = st.median(float(r["model_output_G7_over_G4"]) for r in rep)
    big = {SHORT[r["task"].split("/")[1]]: r for r in rep}
    g4f_ds, g4f_nm = frag[("deepseek-v4.1-flash", "G4")], frag[("nemotron-3-ultra", "G4")]
    capd = dd["runs_with_cap_hit"]
    capn = dn["runs_with_cap_hit"]

    REV = {}
    REV["exp2b"] = (
        "A second model family, NVIDIA Nemotron 3 Ultra (temperature 0, one run per condition), was run on the same tasks "
        "under a pre-registered amendment; Camera was excluded because its reference tests did not run in the second sandbox, "
        f"leaving {len(rows2b) - 1}. Two reply-format faults of this model were fixed in the parser and all runs were rebuilt "
        "from the saved replies without new calls; seven runs changed and are listed in the repository. Table @@T:exp2b@@ gives "
        f"every task. Four tasks have a condition above zero and four score zero in every condition. The criterion’s teams used a "
        f"median {100 * (1 - nm['G4']['median_of_ratios']):.0f}% fewer tokens than random teams of the same sizes but passed no more "
        f"tests ({nm['G4']['wins']} wins, {nm['G4']['losses']} losses; mean pass rate {f2(dn['mean_pass']['G7'])} against "
        f"{f2(dn['mean_pass']['G4'])}). With this model, one agent per class did not collapse (mean {f2(dn['mean_pass']['GC'])}, "
        f"the same as a single agent). Replies reached the 8,000-token output cap in {sum(capn.values())} of {dn['runs']} runs.")
    REV["exp2b_rows"] = rows2b
    REV["rean1"] = (
        "All cached runs of Experiments 2 and 2b were re-analysed without new model calls (scripts/reanalyse_cached.py): a ledger "
        "of every run with tokens, cap hits, files written and test counts; project-level paired effects with bootstrap intervals; "
        "a failure class for every run that passed no test; and the number of classes each team splits (Table @@T:paired@@). "
        f"Against random teams of the same sizes, the mean pass-rate difference was {pm(ds['G4']['mean_diff_pass'])} "
        f"(95% interval {ci(ds['G4']['mean_diff_pass_ci95'])}) with the first model and {pm(nm['G4']['mean_diff_pass'])} "
        f"({ci(nm['G4']['mean_diff_pass_ci95'])}) with the second. Neither interval excludes a loss of 0.03 to 0.13, so the data "
        "do not show equal correctness either. The token ratios are medians of within-project ratios; the ratio of medians is "
        f"{ds['G4']['ratio_of_medians']:.2f} and {nm['G4']['ratio_of_medians']:.2f}. Against a single agent, the criterion’s teams "
        f"cost {ds['G2']['median_of_ratios']:.1f} and {nm['G2']['median_of_ratios']:.1f} times as many tokens and were never cheaper.")
    REV["paired_rows"] = paired_rows
    REV["rean2"] = (
        f"{'Random teams split classes'}: G4 assigns duties at random, so it split at least one class in every project "
        f"({g4f_ds['projects_with_split_class']} of {g4f_ds['projects']} and {g4f_nm['projects_with_split_class']} of "
        f"{g4f_nm['projects']}; {g4f_ds['classes_split_total']} of {g4f_ds['classes_total']} classes with the first model), "
        "whereas the criterion, one agent per class and Infomap never did. A split class makes two agents receive and rewrite "
        "the same class, which costs tokens whatever the model does. A zero-call replay separates the two effects: when every "
        "agent returns its share of the reference code (so output is fixed), the criterion’s teams still cost a median "
        f"{rep_med:.2f} of the random teams’ tokens on the six replayable tasks, against {mod_med:.2f} with the model. On the two "
        f"largest designs nearly all of the saving is structural (alibaba-dms-mcp {big['alibaba-dms-mcp']['replay_G7_over_G4']} "
        f"replayed against {big['alibaba-dms-mcp']['model_G7_over_G4']} with the model; torchcolor "
        f"{big['torchcolor']['replay_G7_over_G4']} against {big['torchcolor']['model_G7_over_G4']}); on the small designs the model "
        f"wrote less output for the criterion’s teams (median output ratio {out_med:.2f}). The confirmatory study therefore "
        "uses a class-atomic random control (Section VIII). Fig. @@F:pareto@@ plots pass rate against tokens for every project.")
    REV["pareto_caption"] = ("Pass rate against tokens per run for every RealBench project and condition (project means), "
                             "with DeepSeek V4.1 Flash (left) and Nemotron 3 Ultra (right). Points at zero are failed projects.")
    REV["rean3"] = (
        f"With the first model, {ds_missing} of the {ds_zero} runs that passed no test failed on a missing module or name, "
        f"{ds_cap} were cut off at the output cap with files missing, and the rest failed on circular imports, interface "
        "mismatches or unclear causes (results/reanalysis/failures.csv). Missing names usually come from tests that call helpers "
        "absent from the design, which no partition can fix. The cap was hit by "
        f"{capd['G2']} of 27 single-agent runs and {capd['G7']} of 27 criterion-team runs with the first model, and by "
        f"{capn['G2']} of 8 and {capn['G7']} of 8 with the second, so a per-call cap also limits a single agent that must write "
        f"the whole project in one reply. {len(dd['projects_zero_in_all_conditions'])} of 9 and "
        f"{len(dn['projects_zero_in_all_conditions'])} of 8 projects scored zero in every condition; they are kept in every analysis.")
    m = plan["margins"]
    E3 = json.loads((ROOT / "results/experiment_3/summary.json").read_text())
    Q = E3["questions"]
    DG = json.loads((ROOT / "results/experiment_3/diagnosis.json").read_text())
    TT = json.loads((ROOT / "results/experiment_3/token_total.json").read_text())
    SEL = json.loads((ROOT / "results/experiment_3/exp3_selected.json").read_text())
    nexc = len(SEL["excluded"]); nnc = sum(len(v) for v in SEL.get("not_checked", {}).values())
    nT, nS = len(E3["tasks"]["team"]), len(E3["tasks"]["single"]); nF = len(E3["floor_projects"])
    H = E3["holm"]
    SUP = json.loads((ROOT / "results/experiment_3/supplementary.json").read_text())
    q4f = SUP["sensitivity_without_floor"]["Q4_G2_vs_Hp"]; RV = SUP["run_variability"]; LAM = SUP["lambda_kstar_team_stratum"]

    def iv(q):
        return f"{q['mean_pass_diff']:+.3f} [{q['pass_diff_ci90'][0]:.3f}, {q['pass_diff_ci90'][1]:.3f}]".replace("-", "−")

    def tr(q):
        return f"{q['median_token_ratio']:.2f} [{q['token_ratio_ci95'][0]:.2f}, {q['token_ratio_ci95'][1]:.2f}]"
    q4, q1a, q1, q2t, q2g8, q2all, q8t = (Q["Q4_G2_vs_Hp"], Q["Q1_G7_vs_G4a"], Q["Q1_G7_vs_G4"], Q["Q2_team_G7_vs_G2"],
                                          Q["Q2_all_P_vs_G8"], Q["Q2_all_P_vs_G2"], Q["Q2_team_G7_vs_G8"])
    REV["exp3_numbers"] = {"q4_diff": q4["mean_pass_diff"], "q4_wins": q4["wins"], "q4_losses": q4["losses"],
                           "q4_holm": H["Q4_G2_vs_Hp"], "q4_saving": round(1 - q4["median_token_ratio"], 2)}
    bt = DG["by_team_size"]
    import csv as _csv
    _big = [r for r in _csv.DictReader(open(ROOT / "results/experiment_3/diagnosis.csv"))
            if r["project"] in ("level3/ArborParser", "level3/Sikerdebaard_ducopy") and int(r["k"]) >= 7]
    _nz = [float(r["pass_rate"]) for r in _big if float(r["pass_rate"]) > 0]
    BIG = {"runs": len(_big), "zero": len(_big) - len(_nz), "lo": min(_nz), "hi": max(_nz)}
    REV["exp3"] = [
        "Experiments 2 and 2b compare grouping at a fixed size, use only projects on which the criterion splits, and use a random "
        "control that splits classes. A confirmatory study was therefore registered before any of its model calls. Its first run "
        "(plan v1.13) kept only 5 of 34 candidates, because most could not be tested in one shared environment; it is reported "
        "in the repository as underpowered. Amendment v1.14 was registered before any further call (release tag prereg-v1.14): "
        "each project is tested in its own environment built from its declared requirements, every condition runs three times, and "
        "the model is gpt-6-luna on Azure OpenAI with reasoning effort low and 16,000 completion tokens per call. Questions, margins, "
        "decision rules and the analysis script were unchanged.",
        "{bi:Projects:} all RealBench projects not used before, split into a single-agent stratum (k* = 1) and a team stratum "
        "(2 ≤ k* ≤ 8, at most 120 duties), are ordered by a seeded shuffle with difficulty levels interleaved; in that order, a "
        "project is kept if its reference code passes at least one of its own tests and empty code passes none, up to "
        f"{plan['eval_per_stratum']} per stratum. Of 34 candidates, {nS} single-agent and {nT} team projects were kept, {nexc} were "
        f"excluded (no tests shipped, or the reference passed no test in its own environment) and {nnc} were not checked because "
        "the single-agent stratum was full; the team stratum was exhausted. Two earlier projects served only as a development gate "
        "for the output cap and are not pooled.",
        "{bi:Conditions:} in the team stratum, the single agent (G2), the criterion’s team (G7), class-atomic random teams with the "
        "same number of agents and classes per agent (G4a), duty-level random teams as before (G4), the criterion’s own hierarchy at "
        "k* − 1 (Hm) and k* + 1 (Hp), and a one-call LLM architect (G8). In the single-agent stratum, G2 against the best two-agent "
        "split (Hp), class-atomic random two-agent teams (G4a), one agent per class (GC) and G8. Every condition runs three times "
        "(random ones with three different teams), averaged within project; the deployment did not accept a temperature, so its "
        "default sampling was used.",
        "{bi:Decision rules:} grouping is judged efficient if the median token ratio of G7 to G4a is at most "
        f"{1 - m['meaningful_saving']:.2f} with a 95% upper bound below 1 and the 90% interval of the pass-rate difference lies above "
        f"−{m['delta_pass']:.2f}; splitting is judged useful only if G7 passes more tests than G2 with a 90% interval above zero; in "
        "the single-agent stratum, G2 is judged non-inferior to each split if the 90% interval lies above −0.10. Intervals are "
        "project bootstraps; exact one-sided sign-flip tests are secondary, with Holm correction across the four registered "
        "superiority tests, and p > 0.05 is never read as parity (scripts/analyse_exp3.py, written before any call).",
        "{bi:Results:} Table @@T:exp3@@ and Fig. @@F:exp3fig@@ give every registered comparison. "
        f"{{i:Not splitting when k* = 1 is confirmed.}} On the {nS} single-agent projects, one agent passed more tests than the best "
        f"two-agent split on {q4['wins']} projects and fewer on {q4['losses']} (mean difference {iv(q4)}; Holm-adjusted p = "
        f"{H['Q4_G2_vs_Hp']:.3f}) with a median {100 * (1 - q4['median_token_ratio']):.0f}% fewer tokens, and it was non-inferior "
        "to class-atomic random splits and to one agent per class. "
        f"{['No', 'One', 'Two', 'Three', 'Four', 'Five'][nF]} of these projects scored zero in every condition and are kept, as "
        f"registered; without them, as the floor rule also requires, the result is unchanged ({q4f['wins']} wins, "
        f"{q4f['losses']} loss, mean difference {iv(q4f)}; supplementary script, see prereg/deviations.md). "
        f"{{i:Splitting when k* > 1 did not pay.}} On the {nT} team projects, the criterion’s team passed fewer tests than one agent "
        f"(mean difference {iv(q2t)}) at a median {q2t['median_token_ratio']:.1f} times its tokens, so the registered condition for "
        "useful splitting was not met. "
        f"{{i:Grouping:}} against class-atomic random teams of the same sizes, G7 won {q1a['wins']} projects and lost "
        f"{q1a['losses']} (mean difference {iv(q1a)}; Holm-adjusted p = {H['Q1_G7_vs_G4a']:.2f}), but used the same tokens "
        f"(median ratio {q1a['median_token_ratio']:.2f}), so the registered efficiency condition was not met; of the three ties, "
        "two are projects on which the criterion’s team is one agent per class and so coincides with every class-atomic draw, "
        "and the third is the largest design, on which both passed no test. "
        f"{{i:Against the architect:}} over all {nS + nT} projects the criterion’s policy used a median "
        f"{100 * (1 - q2g8['median_token_ratio']):.0f}% fewer tokens than G8 but was not shown non-inferior in correctness (mean "
        f"difference {iv(q2g8)}). Adjacent sizes (Hm, Hp) gave no consistent direction; the intervals are wide. In total "
        f"{TT['provider_calls']} calls sent {TT['input_tokens'] / 1e6:.1f} million input and {TT['output_tokens'] / 1e6:.1f} "
        "million output tokens.",
    ]
    REV["exp3_rows"] = [
        ["Single", "G2 − Hp (best 2-agent split)", f"{q4['projects']}", f"{q4['wins']}/{q4['losses']}", iv(q4), tr(q4), f"{H['Q4_G2_vs_Hp']:.3f}"],
        ["Single", "G2 − G4a (class-atomic random)", f"{Q['Q4_G2_vs_G4a']['projects']}", f"{Q['Q4_G2_vs_G4a']['wins']}/{Q['Q4_G2_vs_G4a']['losses']}", iv(Q["Q4_G2_vs_G4a"]), tr(Q["Q4_G2_vs_G4a"]), "–"],
        ["Single", "G2 − GC (one per class)", f"{Q['Q4_G2_vs_GC']['projects']}", f"{Q['Q4_G2_vs_GC']['wins']}/{Q['Q4_G2_vs_GC']['losses']}", iv(Q["Q4_G2_vs_GC"]), tr(Q["Q4_G2_vs_GC"]), "–"],
        ["Team", "G7 − G4a (class-atomic random)", f"{q1a['projects']}", f"{q1a['wins']}/{q1a['losses']}", iv(q1a), tr(q1a), f"{H['Q1_G7_vs_G4a']:.2f}"],
        ["Team", "G7 − G4 (duty-level random)", f"{q1['projects']}", f"{q1['wins']}/{q1['losses']}", iv(q1), tr(q1), "–"],
        ["Team", "G7 − G2 (one agent)", f"{q2t['projects']}", f"{q2t['wins']}/{q2t['losses']}", iv(q2t), tr(q2t), "–"],
        ["Team", "G7 − G8 (LLM architect)", f"{q8t['projects']}", f"{q8t['wins']}/{q8t['losses']}", iv(q8t), tr(q8t), "–"],
        ["All", "Policy − G2", f"{q2all['projects']}", f"{q2all['wins']}/{q2all['losses']}", iv(q2all), tr(q2all), f"{H['Q2_all_P_vs_G2']:.2f}"],
        ["All", "Policy − G8", f"{q2g8['projects']}", f"{q2g8['wins']}/{q2g8['losses']}", iv(q2g8), tr(q2g8), f"{H['Q2_all_P_vs_G8']:.2f}"],
    ]
    REV["exp3_fig_caption"] = ("Experiment 3. (a) Registered comparisons: mean difference in pass rate with 90% project-bootstrap "
                               "interval; the dashed line is the −0.10 non-inferiority margin. (b) Share of runs, over all "
                               "conditions and projects, that passed no test, by number of agents; orange marks runs in which the "
                               "generated modules did not fit together (exploratory).")
    REV["exp3_diag"] = (
        "{bi:Why large teams failed (exploratory, not registered):} every run was classified from its saved test log "
        "(scripts/diagnose_exp3.py, no model calls). The share of runs that passed no test rose with the number of agents: "
        f"{bt['k=1']['zero_pass_share']:.0%} with one agent, {bt['k=2-3']['zero_pass_share']:.0%} with two or three, "
        f"{bt['k=4-6']['zero_pass_share']:.0%} with four to six and {bt['k=7-9']['zero_pass_share']:.0%} with seven to nine "
        f"({bt['k=7-9']['runs']} runs). The rise is mostly integration failure, in which separately written modules do not fit "
        "together (a name imported but never defined, a circular import, mixed import styles), so no test can be collected: "
        f" {bt['k=1']['integration_share']:.0%}, {bt['k=2-3']['integration_share']:.0%}, "
        f"{bt['k=4-6']['integration_share']:.0%} and {bt['k=7-9']['integration_share']:.0%} of runs in the same bands. Team size "
        "is confounded with project size across projects, so the two largest designs were examined separately. There, large teams "
        f"were all-or-nothing: of {BIG['runs']} runs with seven to nine agents, whether formed by the criterion, at random or class "
        f"by class, {BIG['zero']} passed no test, while the {BIG['runs'] - BIG['zero']} whose modules fitted together passed "
        f"{BIG['lo']:.0%}–{BIG['hi']:.0%} of the reference tests; the architect’s teams of three to six agents passed 74–86% and "
        "one agent 29% and 64%. The failure is therefore one of coordination rather than capability: the design graph measures "
        "coupling in the design, not the cost of agreeing on interfaces, which grows with every additional owner. The same "
        f"all-or-nothing pattern explains the run-to-run variation: in {RV['conditions_with_zero_and_nonzero_runs']} of "
        f"{RV['conditions_with_repeats']} conditions with distinct repeated runs, one run passed no test and another passed some. "
        f"The optional per-agent penalty would "
        "not have avoided these teams: in the λ curves computed before Experiment 3 (Section V), k* stays at 8 for both large "
        f"designs up to λ = 0.3, and for ducopy up to λ = 1. A penalty on head count is therefore not a substitute for a model of "
        "interface coordination.")
    OC = json.loads((ROOT / "results/experiment_3/oracle_coupling.json").read_text())
    cb, cc = OC["criterion_size_is_best_tested"], OC["coupling_vs_integration"]
    g2 = [statistics.mean(r["pass_rate"] for r in json.loads(f.read_text())["rows"] if r["condition"] == "G2")
          for f in sorted((ROOT / "results/experiment_3").glob("level*.json"))]
    REV["exp3_extra"] = (
        "Two further exploratory checks answer questions raised by external readers (scripts/exp3_oracle_coupling.py). "
        "{i:Best tested size:} among the sizes run along the criterion’s own hierarchy (one agent, k* − 1, k* and k* + 1), the "
        f"criterion’s size was the best or tied on {cb['single']} of {cb['n_single']} single-agent projects with any passing "
        f"test (mean shortfall {OC['mean_shortfall']['single']:.3f}) but on only {cb['team']} of {cb['n_team']} team projects "
        f"(mean shortfall {OC['mean_shortfall']['team']:.2f}); choosing the best of noisy means favours this oracle. "
        "{i:Design coupling and run-time failure:} across "
        f"{cc['runs']} multi-agent runs, the weight of design dependencies cut between agents was only weakly related to "
        f"integration failure (Spearman ρ = {cc['spearman_rho']:.2f}, p = {cc['p']:.2f}), so coupling in the design is at best "
        "a weak proxy for coordination cost at run time. "
        f"For orientation only, the single agent passed a mean {statistics.mean(g2):.0%} of the reference tests over the "
        f"{len(g2)} projects, while the RealBench authors report a best average test pass rate of about 19% for six LLMs "
        "{cite:li2026realbench}; models, project subsets, normalisation and generation strategies differ, so the figures are "
        "not directly comparable.")
    E4 = json.loads((ROOT / "results/experiment_4/summary.json").read_text())
    Q4x = E4["questions"]; D4 = json.loads((ROOT / "results/experiment_4/diagnosis.json").read_text())["by_team_size"]
    T4 = json.loads((ROOT / "results/experiment_4/token_total.json").read_text())
    SEL4 = json.loads((ROOT / "results/experiment_4/exp4_selected.json").read_text())
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "scripts"))
    import analyse_exp3 as _A
    import yaml as _yaml
    _p4 = _yaml.safe_load((ROOT / "prereg/plan.yaml").read_text())["experiment_4"]
    _pr = _A.load(ROOT / "results/experiment_4")
    _A_tasks = [t for t in _pr if t in _p4["pools"]["A"]]; _B_tasks = [t for t in _pr if t in _p4["pools"]["B"]]
    t2all = _A.compare(_pr, list(_pr), "G7", "G2", _p4["margins"])
    t2A = _A.compare(_pr, _A_tasks, "G7", "G2", _p4["margins"])
    n4, nA4, nB4 = len(_pr), len(_A_tasks), len(_B_tasks)
    nkept4 = sum(len(v) for v in SEL4["kept"].values())
    q41, q42, q43 = Q4x["pooled_Q1_G7c_vs_G7"], Q4x["pooled_Q2_integration_G7_minus_G7c"], Q4x["pooled_Q3_G7c_vs_G2"]
    b1, b2c = Q4x["B_Q1_G7c_vs_G7"], Q4x["B_G2c_vs_G2"]
    big4 = D4["k=7-9"]
    REV["exp4_numbers"] = {"q1": q41["mean_pass_diff"], "t2_diff": t2all["mean_pass_diff"], "t2_ratio": t2all["median_token_ratio"], "n": n4}
    REV["exp4"] = [
        "The failure analysis of Experiment 3 suggests a remedy: if teams fail because separately written modules do not fit "
        "together, a shared interface fixed before the agents start should help. Experiment 4 tests this. It was registered after "
        "the Experiment 3 results and before any of its own calls (release tag prereg-v1.15), and it does not use the projects "
        "of Experiment 3, from which the idea came. The {i:contract} is built from the design without a model call: for every "
        "file, the classes with their method signatures, the functions and the variables it must define, with four rules "
        "(define each listed name only in its home file, import names only from their home file, put imports needed by two "
        "files that use each other inside the function that uses them, and create no other modules). The conditions are the "
        "single agent (G2), the single agent with the contract (G2c), the criterion’s team (G7) and the criterion’s team with "
        "the contract (G7c), each run three times with the model of Experiment 3.",
        f"Pool A holds every RealBench design with 9 ≤ k* ≤ 20 that no earlier experiment used, and pool B the nine Experiment 2 "
        f"tasks, which had been run only with other models and never with a contract. With the eligibility rule of Experiment 3, "
        f"{nkept4} projects were kept ({nA4} and {nB4 + 1}). One task job of pool B stopped when its GitHub runner lost contact, most "
        f"likely because a generated program flooded memory during its tests; the test runner was given memory and output limits "
        f"and that task alone was run again, so {n4} projects ({nA4} and {nB4}) enter the analysis. The registered questions "
        "are whether the contract makes the team pass more tests (Q1), whether it reduces integration failures (Q2) and whether "
        "the contract team passes more tests than one agent (Q3), with Holm correction across the three.",
        f"{{i:Results:}} none of the three was supported (Table @@T:exp4@@). With the contract, the team won {q41['wins']} projects "
        f"and lost {q41['losses']} (mean difference {iv(q41)}), integration failures did not fall (mean change "
        f"{q42['mean']:+.2f}), and the contract team did not beat one agent ({iv(q43)}) while using a median "
        f"{q43['median_token_ratio']:.1f} times its tokens. On the smaller designs of pool B the contract lowered pass rates both "
        f"for teams ({iv(b1)}) and for the single agent ({iv(b2c)}), so its extra rules appear to cost more than they save. "
        f"Without the contract, the criterion’s team again tied one agent over the {n4} projects (mean difference {iv(t2all)}) at a "
        f"median {t2all['median_token_ratio']:.1f} times the tokens, and on the large fresh designs of pool A at "
        f"{t2A['median_token_ratio']:.1f} times the tokens ({iv(t2A)}; descriptive, not a registered test). Large teams failed less "
        f"often than in Experiment 3: {big4['zero_pass_share']:.0%} of runs with seven or more agents passed no test, "
        f"{big4['integration_share']:.0%} by integration. In total {T4['provider_calls']} calls sent "
        f"{T4['input_tokens'] / 1e6:.1f} million input and {T4['output_tokens'] / 1e6:.1f} million output tokens.",
    ]
    REV["exp4_rows"] = []
    for key, lab in (("pooled_Q1_G7c_vs_G7", "Q1: G7c − G7"), ("pooled_Q3_G7c_vs_G2", "Q3: G7c − G2"),
                     ("pooled_G7c_vs_G2c", "G7c − G2c"), ("pooled_G2c_vs_G2", "G2c − G2")):
        q = Q4x[key]
        REV["exp4_rows"].append(["All", lab, str(q["projects"]), f"{q['wins']}/{q['losses']}", iv(q), tr(q),
                                 f"{E4['holm'][key]:.2f}" if key in E4["holm"] else "–"])
        if key == "pooled_Q1_G7c_vs_G7":
            REV["exp4_rows"].append(["All", "Q2: integration, G7 − G7c", str(q42["projects"]), f"{q42['wins']}/{q42['losses']}",
                                     f"{q42['mean']:+.3f} [{q42['ci90'][0]:.3f}, {q42['ci90'][1]:.3f}]".replace("-", "−"), "–",
                                     f"{E4['holm']['pooled_Q2_integration_G7_minus_G7c']:.2f}"])
    for key, lab in (("A_Q1_G7c_vs_G7", "Q1: G7c − G7"), ("B_Q1_G7c_vs_G7", "Q1: G7c − G7")):
        q = Q4x[key]
        REV["exp4_rows"].append(["A" if key[0] == "A" else "B", lab, str(q["projects"]), f"{q['wins']}/{q['losses']}", iv(q), tr(q), "–"])
    REV["exp4_rows"].append(["All", "G7 − G2 (no contract)", str(t2all["projects"]), f"{t2all['wins']}/{t2all['losses']}", iv(t2all), tr(t2all), "–"])
    REV["exp4_discussion"] = (
        "Experiment 4 removes the most direct explanation for the failure of teams. A shared interface written before the agents "
        "start did not make teams better, did not reduce integration failures and, on small designs, made both teams and single "
        "agents worse. Coordination therefore fails for reasons that a static list of names and signatures does not reach, such "
        "as differing assumptions about behaviour, data formats and control flow. Across both registered studies, a team "
        "recommended by the design graph never beat one agent on average and always cost more, which strengthens the practical "
        "message: use the rule to detect when one agent is enough, and do not expect a design-based split alone to make a "
        "team better.")
    REV["exp3_discussion"] = (
        "The registered study gives one confirmed positive result and one clear negative one. The criterion is useful as a "
        "{i:no-split detector}: when it says one agent is enough, one agent is more correct than the best two-agent split and "
        "cheaper. When it recommends a team, the team is not better than one "
        "agent, and the largest teams fail by integration. The rule therefore answers {i:whether} to split better than "
        "{i:how much} to split. Because a penalty on head count barely moves k* on these designs, the failure analysis points to "
        "two other directions: sizing that models the cost of agreeing on interfaces, and shared interface contracts written "
        "before the agents start, so that separately written modules fit together. Section IX tests the second on fresh projects.")
    REV["discussion"] = (
        "Three results hold within the limits above. First, against random teams of the same sizes, the criterion’s teams used "
        "fewer tokens on every project with both models, but Section VII-E shows that part of this is structural, because "
        "duty-level random teams split classes; against the class-atomic control in Section VIII the saving disappears (median ratio 1.00). Second, compared with a "
        "single agent, every team cost more tokens and none passed more tests, so on these small projects splitting did not pay. "
        "Third, very large teams can fail badly. With the first model, one agent per class passed nothing on 7 of 9 projects, but "
        "this did not recur with the second model, and team size is confounded with project size. Correctness differences could not be "
        "established in either direction: with 4 non-tied projects even 4 wins of 4 would give p = 0.0625, the intervals are wide, "
        f"and {len(dd['projects_zero_in_all_conditions'])} of 9 and {len(dn['projects_zero_in_all_conditions'])} of 8 projects "
        "scored zero in every condition.")
    REV["conclusion"] = (
        "Before coordinating LLM agents, one must decide whether to split the work and into how many parts. This article gave a "
        "deterministic, design-conditioned rule for that decision, with exact conventions, a closed-form random baseline and "
        "measured cost, and studied it on 22 DevBench and 61 RealBench designs and in five pre-registered agent experiments with "
        "four models. On these benchmarks the rule groups whole classes and is close to a class-level hierarchy. In the registered "
        f"confirmatory study on {nS + nT} fresh projects, its single-agent recommendations were confirmed: one agent beat the best "
        f"two-agent split on {q4['wins']} of {nS} projects, lost on {q4['losses']}, and used {100 * (1 - q4['median_token_ratio']):.0f}% "
        "fewer tokens. Its team recommendations were not: teams did not beat one agent, and teams of seven to nine agents mostly "
        "failed because their modules did not fit together. A further registered experiment on {n4} projects showed that a shared "
        f"interface contract does not repair this, and teams again tied one agent at {t2all['median_token_ratio']:.1f} times the "
        "tokens. The practical message is that a cheap structural check can tell when one coding agent is enough, while making a "
        "team better than one agent needs more than a design-based split and an interface list. Future work will test sizing that "
        "models coordination cost, integration repair between agents, designs written from requirements and further models.")
    REV["abstract"] = (
        "Multi-agent systems built on large language models (LLMs) increasingly write software, yet whether to use one agent or "
        "several, and how many, is usually decided by hand or by costly search. We study a cheap alternative: ObjectGraph-Agent, a "
        "deterministic rule that sizes a coding-agent team from a supplied Unified Modeling Language (UML) class diagram before any "
        "code is generated. It builds a weighted graph of the design’s duties and cuts an average-linkage hierarchy at the size that "
        "maximizes modularization quality, which may be a single agent. On 22 DevBench and 61 RealBench designs the rule ran in "
        "under a second, never split a class and chose one agent for "
        f"{ALT['DevBench']['g7_single']} and {ALT['RealBench']['g7_single']} designs. In a confirmatory study on {nS + nT} fresh "
        "RealBench projects, registered before any model call and run three times per condition, its single-agent recommendations "
        f"held: one agent passed more tests than the best two-agent split on {q4['wins']} of {nS} projects and fewer on "
        f"{q4['losses']} (mean +{q4['mean_pass_diff']:.2f}; Holm-adjusted p = {H['Q4_G2_vs_Hp']:.3f}) with "
        f"{100 * (1 - q4['median_token_ratio']):.0f}% fewer tokens. Its team recommendations did not: on {nT} team projects, teams "
        f"passed fewer tests than one agent (mean −{abs(q2t['mean_pass_diff']):.2f}) at {q2t['median_token_ratio']:.1f} times the "
        f"tokens, and {bt['k=7-9']['zero_pass_share']:.0%} of runs with seven to nine agents passed no test, mostly because "
        "separately written modules did not fit together; a second registered study found that interface contracts do not repair this. The "
        "rule is a useful no-split detector, not a team designer.")
    REV["abstract"] = REV["abstract"].replace("(mean -", "(mean −")
    REV["exp4"] = [t.replace("change -", "change −") for t in REV["exp4"]]
    (ROOT / "paper/generated/revision.json").write_text(json.dumps(REV, indent=1, ensure_ascii=False))
    print("abstract words:", len(REV["abstract"].split()))


if __name__ == "__main__":
    main()
