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
        f"tests ({nm['G4']['wins']} wins, {nm['G4']['losses']} losses, mean pass rate {f2(dn['mean_pass']['G7'])} against "
        f"{f2(dn['mean_pass']['G4'])}). With this model, one agent per class did not collapse (mean {f2(dn['mean_pass']['GC'])}, "
        f"the same as a single agent). Replies reached the 8,000-token output cap in {sum(capn.values())} of {dn['runs']} runs.")
    REV["exp2b_rows"] = rows2b
    REV["rean1"] = (
        "All cached runs of Experiments 2 and 2b were reanalyzed without new model calls (scripts/reanalyse_cached.py): a ledger "
        "of every run with tokens, cap hits, files written, and test counts; project-level paired effects with bootstrap intervals; "
        "a failure class for every run that passed no test; and the number of classes each team splits (Table @@T:paired@@). "
        f"Against random teams of the same sizes, the mean pass-rate difference was {pm(ds['G4']['mean_diff_pass'])} "
        f"(95% interval {ci(ds['G4']['mean_diff_pass_ci95'])}) with the first model and {pm(nm['G4']['mean_diff_pass'])} "
        f"({ci(nm['G4']['mean_diff_pass_ci95'])}) with the second. Neither interval excludes a loss of 0.03 to 0.13, so the data "
        "do not show equal correctness either. The token ratios are medians of within-project ratios; the ratio of medians is "
        f"{ds['G4']['ratio_of_medians']:.2f} and {nm['G4']['ratio_of_medians']:.2f}. Against a single agent, the criterion’s teams "
        f"cost {ds['G2']['median_of_ratios']:.1f} and {nm['G2']['median_of_ratios']:.1f} times as many tokens and were never cheaper.")
    REV["paired_rows"] = paired_rows
    REV["rean2"] = (
        f"{'Random teams split classes'}: a random team assigns duties at random, so it split at least one class in every project "
        f"({g4f_ds['projects_with_split_class']} of {g4f_ds['projects']} and {g4f_nm['projects_with_split_class']} of "
        f"{g4f_nm['projects']}; {g4f_ds['classes_split_total']} of {g4f_ds['classes_total']} classes with the first model), "
        "whereas the criterion, one agent per class, and Infomap never did. A split class makes two agents receive and rewrite "
        "the same class, which costs tokens whatever the model does. A zero-call replay separates the two effects. When every "
        "agent returns its share of the reference code (so output is fixed), the criterion’s teams still cost a median "
        f"{rep_med:.2f} of the random teams’ tokens on the six replayable tasks, against {mod_med:.2f} with the model. On the two "
        f"largest designs nearly all the saving is structural (alibaba-dms-mcp {big['alibaba-dms-mcp']['replay_G7_over_G4']} "
        f"replayed against {big['alibaba-dms-mcp']['model_G7_over_G4']} with the model, and torchcolor "
        f"{big['torchcolor']['replay_G7_over_G4']} against {big['torchcolor']['model_G7_over_G4']}); on the small designs the model "
        f"wrote less output for the criterion’s teams (median output ratio {out_med:.2f}). The confirmatory study therefore "
        "uses a class-atomic random control (Section VIII). Fig. @@F:pareto@@ plots pass rate against tokens.")
    REV["pareto_caption"] = ("Pass rate against tokens per run for every RealBench project and condition (project means), "
                             "with DeepSeek V4.1 Flash (left) and Nemotron 3 Ultra (right). Points at zero are failed projects.")
    REV["rean3"] = (
        f"With the first model, {ds_missing} of the {ds_zero} runs that passed no test failed on a missing module or name, "
        f"{ds_cap} were cut off at the output cap with files missing, and the rest failed on circular imports, interface "
        "mismatches, or unclear causes (results/reanalysis/failures.csv). Missing names usually come from tests that call helpers "
        "absent from the design, which no partition can fix. The cap was hit by "
        f"{capd['G2']} of 27 single-agent runs and {capd['G7']} of 27 criterion-team runs with the first model, and by "
        f"{capn['G2']} of 8 and {capn['G7']} of 8 with the second, so a per-call cap also limits a single agent that must write "
        f"the whole project in one reply. In every condition, {len(dd['projects_zero_in_all_conditions'])} of 9 and "
        f"{len(dn['projects_zero_in_all_conditions'])} of 8 projects scored zero; they are kept in every analysis.")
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
    SY = json.loads((ROOT / "results/synthesis/summary.json").read_text())
    LOO = SY["loo_exp3_G2_minus_Hp"]
    REV["exp3"] = [
        "Experiments 2 and 2b compare grouping at a fixed size, use only projects on which the criterion splits, and use a random "
        "control that splits classes. A confirmatory study was therefore registered before any of its model calls. Its first run "
        "(plan v1.13) kept only 5 of 34 candidates, because most could not be tested in one shared environment; it is reported "
        "in the repository as underpowered. Amendment v1.14 was registered before any further call (release tag prereg-v1.14): "
        "each project is tested in its own environment built from its declared requirements, every condition runs three times, and "
        "the model is gpt-6-luna on Azure OpenAI with reasoning effort low and 16,000 completion tokens per call. Questions, margins, "
        "rules, and the analysis script were unchanged.",
        "{bi:Projects:} all RealBench projects not used before, split into a single-agent stratum (k* = 1) and a team stratum "
        "(2 ≤ k* ≤ 8, at most 120 duties), are ordered by a seeded shuffle with difficulty levels interleaved; in that order, a "
        "project is kept if its reference code passes at least one of its own tests and empty code passes none, up to "
        f"{plan['eval_per_stratum']} per stratum. Of 34 candidates, {nS} single-agent and {nT} team projects were kept, {nexc} were "
        f"excluded (no tests shipped, or the reference passed no test in its own environment), and {nnc} were not checked because "
        "the single-agent stratum was full; the team stratum was exhausted. Two earlier projects served only as a development gate "
        "for the output cap and are not pooled.",
        "{bi:Conditions:} in the team stratum, the single agent (G2), the criterion’s team (G7), class-atomic random teams with the "
        "same number of agents and classes per agent (G4a), duty-level random teams as before (G4), the criterion’s own hierarchy at "
        "k* − 1 (Hm) and k* + 1 (Hp), and a one-call LLM architect (G8). In the single-agent stratum, one agent is compared with the two-agent cut "
        "of the criterion’s own hierarchy (Hp), class-atomic random two-agent teams, one agent per class (GC), and the LLM architect. Every condition runs three times "
        "(random ones with three different teams), averaged within project; the deployment did not accept a temperature, so its "
        "default sampling was used.",
        "{bi:Decision rules:} grouping is judged efficient if the median token ratio of the criterion’s team to class-atomic random teams is at most "
        f"{1 - m['meaningful_saving']:.2f} with a 95% upper bound below 1 and the 90% interval of the pass-rate difference lies above "
        f"−{m['delta_pass']:.2f}; splitting is judged useful only if the criterion’s team passes more tests than one agent with a 90% interval above zero; in "
        "the single-agent stratum, one agent is judged non-inferior to each split if the 90% interval lies above −0.10. Intervals are "
        "project bootstraps; exact one-sided sign-flip tests are secondary, with Holm correction across the four registered "
        "superiority tests, and p > 0.05 is never read as parity (scripts/analyse_exp3.py, written before any call).",
        "{bi:Results:} Table @@T:exp3@@ and Fig. @@F:exp3fig@@ give every registered comparison. "
        f"{{i:Not splitting when k* = 1 is confirmed.}} On the {nS} single-agent projects, one agent passed more tests than the "
        f"two-agent cut of the same hierarchy on {q4['wins']} projects and fewer on {q4['losses']} (mean difference {iv(q4)}; Holm-adjusted p = "
        f"{H['Q4_G2_vs_Hp']:.3f}) with a median {100 * (1 - q4['median_token_ratio']):.0f}% fewer tokens, and it was non-inferior "
        "to class-atomic random splits and to one agent per class. "
        f"{['No', 'One', 'Two', 'Three', 'Four', 'Five'][nF]} of these projects scored zero in every condition and are kept, as "
        f"registered; without them, as the floor rule also requires, the result is unchanged ({q4f['wins']} wins, "
        f"{q4f['losses']} loss, mean difference {iv(q4f)}, supplementary script, see prereg/deviations.md), and it holds when any "
        f"single project is left out (smallest lower bound {LOO['min_lower_bound']:.3f}, largest one-sided p "
        f"{LOO['max_p_one_sided']:.3f}, exploratory). "
        f"{{i:Splitting when k* > 1 did not pay.}} On the {nT} team projects, the criterion’s team passed fewer tests than one agent "
        f"(mean difference {iv(q2t)}) at a median {q2t['median_token_ratio']:.1f} times its tokens, so the registered condition for "
        "useful splitting was not met. "
        f"{{i:Against always one agent:}} the registered comparison of the criterion’s policy with always using one agent was "
        f"not supported either. The two policies differ only on the {nT} team projects, where one agent was at least as good, so "
        f"the criterion’s policy passed slightly fewer tests overall (mean difference {iv(q2all)}; Holm-adjusted p = "
        f"{H['Q2_all_P_vs_G2']:.2f}) at the same median cost. "
        f"{{i:Grouping:}} against class-atomic random teams of the same sizes, the criterion’s team won {q1a['wins']} projects and lost "
        f"{q1a['losses']} (mean difference {iv(q1a)}; Holm-adjusted p = {H['Q1_G7_vs_G4a']:.2f}), but used the same tokens "
        f"(median ratio {q1a['median_token_ratio']:.2f}), so the registered efficiency condition was not met; of the three ties, "
        "two are projects on which the criterion’s team is one agent per class and so coincides with every class-atomic draw, "
        "and the third is the largest design, on which both passed no test. "
        f"{{i:Against the architect:}} over all {nS + nT} projects the criterion’s policy used a median "
        f"{100 * (1 - q2g8['median_token_ratio']):.0f}% fewer tokens than the LLM architect but was not shown non-inferior in correctness (mean "
        f"difference {iv(q2g8)}). Adjacent sizes (Hm, Hp) gave no consistent direction; the intervals are wide. In total "
        f"{TT['provider_calls']} calls sent {TT['input_tokens'] / 1e6:.1f} million input and {TT['output_tokens'] / 1e6:.1f} "
        "million output tokens.",
    ]
    REV["exp3_rows"] = [
        ["Single", "G2 − Hp (hierarchy’s 2-agent cut)", f"{q4['projects']}", f"{q4['wins']}/{q4['losses']}", iv(q4), tr(q4), f"{H['Q4_G2_vs_Hp']:.3f}"],
        ["Single", "G2 − G4a (class-atomic random)", f"{Q['Q4_G2_vs_G4a']['projects']}", f"{Q['Q4_G2_vs_G4a']['wins']}/{Q['Q4_G2_vs_G4a']['losses']}", iv(Q["Q4_G2_vs_G4a"]), tr(Q["Q4_G2_vs_G4a"]), "–"],
        ["Single", "G2 − GC (one per class)", f"{Q['Q4_G2_vs_GC']['projects']}", f"{Q['Q4_G2_vs_GC']['wins']}/{Q['Q4_G2_vs_GC']['losses']}", iv(Q["Q4_G2_vs_GC"]), tr(Q["Q4_G2_vs_GC"]), "–"],
        ["Team", "G7 − G4a (class-atomic random)", f"{q1a['projects']}", f"{q1a['wins']}/{q1a['losses']}", iv(q1a), tr(q1a), f"{H['Q1_G7_vs_G4a']:.2f}"],
        ["Team", "G7 − G4 (duty-level random)", f"{q1['projects']}", f"{q1['wins']}/{q1['losses']}", iv(q1), tr(q1), "–"],
        ["Team", "G7 − G2 (one agent)", f"{q2t['projects']}", f"{q2t['wins']}/{q2t['losses']}", iv(q2t), tr(q2t), "–"],
        ["Team", "G7 − G8 (LLM architect)", f"{q8t['projects']}", f"{q8t['wins']}/{q8t['losses']}", iv(q8t), tr(q8t), "–"],
        ["All", "Policy − G2 (always one agent)", f"{q2all['projects']}", f"{q2all['wins']}/{q2all['losses']}", iv(q2all), tr(q2all), f"{H['Q2_all_P_vs_G2']:.2f}"],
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
        f"{bt['k=4-6']['zero_pass_share']:.0%} with four to six, and {bt['k=7-9']['zero_pass_share']:.0%} with seven to nine "
        f"({bt['k=7-9']['runs']} runs). The rise is mostly integration failure, in which separately written modules do not fit "
        "together (a name imported but never defined, a circular import, mixed import styles), so no test can be collected: "
        f" {bt['k=1']['integration_share']:.0%}, {bt['k=2-3']['integration_share']:.0%}, "
        f"{bt['k=4-6']['integration_share']:.0%}, and {bt['k=7-9']['integration_share']:.0%} of runs in the same bands. Team size "
        "is confounded with project size across projects, so the two largest designs were examined separately. There, large teams "
        f"were all-or-nothing. Of {BIG['runs']} runs with seven to nine agents, whether formed by the criterion, at random, or class "
        f"by class, {BIG['zero']} passed no test, while the {BIG['runs'] - BIG['zero']} whose modules fitted together passed "
        f"{BIG['lo']:.0%}–{BIG['hi']:.0%} of the reference tests; the architect’s teams of three to six agents passed 74–86% and "
        "one agent 29% and 64%. This pattern suggests that the failures reflect coordination between agents rather than the "
        "model’s ability to write each module, although the analysis is observational and does not establish a cause. The design "
        "graph measures coupling in the design, not the cost of agreeing on interfaces, which grows with every additional owner. The same "
        f"all-or-nothing pattern explains the run-to-run variation. In {RV['conditions_with_zero_and_nonzero_runs']} of "
        f"{RV['conditions_with_repeats']} conditions with distinct repeated runs, one run passed no test and another passed some. "
        f"The optional per-agent penalty would "
        "not have avoided these teams. In the λ curves computed before Experiment 3 (Section V), k* stays at 8 for both large "
        f"designs up to λ = 0.3, and for ducopy up to λ = 1. A penalty on head count is therefore not a substitute for a model of "
        "interface coordination between agents.")
    OC = json.loads((ROOT / "results/experiment_3/oracle_coupling.json").read_text())
    cb, cc = OC["criterion_size_is_best_tested"], OC["coupling_vs_integration"]
    g2 = [statistics.mean(r["pass_rate"] for r in json.loads(f.read_text())["rows"] if r["condition"] == "G2")
          for f in sorted((ROOT / "results/experiment_3").glob("level*.json"))]
    REV["exp3_extra"] = (
        "Two further exploratory checks address two natural questions (scripts/exp3_oracle_coupling.py). "
        "{i:Best tested size:} among the sizes run along the criterion’s own hierarchy (one agent, k* − 1, k*, and k* + 1), the "
        f"criterion’s size was the best or tied on {cb['single']} of {cb['n_single']} single-agent projects with any passing "
        f"test (mean shortfall {OC['mean_shortfall']['single']:.3f}) but on only {cb['team']} of {cb['n_team']} team projects "
        f"(mean shortfall {OC['mean_shortfall']['team']:.2f}); choosing the best of noisy means favors this oracle. "
        "{i:Design coupling and run-time failure:} across "
        f"{cc['runs']} multi-agent runs, the weight of design dependencies cut between agents was only weakly related to "
        f"integration failure (Spearman ρ = {cc['spearman_rho']:.2f}, p = {cc['p']:.2f}), so coupling in the design is at best "
        "a weak proxy for coordination cost at run time. "
        "Section XI-A places these pass rates next to those published by the RealBench authors.")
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
    MP = {c: statistics.mean(_pr[t][c]["pass"] for t in _pr) for c in ("G2", "G2c", "G7", "G7c")}
    REV["exp4_numbers"] = {"q1": q41["mean_pass_diff"], "t2_diff": t2all["mean_pass_diff"], "t2_ratio": t2all["median_token_ratio"], "n": n4}
    REV["exp4"] = [
        "The failure analysis of Experiment 3 suggests a remedy. If teams fail because separately written modules do not fit "
        "together, a shared interface fixed before the agents start should help. Experiment 4 tests this. It was registered after "
        "the Experiment 3 results and before any of its own calls (release tag prereg-v1.15), and it does not use the projects "
        "of Experiment 3, from which the idea came. The {i:contract} is built from the design without a model call: for every "
        "file, the classes with their method signatures, the functions, and the variables it must define, with four rules "
        "(define each listed name only in its home file, import names only from their home file, put imports needed by two "
        "files that use each other inside the function that uses them, and create no other modules). The conditions are the "
        "single agent (G2), the single agent with the contract (G2c), the criterion’s team (G7), and the criterion’s team with "
        "the contract (G7c), each run three times with the same model.",
        f"Pool A holds every RealBench design with 9 ≤ k* ≤ 20 that no earlier experiment used, and pool B the nine Experiment 2 "
        f"tasks, which had been run before with other models (two of them, crules and crx-analyzer, also with one agent and the criterion’s team in the "
        f"development gate of Experiment 3) but never with a contract. With the eligibility rule of Experiment 3, "
        f"{nkept4} of {nkept4 + len(SEL4['excluded'])} projects were kept ({nA4} and {nB4}); the others’ reference code passed no "
        f"test in its own environment. One task job of pool B stopped when its GitHub runner lost contact, most "
        f"likely because a generated program flooded memory during its tests; the test runner was given memory and output limits "
        f"and that task alone was run again, so all {n4} projects enter the analysis. The registered questions "
        "are whether the contract makes the team pass more tests (Q1), whether it reduces integration failures (Q2), and whether "
        "the contract team passes more tests than one agent (Q3), all three with Holm correction.",
        f"{{i:Results:}} none of the three was supported (Table @@T:exp4@@). With the contract, the team won {q41['wins']} projects "
        f"and lost {q41['losses']} (mean difference {iv(q41)}), integration failures did not fall (the share of runs that failed "
        f"at integration was {-q42['mean']:.2f} higher with the contract, 90% interval "
        + f"{-q42['ci90'][1]:.2f} to {-q42['ci90'][0]:.2f}".replace("-", "−") + f"), and the contract team did not beat one agent ({iv(q43)}) while using a median "
        f"{q43['median_token_ratio']:.1f} times its tokens. On the smaller designs of pool B the contract lowered pass rates both "
        f"for teams ({iv(b1)}) and for the single agent ({iv(b2c)}), so its extra rules appear to cost more than they save. "
        f"Mean pass rates were {MP['G2']:.2f} for one agent, {MP['G2c']:.2f} for one agent with the contract, {MP['G7']:.2f} for the "
        f"team and {MP['G7c']:.2f} for the team with the contract. "
        f"Without the contract, the criterion’s team again did not differ significantly from one agent over the {n4} projects (mean difference {iv(t2all)}, "
        f"inside the margin of ±0.10) at a "
        f"median {t2all['median_token_ratio']:.1f} times the tokens, and on the large fresh designs of pool A at "
        f"{t2A['median_token_ratio']:.1f} times the tokens ({iv(t2A)}, descriptive, not a registered test). Large teams failed less "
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
    T5 = {r["experiment"]: r for r in SY["team_minus_one_agent"]}
    PO = SY["policy_vs_always_one_agent"]["all_gpt6luna_projects"]
    SZ, SO, MD = SY["size_and_team_effect"], SY["single_agent_output"], SY["minimum_detectable_effect_80"]

    def mn(x, d, sign=False):
        return (f"{x:+.{d}f}" if sign else f"{x:.{d}f}").replace("-", "−")

    def ivs(r):
        return f"{r['mean']:+.2f} [{r['ci90'][0]:.2f}, {r['ci90'][1]:.2f}]".replace("-", "−")
    e2, e2b, e3t, e4t, pl = (T5["Experiment 2"], T5["Experiment 2b"], T5["Experiment 3 (team stratum)"], T5["Experiment 4"],
                             T5["Experiments 3 and 4 pooled"])
    REV["synthesis"] = (
        "This analysis was not registered and uses only saved results (scripts/synthesis_analyses.py). Fig. @@F:synth@@ collects "
        "the difference between the criterion’s team and one agent from every experiment that ran both. No estimate is above "
        f"zero beyond chance. With DeepSeek V4.1 Flash the team passed {ivs(e2)} at {e2['median_token_ratio']:.1f} times the "
        f"tokens, with Nemotron 3 Ultra {ivs(e2b)} at {e2b['median_token_ratio']:.1f} times, and with gpt-6-luna {ivs(e3t)} on "
        f"the {e3t['projects']} team projects of Experiment 3 and {ivs(e4t)} on the {e4t['projects']} projects of Experiment 4. "
        f"Pooling the {pl['projects']} distinct projects run with gpt-6-luna gives {mn(pl['mean'], 3, True)} (90% interval "
        f"{mn(pl['ci90'][0], 3)} to {mn(pl['ci90'][1], 3)}) at a median {pl['median_token_ratio']:.1f} times the tokens, so the 90% "
        "interval lies within ±0.10 (a descriptive check, not a registered equivalence test) and the team is never cheaper. Over all "
        f"{SZ['projects_all']} gpt-6-luna projects, following the rule instead of always using one agent changed the pass rate by "
        f"{ivs(PO)} at a median {PO['median_token_ratio']:.1f} times the tokens. Design size did not modulate the effect. Across "
        f"the {SZ['projects']} team projects ({SZ['duties_range'][0]} to {SZ['duties_range'][1]} duties) the team’s difference "
        f"from one agent was unrelated to the number of duties (Spearman ρ = {SZ['spearman_duties_vs_G7_minus_G2'][0]:.2f}, "
        f"p = {SZ['spearman_duties_vs_G7_minus_G2'][1]:.2f}), and so was the single agent’s pass rate over all "
        f"{SZ['projects_all']} projects (ρ = {mn(SZ['spearman_duties_vs_G2_pass_all35'][0], 2)}). The single agent never ran out of "
        f"output budget: none of its {SO['runs']} runs was stopped by the token budget, its longest reply used "
        f"{SO['max_output_tokens_one_call']:,} of {SO['completion_limit']:,} completion tokens, and "
        f"{SO['runs_with_expected_files_missing']} runs left an expected file unwritten. Within this range, one agent had "
        "capacity to spare, and the regime in which a team becomes necessary because the code no longer fits one agent’s "
        "output was not reached.").replace(" −0.0", " −0.0").replace("(Spearman ρ = 0.10", "(Spearman ρ = 0.10")
    RL = json.loads((ROOT / "results/synthesis/realbench_levels.json").read_text())
    RB_BEST = {"1": 43.1, "2": 11.2, "3": 21.0, "4": 14.3}      # [39], Table 5, holistic generation, best of six LLMs
    RB_MEAN = {"1": 25.5, "2": 7.3, "3": 16.4, "4": 5.8}       # [39], Table 5, holistic generation, mean of six LLMs
    REV["rbcmp_rows"] = [[f"Level {L}", str(v["projects"]), f"{v['one_agent']:.1f}", f"{v['policy']:.1f}", f"{RB_BEST[L]:.1f}",
                          f"{RB_MEAN[L]:.1f}"] for L, v in RL["per_level"].items()]
    REV["rbcmp"] = (
        "{i:Where the results sit on a public benchmark:} Table @@T:rbcmp@@ places the test pass rates of this study next to "
        "those published by the RealBench authors for six LLMs {cite:li2026realbench}. Over the 35 gpt-6-luna projects, one "
        f"agent passed {RL['all']['one_agent']:.1f}% of the tests on average and the rule’s policy {RL['all']['policy']:.1f}%. "
        "The single agent was above the mean of the published systems on every level, and below their best model only on "
        "levels 1 and 4 (level 4 has two projects). The "
        "single agent here is therefore not unusually weak, so the lack of a team benefit is unlikely to come from a weak "
        "baseline. No superiority over the published systems is claimed, because the figures are not directly comparable: the models "
        "differ, this study used only the projects whose reference code passed its tests here, and its pass rate divides by "
        "the tests the reference code passes rather than by all tests.")
    DB = json.loads((ROOT / "results/synthesis/detector_baselines.json").read_text())
    BM, CL, DP = DB["B_matched_one_vs_two"], DB["C_no_split_label"], DB["D_policy_value"]
    def ci90s(v, d=2):
        z = [0.0 if abs(x) < 0.5 * 10 ** -d else x for x in v]
        return f"[{mn(z[0], d)}, {mn(z[1], d)}]"
    nice = {"always one agent": "Always one agent", "graph rule (k* = 1)": "Graph rule (k* = 1)",
            "graph rule (k* = 1 -> one agent)": "Graph rule (k* = 1)", "files <= t (LOO)": "Files ≤ t",
            "classes <= t (LOO)": "Classes ≤ t", "module_functions <= t (LOO)": "Module functions ≤ t",
            "duties <= t (LOO)": "Duties ≤ t", "edges <= t (LOO)": "Dependency edges ≤ t",
            "components <= t (LOO)": "Components ≤ t"}
    rows = []
    for (cn, cv), (pn, pv) in zip(CL["rules"].items(), DP["policies"].items()):
        rows.append([nice[cn], f"{cv['says_one_agent']}/{CL['projects']}", f"{cv['accuracy']:.2f} {ci90s(cv['accuracy_ci90'])}",
                     f"{pv['chose_one_agent']}/{DP['projects']}",
                     "0 (reference)" if cn == "always one agent" else f"{mn(pv['minus_always_one'], 3)} {ci90s(pv['minus_always_one_ci90'], 3)}"])
    REV["detector_rows"] = rows
    sg, tm, ct = BM["single (k* = 1)"], BM["team, k* = 2"], BM["contrast_single_minus_team"]
    acc = CL["rules"]
    REV["detector"] = (
        "{i:Does the rule add anything over simple size rules?} A natural question is whether the rule "
        "separates projects that need a team from projects that do not, beyond what design size or the default of one agent "
        "already gives. This check was not registered and uses only saved results (scripts/detector_baselines.py, with one row per "
        "project in results/synthesis/project_table.csv). It compares one agent with the same comparator, the two-agent cut "
        "of the criterion’s hierarchy, in both strata of Experiment 3: Hp in the single-agent stratum and the criterion’s own "
        f"team for the {tm['projects']} team projects with k* = 2. The other {len(BM['missing_k2'])} team projects (k* = 6, 8, "
        "and 8) have no two-agent run and are not substituted. One agent passed more tests than the two-agent cut by "
        f"{mn(sg['mean_G2_minus_k2'], 2)} {ci90s(sg['ci90'])} where k* = 1 and by {mn(tm['mean_G2_minus_k2'], 2)} {ci90s(tm['ci90'])} "
        f"where k* = 2, a contrast of {mn(ct['value'], 2)} {ci90s(ct['ci90'])}, and it used fewer tokens in all "
        f"{BM['all matched']['projects']} projects. With the registered margin of 0.10 as the label (one agent is enough "
        f"when it is at most 0.10 below the split), one agent was enough in {CL['label_one_enough']} of {CL['projects']} "
        "projects. Table @@T:detector@@ compares rules that predict this label, each size threshold chosen by "
        "leave-one-project-out so that no project is scored by a threshold fitted to it. Always using one agent was right in "
        f"{acc['always one agent']['accuracy']:.2f} of the projects and the graph rule in "
        f"{acc['graph rule (k* = 1)']['accuracy']:.2f}; with a single project that needed a split, no rule can be shown to "
        "beat the default, and a file-count threshold that happened to isolate it is not evidence of a usable predictor. As "
        "a policy over all 35 gpt-6-luna projects, no rule differed from always using one agent by more than about 0.03 in "
        "either direction, and the graph rule was the furthest below it. Within these designs, the graph criterion therefore has no "
        "demonstrated predictive value beyond always using one agent or a simple size rule.")
    REV["synth_caption"] = (
        "Criterion team (G7) minus one agent (G2) in every experiment that ran both: mean difference in the share of reference "
        "tests passed with 90% project-bootstrap interval, model, and number of projects. The diamond pools the 21 distinct "
        "gpt-6-luna projects. Dashed lines mark the pre-registered margin of ±0.10, and the right column gives the median "
        "token ratio of the team to one agent. Exploratory.")
    REV["exp3_discussion"] = (
        "{i:RQ2, when to split.} Partly supported. By the registered margin of 0.10, one agent was enough in 16 of the 17 projects with "
        "a two-agent comparison (Table @@T:detector@@). When the rule says one agent, the registered test with gpt-6-luna confirms "
        "it, and the result holds when any single project is left out. But no team that the rule recommended reliably passed more "
        "tests than one agent either, so the registered comparison of the rule’s policy with always using one agent was not supported "
        "(Section VIII-B), design size did not modulate the effect, and neither the rule nor simple size rules predicted where "
        "a split pays better than the default of one agent (Section XI-A, Table @@T:detector@@). The class diagram therefore did not "
        "separate projects that need a team from projects that do not, and within the designs studied only one of the 17 "
        "projects needed a split by that margin. This "
        "agrees with peer-reviewed reports that generated multi-agent systems often trail a single agent at higher cost "
        "{cite:jwalapuram2026illusion} and that many efficiency gains appear where a single agent already does well "
        "{cite:zhang2026rethinking}, and it extends them to design-based splitting of coding work with registered tests.")
    REV["rq2_discussion"] = (
        "{i:RQ3, team value.} Not supported against one agent. The criterion’s teams used fewer tokens than duty-level random "
        "teams, but part of this saving is structural, and it disappears against class-atomic random teams. With none of the "
        "four models did the recommended teams pass reliably more tests than one agent, and every team cost more. The rule’s "
        "grouping is principled, since it never splits a class, but in these data its choice of size added nothing to the "
        "default of one agent, and a penalty on head count barely moves k* on these designs.")
    REV["exp4_discussion"] = (
        "{i:RQ4, failure mechanism.} Most observed failures were at integration: separately written modules did not fit together, the kind of "
        "inter-agent misalignment that Cemri et al. {cite:cemri2025why} identify as a major cause of multi-agent failure. A "
        "shared interface contract written before the agents start did not reduce these failures and, on small designs, "
        "lowered pass rates. This suggests that coordination fails for reasons that a static list of names and signatures does "
        "not reach, such as differing assumptions about behavior, data formats, and control flow. In these data, splitting by the "
        "design failed mostly at the interfaces between agents, and neither a better partition nor a shared list of names "
        "repaired it. These are observed associations in one orchestrator without test-driven repair, not an established cause.")
    REV["mde_note"] = (
        f"With 80% power at a one-sided level of 0.05, the team stratum of Experiment 3 could detect only differences of about "
        f"{MD['Exp3: G7 - G2 (team stratum)']['mde']:.2f} or more, Experiment 4 about "
        f"{MD['Exp4 Q1: G7c - G7']['mde']:.2f} for the contract and the pooled 21 projects about "
        f"{MD['Exp3+4 pooled: G7 - G2']['mde']:.2f}, so small benefits of teams cannot be excluded.")
    REV["discussion"] = (
        "Three results hold within the limits above. First, against random teams of the same sizes, the criterion’s teams used "
        "fewer tokens on every project with both models, but Section VII-E shows that part of this is structural, because "
        "duty-level random teams split classes; against the class-atomic control in Section VIII the saving disappears (median ratio 1.00). Second, compared with a "
        "single agent, every team cost more tokens and none passed reliably more tests (Table @@T:paired@@), so on these small "
        "projects splitting did not pay. "
        "Third, very large teams can fail badly. With the first model, one agent per class passed nothing on 7 of 9 projects, but "
        "this did not recur with the second model, and team size is confounded with project size. Correctness differences could not be "
        "established in either direction. With 4 non-tied projects even 4 wins of 4 would give p = 0.0625, the intervals are wide, "
        f"and {len(dd['projects_zero_in_all_conditions'])} of 9 and {len(dn['projects_zero_in_all_conditions'])} of 8 projects "
        "scored zero in every condition.")
    REV["conclusion"] = (
        "Before coordinating LLM coding agents, a developer must decide whether to split the work at all. This article tested "
        "whether a UML class diagram can make that decision. A deterministic rule on the design’s duty graph, which needs no "
        "model call, produced structurally sound teams that cut far less dependency than random teams and never split a class, and it was supported by the registered test when it said one agent. Splitting such designs cost correctness with one model, made no significant difference with a second, and cost tokens with both. "
        "Where it recommended a team, the teams "
        "never reliably beat one agent with any of four "
        "models, so as a policy it was no better than always using one agent. A published role-based system, MetaGPT, did much worse than one agent at far higher cost. A post hoc check found no better prediction of "
        "where splitting pays than simple size rules give, so the rule’s added predictive value remains unestablished, and the coupling that a class diagram records did not capture the cost of coordinating agents. These conclusions are limited to the Python benchmarks, the four models, designs of up to 95 duties, and the single-pass orchestrator studied here, and they do not show that multi-agent coding cannot pay in other settings. For "
        "practitioners, the evidence supports one agent as the default for designs of this size, with a team considered only "
        "when one agent demonstrably runs out of capacity. For researchers, any method that sizes agent teams should be compared "
        "with a single agent and with the policy of always using one, and the released pre-registrations, cached responses, and "
        "failure classifier provide that baseline for future work on coordination-aware sizing, integration repair between "
        "agents, and designs written from requirements.")
    XT = json.loads((ROOT / "paper/generated/extensions.json").read_text())
    N5, has7 = XT["exp5_numbers"], bool(XT.get("exp7"))
    REV["abstract"] = (
        "Coding-agent teams built on large language models (LLMs) are usually sized by hand or by search. This "
        "article tests whether a program’s design can decide whether to split the work among "
        "agents and how. ObjectGraph-Agent reads a Unified Modeling Language (UML) class diagram, builds a graph of the "
        "design’s duties, and cuts it at the size that maximizes modularization quality, possibly one agent, without any "
        "model call. On the DevBench designs it splits, its teams had 52–97% less cross-agent "
        "dependency than random teams of equal sizes and never split a class. In " + ("eight" if has7 else "seven") +
        " pre-registered experiments with four LLMs, where the rule chose one agent, that agent passed more "
        f"tests than a two-agent split on {q4['wins']} of {nS} fresh projects (Holm p = 0.024)"
        + ((", and again with a second model" if XT["exp7_numbers"]["r1"]["replicated_p_lt_0_05"]
            else ", though not significantly with a second model") if has7 else "") + ". "
        f"One agent also passed {100 * N5['g2']:.0f}% of the tests against {100 * N5['mg']:.0f}% for a published "
        f"multi-agent system, MetaGPT, which used {N5['ratio']:.0f} times the tokens. Where the rule chose a team, no "
        "team reliably beat one agent, teams used a median "
        f"{pl['median_token_ratio']:.1f} times the tokens ({pl['projects']} gpt-6-luna projects), and the rule predicted "
        "where splitting pays no better than size rules. Most large-team failures were integration failures that a "
        "shared interface did not prevent. Within this scope (Python, up to 95 duties, a single-pass orchestrator), the "
        "findings support the design graph as a structural tool and a signal for when not to split, and one agent as the "
        "default, but not design-based teams as a route to better correctness.")
    REV["abstract"] = REV["abstract"].replace("(mean -", "(mean −").replace("interval -", "interval −")
    REV["exp4"] = [t.replace("change -", "change −") for t in REV["exp4"]]
    (ROOT / "paper/generated/revision.json").write_text(json.dumps(REV, indent=1, ensure_ascii=False))
    print("abstract words:", len(REV["abstract"].split()))


if __name__ == "__main__":
    main()
