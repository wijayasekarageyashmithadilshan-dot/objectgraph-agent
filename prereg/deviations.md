# Deviations from the pre-registered pilot (reported in the paper)

| Date | Change | Why | Effect on conditions |
|---|---|---|---|
| 2026-11-22 | Scorer creates the test venv with `virtualenv` when `venv` has no pip | Colab's Python 3.13 lacks `ensurepip`; scoring crashed before any test ran | None (infrastructure) |
| 2026-11-22 | Python fragments of one file are merged by syntax: base classes before subclasses; a class written by several agents is rebuilt method by method, each method taken from the agent assigned that duty. Verified with zero model calls by `scripts/check_harness.py` (DevBench's answer code split per team and merged reaches the unsplit score for every condition: stocktrends 9/9, lice 31/31) | First smoke run (stocktrends, G7, run 0) scored 0/9. DevBench's class diagram draws `Instrument --> Renko` while the code has `Renko(Instrument)`, so subclass agents ran first and plain concatenation placed subclasses before their base class | Same rule for every multi-agent condition (G4, GC, G6, G7); single-agent output (G2) is unchanged |
| 2026-11-22 | TextCNN excluded from the pilot unless its scorer check becomes usable | `check_scorer.py`: DevBench's own answer passes 5/13 on Colab, so the pre-registered `usable_task` rule fails | Applies to all conditions |
| 2026-11-22 | Bare `duty: Class.method` lines are turned into comments (`# duty: ...` / `// duty: ...`) before merging | The smoke run's code wrote the requested traceability marker without `#`; in Python that line is an annotation that raises NameError at import, so 0 tests could run. The prompt is unchanged (cache keys unchanged) | Same rule for every condition |
| 2026-11-23 | Second model (DeepSeek V4.1 Flash) re-run with hidden reasoning switched off | Attempt 1 returned empty answers in 37 of 45 calls: the model used the full 8,000-token output budget for hidden reasoning, so no code was produced and no condition could be scored | Applies to every condition of the second model; attempt 1 kept as invalid |

## 2026-11-23 — MQ vectorised (no change in numbers)
`criterion.mq` now computes the group-to-group weights as Bᵀ W B with a
one-hot membership matrix B instead of a Python loop over group pairs. The
formula is unchanged; a randomised check (k = 1, 3, 7, 40 on a 40-node graph)
matches the old function to floating-point precision and all tests pass. The
change was needed because the 81-setting weight grid on RealBench (up to 115
duties) took over 10 minutes.

## 2026-11-23 — RealBench structural analysis (exploratory, zero model calls)
Added `objectgraph/realbench.py`, `scripts/run_realbench_structural.py` and
`docs/realbench_mapping.md`. This is an exploratory structural analysis, not
part of the sealed plan; any agent runs on RealBench will be registered in a
new plan amendment and tag before the first model call.

## 2026-11-23 — Experiment 2 harness fixed before any model call (plan amendment v1.8)
Zero-call checks on the 12 listed RealBench projects (reference tests; reference code
split per team, merged and scored with `--provider fake`) found and fixed:
- **Design reading:** file paths from `tree.txt` (duplicate file names were merged),
  an owner for every file, class names qualified by full path. The selection rule was
  re-applied unchanged; the task list in plan v1.8 is its output (17 projects).
- **Block parsing (all experiments):** a code block now ends only at a fence on its own
  line, so ``` inside a docstring no longer cuts a file short. Paths in backticks accepted.
- **Merge v2 (Experiment 2 only; the pilot keeps v1 so its cached runs reproduce):**
  units in source order, then sorted so names used at import time (base classes,
  decorators, annotations, defaults, module statements) are defined first; class members
  keep their own indentation (re-indenting changed multi-line strings); property getter
  and setter stay together; a top-level function comes from the agent that owns it.
- **Scoring:** RealBench's tests run with pytest in a separate environment
  (`scripts/realbench_test_requirements.txt`, pins from the reference check: mcp 1.8.1,
  pydantic < 2.11). Empty source files (bare `__init__.py`) are kept, since they hold no code.
After the fixes, every condition reproduces the reference score on every usable task.

## 2026-11-23 — Merge v2 fix after the first 7 paid Experiment 2 runs (one task)
The first paid runs (pab1it0_adx-mcp-server, 7 runs, then the OpenRouter credit ran out)
showed a merge fault the reference-code harness could not reveal, because RealBench's own
code never puts a multi-line `from x import (...)` in two fragments: imports were
de-duplicated line by line, which broke parenthesised imports (G4 run 0: IndentationError).
Merge v2 now (a) de-duplicates whole import statements, (b) puts `from __future__` imports
and the module docstring first, and (c) ignores a fragment whose author owns nothing in
that file (a stub of another agent's file), unless it is the only source of some class or
function. The rule is the same for every condition. The harness check still reproduces the
reference on every condition and task. The 7 runs are re-merged from the cached replies
(no new calls); only G4 run 0 changes (0 -> 4 of 25 tests). The remaining zero scores are
genuine (e.g. G7/GC: the agent owning server.py imported main.py while main.py imports
server.py, a circular import created by the two agents' own code).

## 2026-11-23 — Experiment 2 moved to the Vercel AI Gateway (plan amendment v1.9)
OpenRouter refused further calls (402, credit exhausted) after 9 runs (adx-mcp-server 7,
gattino 2). The same dated model is served by the Vercel AI Gateway, so Experiment 2 is run
there in full, the 9 runs included; the OpenRouter runs are archived in
results/experiment_2_openrouter_partial/ and not analysed. Nothing else changes.

## 2026-11-23 — Experiment 2b registered (plan amendment v1.10)
A stronger open-weight model (Nemotron 3 Ultra, OpenRouter free endpoint) reruns G2, G4 and
G7 once on the 9 usable Experiment 2 tasks. Registered after seeing Experiment 2, before any
call with this model. Code changes for the free endpoint: no automatic SDK retries for `:free`
models (each attempt counts against the daily quota) and a clean stop at the daily limit;
`run_realbench.py --block` selects the plan block; `analyse_exp2.py --conditions` analyses a
subset of conditions with the same registered tests.

## 2026-11-23 — Experiment 2b moved to NVIDIA's API (plan amendment v1.11)
Same model (Nemotron 3 Ultra) served directly by NVIDIA, which removes the free OpenRouter
endpoint's daily limit; Experiment 2b therefore runs all five conditions once. Only two
one-line connectivity checks were made with this model before registration.

## 2026-11-23 — Experiment 2b moved from Colab to GitHub Actions (infrastructure only)
The first Colab attempt of Experiment 2b could not be kept running for the several hours
the large model needs (the browser session must stay open). Experiment 2b is therefore run
on GitHub Actions (`.github/workflows/exp2b.yml`), one job per task, with the same plan,
model, prompts, scorer pins and analysis. No result of the Colab attempt was looked at; it
is discarded and the Actions run is the registered run. Each job first re-runs RealBench's
reference tests and stops before any model call unless they pass exactly as many tests as in
Experiment 2, so the test environment cannot differ silently.

## 2026-11-24 — Experiment 2b: two reply-format faults fixed, runs re-scored from the saved replies
Nemotron sometimes (a) wrote the closing code fence and the next "### FILE:" header on one
line ("```### FILE: b.py") and (b) copied the file tree's root folder into paths
("proj_clean/emoji_codec.py"). The parser then dropped files or wrote them where the tests
could not find them, so runs scored 0 for reasons unrelated to the code. DeepSeek's 135
Experiment 2 replies contain neither pattern, so Experiment 2 is unaffected. The parser now
accepts a fence directly followed by the next header and drops the tree's root folder from
paths. Every Experiment 2b run was rebuilt from its saved raw replies (agent_*.md) with the
fixed parser and merge (`scripts/rescore_from_replies.py`, no model calls); 7 runs changed
(emojichef G2, G4, GC, G6, G7; Reconnaissance GC, G6) and are listed with before/after scores
in results/experiment_2b/rescore_log.json. The fault was found after the results were seen;
it is a mechanical parsing fault (files missing or misplaced), and the fix applies to every
condition. Re-parsing is exact here: the only reply with a glued fence was a single-agent run,
so no agent received a different hand-over. Camera was stopped by the scorer check on GitHub
(its reference code passed 0 instead of 25 tests there) and is reported as unusable for 2b.
Remaining zeros are genuine: missing names, circular imports and replies cut off at the
registered 8,000-token output cap.

## 2026-11-24 — Experiment 3 registered (plan amendment v1.12)
Adds G8, an LLM Architect baseline (CodeTeam-style, `objectgraph/architect.py`), and raises the
per-call output cap to 16,000 tokens. Zero-call harness check: G8 reproduces the reference score
like every other condition (fake Architect splitting units into two developers). Runs on GitHub
Actions (`.github/workflows/exp3.yml`) with the scorer check before any call and a one-call check
that the provider accepts the 16,000-token cap.

## 2026-12-15 — Experiment 3 redesigned before any call (plan amendment v1.13)
The v1.12 Experiment 3 was never started. After the supervisor's review of the v1.13 manuscript
(5 Dec 2026) it is replaced by a study that separates partition quality from team size:
fresh RealBench projects in both strata (k* = 1 and k* > 1), selected in a fixed seeded order
(`scripts/select_exp3_tasks.py`, `prereg/exp3_candidates.json`) and kept only if the reference
passes its own tests and empty code passes none (`scripts/select_exp3_eval.py`); a class-atomic
random control (G4a) because the cached runs show that duty-level random teams (G4) split classes
in every project (`results/reanalysis/fragmentation.csv`); adjacent sizes (Hm, Hp); three random
teams per random condition; a development gate on two previously used tasks for the 16,000-token
cap; and interval-based decision rules with margins fixed in advance. H2 is withdrawn (circular
under this orchestrator) and H4 is reported as untested. The cached re-analysis and the structural
comparison with simpler policies were run before this amendment and used no model call.

Addendum, 2026-12-16 (still before the prereg-v1.13 tag and before any Experiment 3 call): the cap of 8
evaluation projects per stratum is raised to 14 (every eligible candidate) to increase power; no outcome
was seen. A pre-run audit (`scripts/audit_exp3.py`) confirms disjoint development and evaluation sets, no
candidate with any earlier model output, agent inputs without test code or reference implementation lines,
fixed seeds, and an analysis committed before any result. It also records that RealBench's supplied design
text carries method descriptions taken from the reference docstrings (8 of 10 inspected projects); this is
part of the benchmark's design, identical for every condition, and is reported as a limitation.

## 2026-12-16 — Experiment 3 (prereg-v1.13) completed with too few eligible projects
Run 49623444485 (commit aa85122). The eligibility rule kept 5 of 34 candidates (4 single-agent, 1 team):
25 were excluded because RealBench's reference code raised collection errors in the fixed test
environment (missing project dependencies), 4 ship no tests. The development gate passed (no G2 reply
reached the 16,000-token cap). With one team-stratum project, Q1 and Q3 are untestable; Q2 and Q4 have
4–5 projects. Two further problems were found: (i) the same team (same classes per agent) produced
very different scores across runs with Nemotron at temperature 0 (celestrion-nexus-core 0.29, 0, 0;
jwt-scanner 0, 0, 0.71), so one run per deterministic condition is not reliable; (ii) on a design
where the best two-agent split divides a class, G4a fell back to one agent. All results are kept in
results/experiment_3 and will be reported as an underpowered run; no claim rests on them.

## 2026-12-16 — Amendment v1.14 (before the confirmatory rerun)
Registered after the v1.13 run and before any v1.14 call. Changes: (1) per-project test environments
(`scripts/project_env.py`: declared requirements plus third-party imports of the reference code and
tests that the shared base cannot import; base pins kept as constraints; the project itself never
installed; the selection job's pip freeze is reused by every later job); (2) three runs for every
condition, because identical teams varied strongly between runs in v1.13; (3) G4a deals whole classes
evenly when the best two-agent cut splits a class; (4) model gpt-6-luna on Azure OpenAI (reasoning
effort low, 16,000 completion tokens, temperature 0 sent and recorded if rejected); (5) a ceiling of
900,000 new tokens per task job. Questions, margins, decision rules and the analysis script are
unchanged. The v1.13 results are moved to results/experiment_3_v113 and stay reported. A zero-call
harness check with a per-project environment reproduced the reference score in all 21 runs of
emojichef.

## 2026-12-16 — Task token ceiling counted only the last run (found during the v1.14 run)
The pipeline replaces `llm.usage` for every run, so the per-task ceiling and the "new tokens sent this
job" line saw only the most recent run. In the v1.14 run (started 09:19 UTC) the ceiling therefore could
not stop a task; each run was still capped at 200,000 tokens. Measurement is unaffected (per-run tokens
are recorded separately). Fixed for later runs with a job-level counter that is never reset.

## 2026-12-16 — Supplementary analyses after the Experiment 3 results
The registered floor rule asks for a sensitivity analysis without projects that pass no test in any
condition. scripts/analyse_exp3.py applied it to Q1 only, but the three floor projects are all in the
single-agent stratum. scripts/exp3_supplementary.py repeats every registered comparison without them, with
the same functions and margins, and also reports run-to-run variability and the k* of the team-stratum
designs under the per-agent penalty λ (read from results/alternatives/lambda.csv, computed on 15 Dec 2026,
before any Experiment 3 call). These analyses were added after the results and are reported as such; the
failure analysis (scripts/diagnose_exp3.py) is exploratory.

## 2026-12-16 — Experiment 4 registered (plan v1.15, tag prereg-v1.15)
Registered after the Experiment 3 results and before any Experiment 4 call. The contract-first hypothesis
comes from the exploratory failure analysis of Experiment 3, so Experiment 3's projects are not used to test
it. Pool A (10 never-run RealBench team designs with 9 <= k* <= 20) is fresh; pool B (the nine Experiment 2
tasks) was run before with other models and, for two tasks, with G2 and G7 in the Experiment 3 development gate,
but never with a contract. The contract builder, conditions, analysis script and workflow were committed before
the tag. A zero-call harness check on emojichef reproduced the reference score in all 12 runs (G2, G2c, G7, G7c).
scripts/diagnose_exp3.py was refactored into an importable function; its output on Experiment 3 is byte-identical.

## 2026-12-16 — Experiment 4: test-runner safeguards and rerun of one task
In the Experiment 4 run (49819827300) the emojichef task job ended with "The hosted runner lost communication
with the server" after 50 minutes of model runs, most likely because a generated program flooded output or
memory during its tests (pytest output was held in memory and no memory limit applied). The test runner now
writes pytest output to a file, limits the test process to 10 GB of address space and 256 MB per written file,
kills the whole process group at the time limit, and removes API keys and other secrets from the test
environment. These limits only stop runaway programs; emojichef's reference code still passes 75 of 75 tests.
Only the failed task is run again (workflow input only_task) with the same plan (prereg-v1.15) and model; the
14 completed tasks are not re-run, and their results are merged with the rerun before the registered analysis.

## 2026-12-17 — Paper v1.23: exploratory synthesis and corrections (no model calls)
**Exploratory synthesis (not registered, written after every registered analysis).**
scripts/synthesis_analyses.py and scripts/make_synthesis_figure.py read only saved project-level results:
team (G7) minus one agent (G2) in every experiment and pooled over the 21 distinct gpt-6-luna team projects
(Experiment 3 team stratum and Experiment 4; the two Experiment 3 development-gate tasks stay out of the
Experiment 3 part, as registered); the criterion's policy against always one agent over all 35 gpt-6-luna
projects; equivalence readings of every 90% interval against the registered margin of 0.10; minimum detectable
effects (80% power, one-sided 0.05, normal approximation); leave-one-project-out for Experiment 3 Q4 (G2 - Hp);
design size against the team effect; and the single agent's output budget. The exact sign-flip test is
computed by a vectorised function that gives the same values as analyse_exp3.sign_flip (checked on random
inputs); zero differences are dropped because they cannot change a signed sum. At most 21 non-zero differences
occur, so no Monte Carlo approximation was needed.

**Corrections to the paper (v1.21-v1.22 text).**
- Experiment 4 eligibility: 15 of 19 projects were kept (7 in pool A, 8 in pool B); the text said "7 and 9".
- Experiment 4 Q2 is G7 - G7c; the text now states that integration failures were 0.04 higher with the
  contract instead of "mean change -0.04", which read like a reduction.
- Pool B: two of its tasks (crules, crx-analyzer) had been run with gpt-6-luna (G2, G7) in the Experiment 3
  development gate; the text said "run only with other models".
- H3 status: changed from "Supported for k* = 1 only" to "Not supported overall". The registered Experiment 3
  comparison of the criterion's policy with always one agent (Q2) was not supported; the k* = 1 verdicts were
  confirmed by Q4. The abstract, title and conclusion now report both.
- Hp in the single-agent stratum is registered as "the best two-agent split"; the paper now describes it as the
  two-agent cut of the criterion's own hierarchy, which is what the condition is.
- Recorded late: the C++ and Java pilot tasks of plan v1 (cpp/xlsx2csv, java/idcenter) were never run. The
  Python floor effect showed that DevBench's tests could not separate the conditions, and the study moved to
  RealBench. The pilot's go/no-go decision therefore stays provisional.

## v1.26 (2026-12-20): presentation changes after external comments; one new exploratory table

No experiment, registered analysis, threshold or result was changed. All changes are to presentation.

- Abstract, introduction and section openings rewritten as one story; every results section now opens with
  its key result and the reason for it. The per-experiment discussions were moved into their own results
  sections, and the Discussion now holds only the synthesis, the answers to the research questions, the threats
  and the weights.
- Side material moved to a supplementary file (Tables S1-S4, Figs. S1-S2): the model probe, the Python pilot
  table and figure, the Experiment 2 run-0 figure and the per-task tables of Experiments 2 and 2b. Their numbers
  are unchanged and still generated by the same scripts.
- Exploratory, new: scripts/realbench_levels.py writes results/synthesis/realbench_levels.json, the mean test
  pass rate by RealBench difficulty level for one agent (G2) and for the criterion's policy (G2 when k* = 1, G7
  otherwise) over the 35 gpt-6-luna projects of Experiments 3 and 4 (development-gate tasks excluded from the
  Experiment 3 part, as registered). The paper places these next to the best and mean holistic pass rates
  published in the RealBench paper (Table 5). The two sources use different models and different harnesses, so
  the table is labelled as not directly comparable. It was added at the request of an external reader (Dr.
  Haritha Thilakarathna) to compare with public benchmark results; it was not planned and does not enter any
  registered decision.
- Short last lines of paragraphs removed by rewording, without changing content.
- Later the same day: condition codes (G2, G4, G7, ...) replaced by plain names in running text, keeping them in
  tables, table notes, definitions in parentheses and the registered hypothesis wording. Three more side items moved
  to the supplementary file: the MQ-curve figure, the pass-rate-against-tokens figure of Experiments 2 and 2b and
  the DevBench reference-code table (now Figs. S1 and S4 and Table S5). Numbers unchanged.

## Plan v1.16 (2026-12-21): Experiment 5, MetaGPT baseline (registered before any of its calls)

Added after external reviewers asked for a comparison with a published open-source multi-agent system. The
registration (prereg/plan.yaml, experiment_5), the relay (scripts/llm_relay.py), the runner
(scripts/run_metagpt.py, scripts/metagpt_once.py), the frozen MetaGPT environment
(scripts/metagpt_requirements.txt), the workflow (.github/workflows/exp5.yml) and the analysis
(scripts/analyse_exp5.py) were written and dry-run against a fake model (tests/fake_openai_upstream.py) before
any Experiment 5 call. Installation notes, recorded here because they differ from a plain `pip install metagpt`:
MetaGPT 0.8.1 pins lancedb 0.4.0, which is no longer on PyPI (the software-company flow does not use it), and
its pinned typer and openai versions need click 8.1.7 and httpx 0.27.2. MetaGPT always requests streaming; the
relay calls the provider without streaming and returns the reply as a single stream chunk, which changes
nothing in the content MetaGPT receives.
- Same day, before any call: the workflow gained stage = full (the development gate followed automatically by
  the evaluation with the registered runs and cap) and a whole-experiment token limit (default 14 million,
  about $2.80). The evaluation starts only if the cap-guaranteed maximum is under that limit. The registered
  rule and caps are unchanged.
- 2026-12-21, harness fix before any MetaGPT model call: the first dev-stage run (GitHub run 50661796144) stopped
  at the gate with 0 MetaGPT calls (only the ~30-token test call was made). Cause: the workflow passes a relative
  --out folder, and run_metagpt.py started MetaGPT inside that folder with relative paths, so MetaGPT could not
  find its requirement file and exited at once. Fixed by making the run folder absolute; reproduced and checked
  with a dry run. No registered setting changed.

## Plan v1.17 (2026-12-31): Experiment 5 provider change, Azure to Amazon Bedrock (before any MetaGPT call)

The Azure resource that served gpt-6-luna for Experiments 3 and 4 stopped resolving (the test call of GitHub run
50836292538 failed with a DNS error; no Experiment 5 agent call was made). The first author obtained access to the
same model, gpt-6-luna, on Amazon Bedrock. A provider "bedrock" was added (objectgraph/llm.py): it uses Bedrock's
OpenAI-compatible endpoint (default https://bedrock-mantle.us-east-1.api.aws/openai/v1, overridable with
BEDROCK_BASE_URL), a Bedrock API key in AWS_BEARER_TOKEN_BEDROCK, and the same request parameters as the Azure path;
it sends the Bedrock model ID (openai.gpt-6-luna on bedrock-mantle, or the global inference profile global.openai.gpt-6-luna on bedrock-runtime; the account used is in eu-north-1, where only the global profile can call this model, so requests may be served from any AWS Region) while every record keeps
the registered name. The MetaGPT relay takes the provider from the plan. The GitHub workflow uses the secret
AWS_BEARER_TOKEN_BEDROCK. Tested with unit tests and a relay dry run against the fake model. The registration was
amended (prereg/plan.yaml: exp5_model and amendment v1.17) before any Experiment 5 call on Bedrock. Q1 is
within-provider; Q2 carries a provider caveat and a descriptive check (G2_now against the Experiment 3 one-agent
results on the same projects). If Bedrock rejects a registered parameter (temperature or reasoning effort) at the
test call, that is recorded here and in the per-call log, as was done for Azure.

## Plan v1.18 (2026-12-31): Experiment 5 back on Azure OpenAI (before any MetaGPT call)

The Bedrock account refused both test calls of GitHub run 52905195593 with 403 "Your account is currently being
verified"; no call reached the model and nothing was charged. Azure access to gpt-6-luna then became available
again, so Experiment 5 returns to the provider registered in v1.16 (exp3_model, Azure OpenAI). The workflow now
reads the provider from the plan and passes both sets of secrets; the test call prints the provider, host and
model ID. Nothing else changed.

## Experiment 5 evaluation run 52914081050 (2026-12-31): two projects incomplete for infrastructure reasons

The registered evaluation (plan v1.18; development gate: runs = 1, run_cap = 600,000) finished 18 of 20 projects.

1. **level1/joseph-crowley_directory-to-markdown: all registered runs finished, but the artifact upload failed.**
   MetaGPT wrote a file whose name contains a colon ("directory_to_markdown.py: Define module defaults ..."), and
   GitHub refuses such names in artifacts, so the job's result files were not stored. The harness had already printed
   every number those files hold (pass, tests, tokens; for MetaGPT also calls, files and mapping counts). These lines
   were copied from the job log (job 163823200791) into results/experiment_5/recovered/*.joblog.txt and parsed back
   by scripts/recover_exp5_from_log.py; rows are marked recovered_from_log. Nothing was re-run, so no outcome-based
   choice is involved. The workspace files of this one MetaGPT run are lost. From now on every MetaGPT workspace is
   stored as a tar file, which keeps any file name.
2. **level3/nsm_port_scanner: the free mapping check failed before any model call** (reference 23 tests, mapped
   reference 0, missing 0), so the job stopped as registered and no token was spent. run_metagpt.py now prints the
   mapping report and the test log when the check fails. The cause is diagnosed and fixed in the harness before this
   project is run (stage evaluation, only_task, runs 1, run_cap 600,000, as the gate set); the fix is recorded here.

**Descriptive, not registered:** scripts/inspect_metagpt_runs.py lists what MetaGPT wrote in each run and sorts each
run into one failure category (no files; files but no name ending in .py; Python files that map onto no required file;
partly mapped; fully mapped but tests fail; at least one test passes). The harness counts only files whose names end
in .py, as registered ("Its Python files ... are mapped"). Any rescoring with repaired file names would be an
exploratory sensitivity analysis, reported as such and never replacing the registered result.

## Plan v1.19 (2026-12-31): rate limits stopped most MetaGPT runs; relay fixed, whole evaluation re-run

scripts/inspect_metagpt_runs.py (merge run 52926769579) showed that 13 of the 18 stored MetaGPT runs of evaluation
run 52914081050 ended with `openai.RateLimitError: Error code: 429 ... exceeded token rate limit`, and that the relay
logged between 3 and 94 refused (429) calls per run. The relay passed every 429 to MetaGPT, whose OpenAI client
retries only twice; the one-agent runs use objectgraph/llm.py, which waits and retries. The conditions were therefore
served unequally. The relay now waits out 429/503 (tested against a fake provider that refuses twice), and the
workflow runs at most 2 projects at a time. As fixed in amendment v1.19 before any re-run, the whole evaluation is
run again and that run is the registered result, whatever it shows; run 52914081050 is reported in the supplement.
The inspection also found that in 6 runs MetaGPT saved its code under file names with a description after ".py"
(for example "feedln.py — Implement configuration loading ..."); under the registered mapping these files are not
Python files and count as missing. This rule is kept.

**level3/nsm_port_scanner (mapping check, run 52927306323, no model call):** the diagnostics showed an
IndentationError at line 1726 of the copied reference file. Text-mode reading turned a carriage return inside a line
into a line break. scripts/run_metagpt.py now reads source files as bytes (unit test tests/test_metagpt_bytes.py), for
the mapping check and for MetaGPT's files. The one-agent path (scripts/run_realbench.py) is unchanged, as in Experiment 3.

## Plan v1.20 (2026-12-31): Experiment 6 registered before any of its model calls

New block experiment_6 and condition H2 (objectgraph/conditions.py, the criterion's hierarchy cut at two agents; added
after every existing condition, so their labels and duplicate notes are unchanged). Tested offline on the three
designs: H2 has two agents and differs from every other condition on all three. Analysis script
scripts/analyse_exp6.py fixed now and tested on made-up rows.

**Exploratory, not registered (added 2026-12-31, before the v1.19 re-run finished):**
scripts/rescore_metagpt_repaired.py and workflow exp5_rescore.yml rescore MetaGPT's stored code after cutting each
file name right after ".py" (a "/" inside the appended text creates folders, so the first path part with text after
".py" ends the path). The registered mapping and scorer are unchanged. On the first run's stored workspaces this
recovers a file in 5 runs (InfiNet, dbfriend, jwt-scanner, gpubench, feedln). Reported as a sensitivity analysis only.

## Experiment 5 re-run 52941067850 (plan v1.19, 2026-12-31): two projects stopped by harness faults

1. **level1/leronru_InfiNet:** after its three G2_now runs (pass 0/13, 0/13, 1/13), the harness crashed while
   MetaGPT was running: it read the relay's state file at the moment the relay was rewriting it (JSONDecodeError).
   The waits added in v1.19 rewrite that file more often, which made this race more likely. MetaGPT's run was cut
   off and never scored. Fix: the relay writes its state to a temporary file and renames it (atomic), and the
   harness retries a read that fails. 
2. **level3/nsm_port_scanner:** the mapping check failed again with the same IndentationError at line 1726. The
   cause is in the data, not in the reading: RealBench's proj_clean copy of nsm_port_scanner.py is itself broken at
   that line, while the copy in proj_with_test is the code that passes the 23 reference tests. The mapping check
   now takes the reference code from proj_with_test (falling back to proj_clean only if a file is not there), which
   is the code the reference score comes from. No model call was made.

Rule fixed now, before re-running: both projects are run again in full (G2_now 3 runs and MetaGPT 1 run) with the
fixed harness, and those runs are their registered results; InfiNet's crashed G2_now numbers above are reported
here and not used. The other 18 projects of run 52941067850 are not re-run.

## Run 53002391007 (2027-01-01): development gate run again by mistake; its result is not used

The two-project re-run was started with the default stage `full` instead of `evaluation`, so the development gate
ran a second time on level1/draeician_crules (one MetaGPT run, 621,152 tokens, stopped at the 600,000 run cap) and
printed GATE STOP; no evaluation job ran. The gate is a one-time step: amendment v1.19 fixed the evaluation settings
from the original gate (runs = 1, run_cap = 600,000), and the 18 projects of run 52941067850 were run with them.
This second gate result is reported here and not used. The two projects are re-run with stage `evaluation`.

## 2027-01-01 - Experiment 7 (plan v1.21): failed runs on the free tier, repeat as registered

- First run 53113867809 (all 20 projects, 4 at a time): 93 runs scored, 45 failed at the provider and were
  not scored (33 rate limits, HTTP 429, after the client's 5 tries; 12 gateway timeouts, HTTP 524, on long
  replies). By condition: G2 14 failed, Hp 6, G7 13, H2 12. ArborParser has no scored run, Sikerdebaard_ducopy
  and symeval one each.
- The analysis step then stopped on the project with no scored run (an indexing error in the shared loader,
  masked by `tee`). No Experiment 7 result was computed or looked at. Fixed: the loader skips a project with no
  scored run (the registered failure rule), and the step uses `set -o pipefail`. Experiment 3's analysis is
  unchanged (its test still reproduces it).
- As registered (failure_rule), the failed runs are repeated once in a later job of the same plan, with the
  completed runs answered from the first run's cache. Before that repeat, only how calls reach the model changes,
  not the model, prompts, settings or scoring: TokenRouter calls are streamed (the reply text is put back
  together unchanged, tokens from the final usage record) so long replies do not hit the 524 timeout, the
  client waits longer between tries on TokenRouter only (up to 8 tries, waits up to 600 s), and 2 projects run
  at a time instead of 4. The development step checks the streamed path returns token counts before any run.
