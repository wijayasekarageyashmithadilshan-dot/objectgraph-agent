# ObjectGraph-Agent

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25761006.svg)](https://doi.org/10.5281/zenodo.25761006)

Code, pre-registrations and results for the paper **"ObjectGraph-Agent: Is One Coding Agent Enough? Pre-Registered Tests of Team Sizing From UML Class Diagrams"** by Yashmitha Dilshan, Achala Aponso and Maninda Edirisooriya (Informatics Institute of Technology, Colombo, and Curtin University). The paper is under preparation for IEEE Access.

ObjectGraph-Agent reads a UML class diagram, builds a graph of the design's duties (one per method) and picks a team size for LLM coding agents. It cuts an average-linkage hierarchy at the size that maximizes modularization quality (MQ), and that size may be one agent. No model is called to make this choice.

## Main findings

| Question | Answer | Where |
|---|---|---|
| Does the rule run on real designs? | Yes: 22 DevBench and 61 RealBench designs, under a second each, never splitting a class | `results/structural.json`, `results/alternatives/` |
| When it says one agent, is one agent better than splitting? | Yes. On 14 fresh projects, one agent beat the rule's own two-agent split on 9 and lost on 1 (Holm p = 0.024), with 31% fewer tokens | `results/experiment_3/summary.json` |
| When it says a team, does the team beat one agent? | No, with any of four models. On 21 projects with one model the two were equivalent within 0.10 at 2.5 times the tokens | `results/synthesis/summary.json` |
| Is the rule better than always using one agent? | No. The pre-registered comparison was not supported | `results/experiment_3/summary.json` (Q2) |
| Why do large teams fail? | Mostly at integration: separately written modules do not fit together. A shared interface contract did not fix this | `results/experiment_3/diagnosis.json`, `results/experiment_4/` |

## Experiments and benchmarks

Each experiment's rules were frozen in `prereg/plan.yaml` and tagged as a GitHub release before any model call (`prereg-v1` to `prereg-v1.15`). Every change after a tag is logged in `prereg/deviations.md`.

| Experiment | Benchmark | Model | Projects | Results |
|---|---|---|---|---|
| Structural study (no LLM) | DevBench, RealBench | none | 22 + 61 designs | `results/structural.json`, `results/realbench_table.csv` |
| 1 and 1b (pilot) | DevBench (Python) | Qwen3-Coder-30B | 4 | `results/pilot/`, `results/pilot_summary.md` |
| 2 | RealBench | DeepSeek V4.1 Flash | 9 | `results/experiment_2/` |
| 2b | RealBench | Nemotron 3 Ultra | 8 | `results/experiment_2b/` |
| 3 (confirmatory) | RealBench | gpt-6-luna | 20 | `results/experiment_3/` |
| 4 (interface contracts) | RealBench | gpt-6-luna | 15 | `results/experiment_4/` |
| Synthesis (exploratory) | all of the above | all | 35 + 17 | `results/synthesis/` |

Experiments 2 to 4 ran on GitHub Actions (`.github/workflows/exp2b.yml`, `exp3.yml`, `exp4.yml`). Every model reply is cached, so the analyses can be rerun without new calls.

**Benchmark data.** `scripts/fetch_devbench.sh` downloads DevBench at commit `bb593c1`. DevBench code is under Apache 2.0 and its data under CC BY 4.0. The pilot runs (`runs/pilot/`) and the model caches (`cache/`) contain prompts built from DevBench designs; `NOTICE` gives the attribution and the changes made. RealBench is not redistributed under its license terms; `docs/realbench_mapping.md` lists the projects used, and the results files carry only project names, counts and scores.

## Reproduce

```bash
pip install -r requirements.txt
bash reproduce.sh                          # structural study: about 45 s, byte-identical on rerun
python scripts/analyse_exp3.py             # Experiment 3 registered analysis from saved results
python scripts/analyse_exp4.py             # Experiment 4 registered analysis
python scripts/synthesis_analyses.py       # exploratory synthesis across experiments
python scripts/make_ieee_docx.py --template paper/Access-Template-2024.docx --out paper.docx
```

All random draws use fixed seeds (`20261121` for the structural study, `20261215` for the bootstrap). New agent runs need your own API key, stored as a GitHub or Colab secret, never in the code. See `REPRODUCE.md` and `AGENT_RUNS.md`.

## Repository map

| Folder | Contents |
|---|---|
| `objectgraph/` | The method: UML parser, duty graph, MQ criterion, conditions, orchestrator, interface contract, scoring, replay cache |
| `scripts/` | One script per step: runs, registered analyses, synthesis, figures, IEEE Access manuscript |
| `prereg/` | `plan.yaml` (frozen rules), `deviations.md` (every change), candidate lists |
| `results/` | Every number in the paper, per experiment |
| `tests/` | Unit tests (`python -m pytest tests`) |
| `paper/` | Manuscript generator, figures and the IEEE Access template |

## License and citation

MIT License (`LICENSE`). See `CITATION.cff` for how to cite. The version used for the paper is archived on Zenodo: [doi:10.5281/zenodo.25761006](https://doi.org/10.5281/zenodo.25761006).
