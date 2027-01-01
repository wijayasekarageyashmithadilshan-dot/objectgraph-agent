# Experiment 5, exploratory rescoring with repaired file names (not registered)

Workflow run 53002551292, applied to the MetaGPT workspaces of run 52941067850. No model call.
Each MetaGPT file name with text after ".py" was cut at ".py"; the registered mapping and scorer were not changed.

- MetaGPT mean pass rate, registered scoring: 0.025; with repaired names: 0.042 (19 projects in `summary.json`).
- InfiNet's one-agent runs in 52941067850 crashed (see prereg/deviations.md), so the fair comparison uses the other 18 projects.
- Only level1/joseph-crowley_directory-to-markdown changed (0 to 0.333), the one project where one agent scored 0.
- Conclusion: the naming quirk explains almost none of MetaGPT's gap to one agent.
