# Experiment 5, first evaluation run (GitHub run 52914081050, plan v1.18) — affected by rate limits

Kept for the record and reported in the supplementary file; **not** the registered Experiment 5 result
(see prereg/plan.yaml amendment v1.19 and prereg/deviations.md).

- 18 of 20 projects stored (directory-to-markdown: recovered from its job log in results/experiment_5/recovered;
  nsm_port_scanner: stopped by the free mapping check, no model call).
- 13 of the 18 MetaGPT runs ended with `openai.RateLimitError` (HTTP 429, the deployment's per-minute token quota);
  the relay passed 429 replies straight to MetaGPT. The one-agent runs (G2_now) had no failed run.
- Registered analysis on these 18 projects (summary_print.txt): MetaGPT mean pass rate 0.026 against 0.404 for one
  agent; 17 losses, 1 tie; about 21 times the tokens.
- metagpt_inspection.json: per-run failure category, relay status counts, and the tail of MetaGPT's log.

Model-generated code, prompts and caches are not committed (RealBench content).
- The log-recovered files of directory-to-markdown (first run) are in recovered/.
