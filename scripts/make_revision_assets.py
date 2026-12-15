"""Text and tables for the December 2026 revision (Q1 draft v1.14), generated from result files.

  python scripts/make_revision_assets.py      # writes paper/generated/revision.json

Sources: results/experiment_2b/*.json, results/reanalysis/{paired_summary.json, failures.csv,
fragmentation.csv, replay_tokens.csv}, results/alternatives/summary.json, prereg/plan.yaml.
"""
from __future__ import annotations

import csv
import json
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
    REV["exp3"] = [
        "Experiments 2 and 2b compare grouping at a fixed size, use only projects on which the criterion splits, and use a random "
        "control that splits classes. A confirmatory study was therefore registered before any of its model calls (plan amendment "
        "v1.13, release tag prereg-v1.13). Its results are not part of this version of the article; the design is reported here "
        "so that the analysis can be checked against it.",
        "{bi:Projects:} all RealBench projects not used before, split into a single-agent stratum (k* = 1) and a team stratum "
        "(2 ≤ k* ≤ 8, at most 120 duties, a token-budget limit), are ordered by a seeded shuffle with difficulty levels interleaved; "
        "in that order, a project is kept if its reference code passes at least one of its own tests and empty code passes none, "
        f"and every eligible project is used (at most {plan['eval_per_stratum']} per stratum). The full selection flow is reported. Two previously used projects "
        "serve only as a development gate for the larger output cap of 16,000 tokens per call, and are never pooled.",
        "{bi:Conditions:} in the team stratum, the single agent (G2), the criterion’s team (G7), class-atomic random teams with the "
        "same number of agents and classes per agent (G4a), duty-level random teams as before (G4), the criterion’s own hierarchy at "
        "k* − 1 and k* + 1, and a one-call LLM architect (G8). In the single-agent stratum, G2 against the best two-agent split, "
        "class-atomic random two-agent teams, one agent per class and G8. Each random condition draws three independent teams; "
        "deterministic conditions run once, because repeats at temperature 0 are not independent.",
        "{bi:Decision rules:} grouping is judged efficient if the median token ratio of G7 to G4a is at most "
        f"{1 - m['meaningful_saving']:.2f} with a 95% upper bound below 1 and the 90% interval of the pass-rate difference lies above "
        f"−{m['delta_pass']:.2f}; splitting is judged useful only if G7 passes more tests than G2 with a 90% interval above zero; "
        "the criterion’s sizing policy is compared with the single agent and with the architect across both strata. Intervals are "
        "project bootstraps, exact sign-flip tests are secondary with Holm correction, and p > 0.05 is never read as parity "
        "(scripts/analyse_exp3.py, written before any call).",
    ]
    REV["discussion"] = (
        "Three results hold within the limits above. First, against random teams of the same sizes, the criterion’s teams used "
        "fewer tokens on every project with both models, but Section VII-E shows that part of this is structural, because "
        "duty-level random teams split classes; the class-atomic control in Section VIII tests the rest. Second, compared with a "
        "single agent, every team cost more tokens and none passed more tests, so on these small projects splitting did not pay. "
        "Third, very large teams can fail badly—with the first model one agent per class passed nothing on 7 of 9 projects—but this "
        "did not recur with the second model, and team size is confounded with project size. Correctness differences could not be "
        "established in either direction: with 4 non-tied projects even 4 wins of 4 would give p = 0.0625, the intervals are wide, "
        f"and {len(dd['projects_zero_in_all_conditions'])} of 9 and {len(dn['projects_zero_in_all_conditions'])} of 8 projects "
        "scored zero in every condition.")
    REV["conclusion"] = (
        "Before coordinating LLM agents, one must decide whether to split the work and into how many parts. This article gave a "
        "deterministic, design-conditioned rule for that decision, with exact conventions, a closed-form random baseline and "
        "measured cost, and studied it on 22 DevBench and 61 RealBench designs and in pre-registered agent experiments with three "
        "models. On these benchmarks the rule groups whole classes and is close to a class-level hierarchy; Infomap often agrees, "
        "including on single-agent designs. Its teams used fewer tokens than random teams of the same sizes, partly because those "
        "split classes, but more than a single agent, and no correctness advantage was found. These are bounded, largely negative "
        "findings. The registered confirmatory study tests on fresh projects whether the rule’s choice of size, not only its "
        "grouping, improves the cost–correctness trade-off against a single agent and an LLM architect. Future work will add "
        "designs written from requirements and a test-driven repair loop.")
    REV["abstract"] = (
        "Multi-agent systems built on large language models (LLMs) increasingly write software, yet the number of agents and the "
        "work each owns are usually fixed by hand, proposed by a model or found by costly search. This article presents "
        "ObjectGraph-Agent, a deterministic heuristic that sizes a coding-agent team from a supplied Unified Modeling Language (UML) "
        "class diagram before code generation. It builds a weighted graph of the design’s duties, cuts an average-linkage hierarchy "
        "at the size that maximizes modularization quality, which may be a single agent, and gives a closed-form expected cut for "
        "random teams of equal sizes. On 22 DevBench and 61 RealBench designs, the rule chose one agent for "
        f"{ALT['DevBench']['g7_single']} and {ALT['RealBench']['g7_single']} projects, never split a class, and matched a "
        "class-level hierarchy on all but five designs. In pre-registered agent experiments on RealBench with two model families, "
        "its teams did not pass more tests than random teams of the same sizes (2 wins and 2 losses on 9 projects, p = 0.44; "
        f"0 wins and 2 losses on 8). They used a median {100 * (1 - ds['G4']['median_of_ratios']):.0f}% and "
        f"{100 * (1 - nm['G4']['median_of_ratios']):.0f}% fewer tokens than those random teams, partly because the random teams "
        f"split classes, but {ds['G2']['median_of_ratios']:.1f} to {nm['G2']['median_of_ratios']:.1f} times the tokens of a single "
        "agent. A confirmatory study on fresh projects, registered before any call, separates grouping from team size with "
        "class-atomic random teams, adjacent sizes and an LLM architect.")
    (ROOT / "paper/generated/revision.json").write_text(json.dumps(REV, indent=1, ensure_ascii=False))
    print("abstract words:", len(REV["abstract"].split()))


if __name__ == "__main__":
    main()
